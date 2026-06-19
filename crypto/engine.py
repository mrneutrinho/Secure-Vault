"""
SecureVault Cryptographic Engine
---------------------------------
Implements:
  - Key Derivation : Argon2id (RFC 9106 recommended parameters)
  - Encryption     : AES-256-GCM (authenticated encryption)
  - File Format    : Custom binary header + ciphertext + auth-tag

File Format (binary, big-endian lengths):
  [4]   Magic bytes  : b'SVCV'
  [1]   Version      : 0x01
  [16]  Salt         : random 16 bytes
  [12]  Nonce        : random 12 bytes
  [1]   Compressed   : 0x01 if gzip, else 0x00
  [2]   Filename len : uint16 (up to 65535 bytes for UTF-8 name)
  [N]   Filename     : original filename (UTF-8)
  [8]   Data len     : uint64 ciphertext length
  [M]   Ciphertext   : encrypted payload (includes GCM auth-tag appended by library)

The GCM tag (16 bytes) is embedded at the END of the ciphertext blob by the
`cryptography` library when using AESGCM.encrypt().  AESGCM.decrypt() will
verify it automatically and raise InvalidTag on failure.
"""

import gzip
import io
import os
import secrets
import struct
from pathlib import Path
from typing import Callable, Optional

from argon2.low_level import Type, hash_secret_raw
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MAGIC = b"SVCV"          # 4-byte magic identifier
VERSION = 0x01            # File format version

# Salt / nonce sizes
SALT_SIZE  = 16           # bytes
NONCE_SIZE = 12           # bytes  (96-bit, recommended for GCM)
KEY_SIZE   = 32           # bytes  (256-bit AES key)

# Argon2id parameters (OWASP recommendation for interactive logins, 2024)
ARGON2_TIME_COST   = 3    # iterations
ARGON2_MEMORY_COST = 65536  # 64 MiB
ARGON2_PARALLELISM = 4    # threads

# Struct format for the fixed-size header portion
# 4s = magic (4)  B = version (1)  16s = salt  12s = nonce  B = compressed
HEADER_FIXED_FMT = ">4sBBs16s12sB"
#                         ^-- extra B for alignment clarity; let's keep it simple:
# Re-define cleanly:
#   4s  : magic
#   B   : version
#   16s : salt
#   12s : nonce
#   B   : compressed flag
#   H   : filename length  (uint16)
HEADER_FIXED_FMT = ">4sB16s12sBH"
HEADER_FIXED_SIZE = struct.calcsize(HEADER_FIXED_FMT)
# After the fixed header: [N] filename bytes, then [8] uint64 data length, then [M] ciphertext


class EncryptionError(Exception):
    """Raised when encryption fails."""


class DecryptionError(Exception):
    """Raised when decryption fails (wrong password, corruption, bad format)."""


# ---------------------------------------------------------------------------
# Argon2id Key Derivation
# ---------------------------------------------------------------------------

def derive_key(password: str, salt: bytes) -> bytes:
    """
    Derive a 256-bit AES key from *password* and *salt* using Argon2id.

    Parameters
    ----------
    password : str
        Plain-text password provided by the user.
    salt : bytes
        16-byte random salt (read from file header during decryption, or
        newly generated during encryption).

    Returns
    -------
    bytes
        32-byte symmetric key suitable for AES-256.

    Security Notes
    --------------
    - The password string is encoded to UTF-8 bytes and passed directly to
      argon2; no additional hashing step is needed.
    - The returned key is kept only in memory; callers must not persist it.
    """
    key = hash_secret_raw(
        secret=password.encode("utf-8"),
        salt=salt,
        time_cost=ARGON2_TIME_COST,
        memory_cost=ARGON2_MEMORY_COST,
        parallelism=ARGON2_PARALLELISM,
        hash_len=KEY_SIZE,
        type=Type.ID,
    )
    return key


# ---------------------------------------------------------------------------
# Low-level encrypt / decrypt
# ---------------------------------------------------------------------------

def _build_header(
    salt: bytes,
    nonce: bytes,
    filename: str,
    compressed: bool,
) -> bytes:
    """Serialise the fixed + variable header into bytes."""
    fname_bytes = filename.encode("utf-8")
    fname_len   = len(fname_bytes)
    if fname_len > 65535:
        raise EncryptionError("Filename too long (max 65535 UTF-8 bytes).")

    fixed = struct.pack(
        HEADER_FIXED_FMT,
        MAGIC,
        VERSION,
        salt,
        nonce,
        0x01 if compressed else 0x00,
        fname_len,
    )
    return fixed + fname_bytes


def _parse_header(data: bytes):
    """
    Parse the binary header from *data* (bytes-like object).

    Returns
    -------
    tuple : (salt, nonce, compressed, filename, header_size)
        header_size = total bytes consumed by the header (fixed + filename).
    """
    if len(data) < HEADER_FIXED_SIZE:
        raise DecryptionError("File too small to be a valid SecureVault archive.")

    magic, version, salt, nonce, compressed_flag, fname_len = struct.unpack_from(
        HEADER_FIXED_FMT, data
    )

    if magic != MAGIC:
        raise DecryptionError(
            "Not a SecureVault file.  Magic bytes mismatch."
        )
    if version != VERSION:
        raise DecryptionError(
            f"Unsupported file format version: {version}."
        )

    fname_start = HEADER_FIXED_SIZE
    fname_end   = fname_start + fname_len

    if len(data) < fname_end:
        raise DecryptionError("Truncated header: cannot read filename.")

    filename  = data[fname_start:fname_end].decode("utf-8")
    compressed = compressed_flag == 0x01
    header_size = fname_end

    return salt, nonce, compressed, filename, header_size


def encrypt_bytes(
    plaintext: bytes,
    password: str,
    original_filename: str,
    compress: bool = False,
    progress_cb: Optional[Callable[[int], None]] = None,
) -> bytes:
    """
    Encrypt *plaintext* bytes and return a complete SecureVault archive.

    Parameters
    ----------
    plaintext        : Raw file content.
    password         : User-supplied password.
    original_filename: Original file name (stored in header for restoration).
    compress         : If True, gzip-compress before encrypting.
    progress_cb      : Optional callback(percent: int) called at key stages.

    Returns
    -------
    bytes : Complete encrypted archive ready to be written to *.enc* file.
    """
    try:
        # 1. Optionally compress
        if progress_cb:
            progress_cb(5)

        payload = plaintext
        if compress:
            buf = io.BytesIO()
            with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=6) as gz:
                gz.write(plaintext)
            payload = buf.getvalue()

        if progress_cb:
            progress_cb(15)

        # 2. Generate salt & nonce
        salt  = secrets.token_bytes(SALT_SIZE)
        nonce = secrets.token_bytes(NONCE_SIZE)

        # 3. Derive key (most CPU-intensive step)
        key = derive_key(password, salt)

        if progress_cb:
            progress_cb(60)

        # 4. Encrypt with AES-256-GCM
        aesgcm     = AESGCM(key)
        ciphertext = aesgcm.encrypt(nonce, payload, None)  # tag appended

        # Scrub key from memory immediately
        del key

        if progress_cb:
            progress_cb(80)

        # 5. Build archive
        header   = _build_header(salt, nonce, original_filename, compress)
        data_len = struct.pack(">Q", len(ciphertext))   # uint64
        archive  = header + data_len + ciphertext

        if progress_cb:
            progress_cb(100)

        return archive

    except (OSError, ValueError) as exc:
        raise EncryptionError(f"Encryption failed: {exc}") from exc


def decrypt_bytes(
    archive: bytes,
    password: str,
    progress_cb: Optional[Callable[[int], None]] = None,
) -> tuple[bytes, str]:
    """
    Decrypt a SecureVault archive.

    Parameters
    ----------
    archive     : Full content of the *.enc* file.
    password    : User-supplied password.
    progress_cb : Optional callback(percent: int).

    Returns
    -------
    (plaintext: bytes, original_filename: str)

    Raises
    ------
    DecryptionError
        On wrong password, tampered data, or invalid format.
    """
    try:
        if progress_cb:
            progress_cb(5)

        # 1. Parse header
        salt, nonce, compressed, filename, header_size = _parse_header(archive)

        # 2. Read ciphertext length
        len_field_end = header_size + 8
        if len(archive) < len_field_end:
            raise DecryptionError("Truncated archive: missing data-length field.")

        (data_len,) = struct.unpack_from(">Q", archive, header_size)
        cipher_start = len_field_end
        cipher_end   = cipher_start + data_len

        if len(archive) < cipher_end:
            raise DecryptionError("Truncated archive: ciphertext shorter than declared.")

        ciphertext = archive[cipher_start:cipher_end]

        if progress_cb:
            progress_cb(15)

        # 3. Derive key
        key = derive_key(password, salt)

        if progress_cb:
            progress_cb(60)

        # 4. Decrypt (raises InvalidTag if wrong password or tampered)
        aesgcm = AESGCM(key)
        try:
            payload = aesgcm.decrypt(nonce, ciphertext, None)
        except Exception:
            raise DecryptionError(
                "Incorrect password or corrupted file.\n"
                "Authentication tag verification failed."
            )
        finally:
            del key

        if progress_cb:
            progress_cb(80)

        # 5. Decompress if needed
        if compressed:
            try:
                buf     = io.BytesIO(payload)
                payload = gzip.decompress(buf.read())
            except OSError as exc:
                raise DecryptionError(
                    f"Decompression failed; archive may be corrupt: {exc}"
                ) from exc

        if progress_cb:
            progress_cb(100)

        return payload, filename

    except DecryptionError:
        raise
    except Exception as exc:
        raise DecryptionError(f"Decryption failed unexpectedly: {exc}") from exc


# ---------------------------------------------------------------------------
# High-level file-based API (used by worker threads)
# ---------------------------------------------------------------------------

def encrypt_file(
    source_path: Path,
    dest_path: Path,
    password: str,
    compress: bool = False,
    progress_cb: Optional[Callable[[int], None]] = None,
) -> None:
    """
    Encrypt *source_path* → *dest_path* (typically ``source_path.name + '.enc'``).

    Raises
    ------
    EncryptionError : On any failure.
    """
    if not source_path.exists():
        raise EncryptionError(f"Source file not found: {source_path}")

    try:
        plaintext = source_path.read_bytes()
    except PermissionError as exc:
        raise EncryptionError(f"Permission denied reading '{source_path}': {exc}") from exc
    except OSError as exc:
        raise EncryptionError(f"Cannot read '{source_path}': {exc}") from exc

    archive = encrypt_bytes(
        plaintext,
        password,
        source_path.name,
        compress=compress,
        progress_cb=progress_cb,
    )

    try:
        dest_path.write_bytes(archive)
    except PermissionError as exc:
        raise EncryptionError(f"Permission denied writing '{dest_path}': {exc}") from exc
    except OSError as exc:
        if "No space" in str(exc) or exc.errno == 28:  # ENOSPC
            raise EncryptionError("Disk full.  Free up space and try again.") from exc
        raise EncryptionError(f"Cannot write '{dest_path}': {exc}") from exc


def decrypt_file(
    source_path: Path,
    dest_dir: Path,
    password: str,
    progress_cb: Optional[Callable[[int], None]] = None,
) -> Path:
    """
    Decrypt *source_path* (*.enc*) into *dest_dir*, restoring the original filename.

    Returns
    -------
    Path : The restored output file path.

    Raises
    ------
    DecryptionError : On any failure.
    """
    if not source_path.exists():
        raise DecryptionError(f"File not found: {source_path}")

    try:
        archive = source_path.read_bytes()
    except PermissionError as exc:
        raise DecryptionError(f"Permission denied reading '{source_path}': {exc}") from exc
    except OSError as exc:
        raise DecryptionError(f"Cannot read '{source_path}': {exc}") from exc

    plaintext, original_filename = decrypt_bytes(archive, password, progress_cb)

    # Sanitise the restored filename (prevent directory traversal)
    safe_name = Path(original_filename).name  # strip any directory component
    if not safe_name:
        safe_name = source_path.stem  # fallback

    out_path = dest_dir / safe_name

    # Avoid clobbering existing files
    if out_path.exists():
        stem   = out_path.stem
        suffix = "".join(out_path.suffixes)
        counter = 1
        while out_path.exists():
            out_path = dest_dir / f"{stem}_{counter}{suffix}"
            counter += 1

    try:
        out_path.write_bytes(plaintext)
    except PermissionError as exc:
        raise DecryptionError(f"Permission denied writing '{out_path}': {exc}") from exc
    except OSError as exc:
        if "No space" in str(exc) or exc.errno == 28:
            raise DecryptionError("Disk full.  Free up space and try again.") from exc
        raise DecryptionError(f"Cannot write '{out_path}': {exc}") from exc

    return out_path

"""
SecureVault Secure Deletion Utility
-------------------------------------
Implements multi-pass file overwrite (DOD 5220.22-M inspired) before deletion.

Note: On SSDs / flash storage, overwrite-based secure deletion is not
      guaranteed to work at the hardware level (wear levelling, etc.).
      This implementation provides best-effort secure deletion for HDD
      and is better than a simple `os.remove()` on any medium.
"""

import os
import secrets
from pathlib import Path


# Number of overwrite passes
OVERWRITE_PASSES = 3


def secure_delete(file_path: Path) -> None:
    """
    Securely delete *file_path* using multi-pass overwrite then removal.

    Pass 1 : Overwrite with random bytes.
    Pass 2 : Overwrite with 0x00 bytes.
    Pass 3 : Overwrite with random bytes again.
    Final  : Delete the file.

    Parameters
    ----------
    file_path : Path
        Absolute path to the file to destroy.

    Raises
    ------
    PermissionError : If the OS denies access.
    OSError         : On other I/O failures.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    file_size = file_path.stat().st_size

    with open(file_path, "r+b") as f:
        for pass_num in range(OVERWRITE_PASSES):
            f.seek(0)
            if pass_num == 1:
                # Zero-fill pass
                chunk_size = 65536  # 64 KiB chunks
                remaining  = file_size
                while remaining > 0:
                    write_size = min(chunk_size, remaining)
                    f.write(b"\x00" * write_size)
                    remaining -= write_size
            else:
                # Random data pass
                chunk_size = 65536
                remaining  = file_size
                while remaining > 0:
                    write_size = min(chunk_size, remaining)
                    f.write(secrets.token_bytes(write_size))
                    remaining -= write_size
            f.flush()
            os.fsync(f.fileno())

    # Finally, delete the file
    file_path.unlink()

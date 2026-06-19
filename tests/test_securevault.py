"""
SecureVault – Unit Tests
"""

import gzip
import os
import struct
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from crypto.engine import (
    encrypt_bytes, decrypt_bytes,
    encrypt_file, decrypt_file,
    EncryptionError, DecryptionError,
    MAGIC, HEADER_FIXED_FMT, HEADER_FIXED_SIZE,
)
from utils.password_utils import analyse_password, generate_secure_password, StrengthLevel


# ─── Helpers ──────────────────────────────────────────────────────────────────

GOOD_PASSWORD  = "Tr0ub4dor&3_SecureVault!"
WRONG_PASSWORD = "WrongP@ssw0rd!"

SAMPLE_PLAINTEXT = b"Hello, SecureVault! " * 500   # 10 000 bytes


# ─── Encryption / Decryption roundtrip ────────────────────────────────────────

class TestEncryptDecryptRoundtrip(unittest.TestCase):

    def test_basic_roundtrip(self):
        archive = encrypt_bytes(SAMPLE_PLAINTEXT, GOOD_PASSWORD, "sample.txt")
        plaintext, fname = decrypt_bytes(archive, GOOD_PASSWORD)
        self.assertEqual(plaintext, SAMPLE_PLAINTEXT)
        self.assertEqual(fname, "sample.txt")

    def test_roundtrip_with_compression(self):
        archive = encrypt_bytes(
            SAMPLE_PLAINTEXT, GOOD_PASSWORD, "sample.txt", compress=True
        )
        plaintext, fname = decrypt_bytes(archive, GOOD_PASSWORD)
        self.assertEqual(plaintext, SAMPLE_PLAINTEXT)

    def test_binary_file_roundtrip(self):
        """Any binary content must survive encrypt → decrypt unchanged."""
        binary_data = os.urandom(8192)
        archive = encrypt_bytes(binary_data, GOOD_PASSWORD, "random.bin")
        recovered, _ = decrypt_bytes(archive, GOOD_PASSWORD)
        self.assertEqual(binary_data, recovered)

    def test_empty_file(self):
        archive = encrypt_bytes(b"", GOOD_PASSWORD, "empty.txt")
        recovered, _ = decrypt_bytes(archive, GOOD_PASSWORD)
        self.assertEqual(recovered, b"")

    def test_unicode_filename(self):
        archive = encrypt_bytes(b"data", GOOD_PASSWORD, "документ.pdf")
        _, fname = decrypt_bytes(archive, GOOD_PASSWORD)
        self.assertEqual(fname, "документ.pdf")

    def test_progress_callback(self):
        values = []
        encrypt_bytes(
            SAMPLE_PLAINTEXT, GOOD_PASSWORD, "cb.txt",
            progress_cb=lambda p: values.append(p),
        )
        self.assertTrue(len(values) > 0)
        self.assertGreaterEqual(values[-1], 90)

    def test_archive_starts_with_magic(self):
        archive = encrypt_bytes(b"test", GOOD_PASSWORD, "t.txt")
        self.assertTrue(archive.startswith(MAGIC))


# ─── Wrong password detection ──────────────────────────────────────────────────

class TestWrongPassword(unittest.TestCase):

    def _archive(self):
        return encrypt_bytes(SAMPLE_PLAINTEXT, GOOD_PASSWORD, "data.bin")

    def test_wrong_password_raises(self):
        archive = self._archive()
        with self.assertRaises(DecryptionError):
            decrypt_bytes(archive, WRONG_PASSWORD)

    def test_empty_password_raises(self):
        archive = self._archive()
        with self.assertRaises(DecryptionError):
            decrypt_bytes(archive, "")

    def test_error_message_contains_hint(self):
        archive = self._archive()
        try:
            decrypt_bytes(archive, WRONG_PASSWORD)
            self.fail("Expected DecryptionError")
        except DecryptionError as exc:
            self.assertIn("Incorrect password", str(exc))


# ─── Corrupted file detection ─────────────────────────────────────────────────

class TestCorruptedFile(unittest.TestCase):

    def _archive(self):
        return bytearray(encrypt_bytes(SAMPLE_PLAINTEXT, GOOD_PASSWORD, "data.bin"))

    def test_truncated_archive(self):
        archive = bytes(self._archive()[:20])
        with self.assertRaises(DecryptionError):
            decrypt_bytes(archive, GOOD_PASSWORD)

    def test_bit_flip_in_ciphertext(self):
        archive = self._archive()
        # Flip a byte deep in the ciphertext region
        mid = len(archive) // 2
        archive[mid] ^= 0xFF
        with self.assertRaises(DecryptionError):
            decrypt_bytes(bytes(archive), GOOD_PASSWORD)

    def test_wrong_magic_raises(self):
        archive = self._archive()
        archive[0:4] = b"XXXX"
        with self.assertRaises(DecryptionError):
            decrypt_bytes(bytes(archive), GOOD_PASSWORD)

    def test_empty_bytes_raises(self):
        with self.assertRaises(DecryptionError):
            decrypt_bytes(b"", GOOD_PASSWORD)

    def test_random_bytes_raises(self):
        with self.assertRaises(DecryptionError):
            decrypt_bytes(os.urandom(512), GOOD_PASSWORD)


# ─── File-level API ───────────────────────────────────────────────────────────

class TestFileAPI(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.src = Path(self.tmp) / "document.txt"
        self.src.write_bytes(SAMPLE_PLAINTEXT)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_encrypt_creates_enc_file(self):
        dest = Path(self.tmp) / "document.txt.enc"
        encrypt_file(self.src, dest, GOOD_PASSWORD)
        self.assertTrue(dest.exists())
        self.assertGreater(dest.stat().st_size, 0)

    def test_decrypt_restores_file(self):
        dest = Path(self.tmp) / "document.txt.enc"
        encrypt_file(self.src, dest, GOOD_PASSWORD)
        out = decrypt_file(dest, Path(self.tmp), GOOD_PASSWORD)
        self.assertTrue(out.exists())
        self.assertEqual(out.read_bytes(), SAMPLE_PLAINTEXT)

    def test_decrypt_restores_original_name(self):
        dest = Path(self.tmp) / "document.txt.enc"
        encrypt_file(self.src, dest, GOOD_PASSWORD)
        out = decrypt_file(dest, Path(self.tmp), GOOD_PASSWORD)
        # Out filename should be "document.txt" or "document_1.txt" if original exists
        self.assertIn("document", out.name)

    def test_missing_source_raises(self):
        with self.assertRaises(EncryptionError):
            encrypt_file(Path("/nonexistent/file.txt"), Path(self.tmp) / "x.enc", GOOD_PASSWORD)

    def test_decrypt_wrong_password_raises(self):
        dest = Path(self.tmp) / "document.txt.enc"
        encrypt_file(self.src, dest, GOOD_PASSWORD)
        with self.assertRaises(DecryptionError):
            decrypt_file(dest, Path(self.tmp), WRONG_PASSWORD)


# ─── Batch simulation ─────────────────────────────────────────────────────────

class TestBatchOperations(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_batch_encrypt_decrypt(self):
        """Encrypt 5 files, decrypt all, verify content matches."""
        files = {}
        for i in range(5):
            p = Path(self.tmp) / f"file_{i}.bin"
            data = os.urandom(1024 * (i + 1))
            p.write_bytes(data)
            files[p] = data

        # Encrypt
        enc_files = []
        for src, _ in files.items():
            dst = Path(self.tmp) / (src.name + ".enc")
            encrypt_file(src, dst, GOOD_PASSWORD)
            enc_files.append(dst)

        # Decrypt into a sub-directory
        out_dir = Path(self.tmp) / "recovered"
        out_dir.mkdir()
        for enc in enc_files:
            decrypt_file(enc, out_dir, GOOD_PASSWORD)

        # Verify
        for src, original_data in files.items():
            recovered = out_dir / src.name
            self.assertTrue(recovered.exists(), f"Missing: {src.name}")
            self.assertEqual(recovered.read_bytes(), original_data)


# ─── Password Utils ───────────────────────────────────────────────────────────

class TestPasswordAnalysis(unittest.TestCase):

    def test_very_weak(self):
        r = analyse_password("abc")
        self.assertLessEqual(r.level, StrengthLevel.WEAK)

    def test_weak(self):
        r = analyse_password("password")
        self.assertLessEqual(r.level, StrengthLevel.MEDIUM)

    def test_strong(self):
        r = analyse_password("Tr0ub4dor&3_Long!")
        self.assertGreaterEqual(r.level, StrengthLevel.STRONG)

    def test_very_strong(self):
        r = analyse_password("Xy!9#mPqR$2vLzW@kN^7dAeB")
        self.assertGreaterEqual(r.level, StrengthLevel.STRONG)

    def test_empty_password(self):
        r = analyse_password("")
        self.assertEqual(r.level, StrengthLevel.VERY_WEAK)

    def test_suggestions_for_weak(self):
        r = analyse_password("abc")
        self.assertGreater(len(r.suggestions), 0)

    def test_generate_password_length(self):
        pwd = generate_secure_password(24)
        self.assertEqual(len(pwd), 24)

    def test_generate_password_complexity(self):
        pwd = generate_secure_password(24)
        r = analyse_password(pwd)
        self.assertGreaterEqual(r.level, StrengthLevel.STRONG)

    def test_generated_has_all_classes(self):
        import re
        for _ in range(10):
            pwd = generate_secure_password()
            self.assertTrue(re.search(r"[A-Z]", pwd), "Missing uppercase")
            self.assertTrue(re.search(r"[a-z]", pwd), "Missing lowercase")
            self.assertTrue(re.search(r"\d",   pwd), "Missing digit")
            self.assertTrue(re.search(r"[^A-Za-z0-9]", pwd), "Missing symbol")


if __name__ == "__main__":
    unittest.main(verbosity=2)

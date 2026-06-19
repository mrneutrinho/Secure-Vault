"""
SecureVault – Background Worker Threads
-----------------------------------------
Runs encryption and decryption in a separate QThread so the GUI stays
responsive during the CPU-intensive Argon2id key-derivation step.
"""

from pathlib import Path
from typing import Callable, Optional

from PyQt6.QtCore import QThread, pyqtSignal


class EncryptWorker(QThread):
    """
    Worker thread that encrypts one or more files sequentially.

    Signals
    -------
    progress(int)
        Overall progress 0-100 for the current file.
    file_done(str, str)
        Emitted when a single file finishes: (source_path, dest_path).
    all_done(int, int)
        Emitted when the batch finishes: (success_count, failure_count).
    error(str, str)
        Emitted on failure: (source_path, error_message).
    """

    progress  = pyqtSignal(int)
    file_done = pyqtSignal(str, str)
    all_done  = pyqtSignal(int, int)
    error     = pyqtSignal(str, str)

    def __init__(
        self,
        files: list[Path],
        password: str,
        compress: bool = False,
        secure_delete: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self._files         = files
        self._password      = password
        self._compress      = compress
        self._secure_delete = secure_delete

    def run(self) -> None:
        from crypto.engine import encrypt_file, EncryptionError
        from utils.secure_delete import secure_delete as do_secure_delete

        success = 0
        failure = 0
        total   = len(self._files)

        for idx, src in enumerate(self._files):
            dest = src.parent / (src.name + ".enc")

            # Per-file progress offset so overall bar advances
            base = int((idx / total) * 100)
            span = 100 // total

            def _cb(pct: int, _base=base, _span=span) -> None:
                self.progress.emit(_base + int(pct * _span / 100))

            try:
                encrypt_file(src, dest, self._password, self._compress, _cb)

                if self._secure_delete and src.exists():
                    do_secure_delete(src)

                success += 1
                self.file_done.emit(str(src), str(dest))
            except EncryptionError as exc:
                failure += 1
                self.error.emit(str(src), str(exc))
            except Exception as exc:
                failure += 1
                self.error.emit(str(src), f"Unexpected error: {exc}")

        self.progress.emit(100)
        self.all_done.emit(success, failure)
        # Scrub password from memory
        self._password = ""


class DecryptWorker(QThread):
    """
    Worker thread that decrypts one or more *.enc* files sequentially.

    Signals
    -------
    progress(int)
        Overall progress 0-100.
    file_done(str, str)
        (source_path, restored_path)
    all_done(int, int)
        (success_count, failure_count)
    error(str, str)
        (source_path, error_message)
    """

    progress  = pyqtSignal(int)
    file_done = pyqtSignal(str, str)
    all_done  = pyqtSignal(int, int)
    error     = pyqtSignal(str, str)

    def __init__(
        self,
        files: list[Path],
        password: str,
        dest_dir: Optional[Path] = None,
        parent=None,
    ):
        super().__init__(parent)
        self._files    = files
        self._password = password
        self._dest_dir = dest_dir  # None → same directory as source

    def run(self) -> None:
        from crypto.engine import decrypt_file, DecryptionError

        success = 0
        failure = 0
        total   = len(self._files)

        for idx, src in enumerate(self._files):
            dest_dir = self._dest_dir or src.parent

            base = int((idx / total) * 100)
            span = 100 // total

            def _cb(pct: int, _base=base, _span=span) -> None:
                self.progress.emit(_base + int(pct * _span / 100))

            try:
                out_path = decrypt_file(src, dest_dir, self._password, _cb)
                success += 1
                self.file_done.emit(str(src), str(out_path))
            except DecryptionError as exc:
                failure += 1
                self.error.emit(str(src), str(exc))
            except Exception as exc:
                failure += 1
                self.error.emit(str(src), f"Unexpected error: {exc}")

        self.progress.emit(100)
        self.all_done.emit(success, failure)
        self._password = ""

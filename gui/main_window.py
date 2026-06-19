"""
SecureVault – Main Application Window
"""

import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QFont, QIcon, QColor, QPalette
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QProgressBar, QCheckBox,
    QFileDialog, QFrame, QListWidget, QListWidgetItem, QTabWidget,
    QGroupBox, QMessageBox, QSplitter, QScrollArea, QSizePolicy,
)

from gui.styles import STYLESHEET, COLORS
from gui.workers import EncryptWorker, DecryptWorker
from utils.password_utils import analyse_password, generate_secure_password, StrengthLevel


class DropZone(QFrame):
    """Drag-and-drop file target area."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("drop_zone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(100)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._files_dropped_cb = None

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon_lbl = QLabel("📂", self)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("font-size: 36px; background: transparent;")

        text_lbl = QLabel("Drop files here  or  click to browse", self)
        text_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text_lbl.setStyleSheet(
            f"color: {COLORS['text_secondary']}; font-size: 13px;"
            "background: transparent;"
        )

        layout.addWidget(icon_lbl)
        layout.addWidget(text_lbl)

    def set_callback(self, cb):
        self._files_dropped_cb = cb

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet(
                f"QFrame#drop_zone {{ background-color: {COLORS['accent_dim']};"
                f"border: 2px dashed {COLORS['accent']}; border-radius: 12px; }}"
            )

    def dragLeaveEvent(self, event):
        self.setStyleSheet("")

    def dropEvent(self, event: QDropEvent):
        self.setStyleSheet("")
        paths = [Path(u.toLocalFile()) for u in event.mimeData().urls()
                 if Path(u.toLocalFile()).is_file()]
        if paths and self._files_dropped_cb:
            self._files_dropped_cb(paths)

    def mousePressEvent(self, event):
        if self._files_dropped_cb:
            self._files_dropped_cb(None)  # signal to open dialog


class PasswordStrengthBar(QWidget):
    """Compound widget: password line-edit + strength indicator."""

    def __init__(self, placeholder: str = "Password", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Input row
        row = QHBoxLayout()
        row.setSpacing(6)

        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText(placeholder)
        self.line_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.line_edit.textChanged.connect(self._update_strength)

        self._show_btn = QPushButton("👁")
        self._show_btn.setObjectName("btn_icon")
        self._show_btn.setFixedWidth(36)
        self._show_btn.setCheckable(True)
        self._show_btn.setToolTip("Show / Hide password")
        self._show_btn.toggled.connect(self._toggle_visibility)

        row.addWidget(self.line_edit)
        row.addWidget(self._show_btn)
        layout.addLayout(row)

        # Strength bar
        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setFixedHeight(6)
        self._bar.setTextVisible(False)
        layout.addWidget(self._bar)

        # Strength label
        self._lbl = QLabel("Enter a password")
        self._lbl.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        layout.addWidget(self._lbl)

    def text(self) -> str:
        return self.line_edit.text()

    def setText(self, txt: str):
        self.line_edit.setText(txt)

    def setReadOnly(self, val: bool):
        self.line_edit.setReadOnly(val)

    def _toggle_visibility(self, checked: bool):
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self.line_edit.setEchoMode(mode)

    def _update_strength(self, text: str):
        if not text:
            self._bar.setValue(0)
            self._bar.setStyleSheet("")
            self._lbl.setText("Enter a password")
            self._lbl.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
            return

        result = analyse_password(text)
        self._bar.setValue(result.score)
        self._bar.setStyleSheet(
            f"QProgressBar::chunk {{ background: {result.color}; border-radius: 3px; }}"
        )
        tip = result.label
        if result.suggestions:
            tip += " – " + result.suggestions[0]
        self._lbl.setText(tip)
        self._lbl.setStyleSheet(f"color: {result.color}; font-size: 11px;")

    def get_analysis(self):
        return analyse_password(self.text()) if self.text() else None


class HistoryPanel(QWidget):
    """Session-only history of operations."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        hdr = QLabel("SESSION HISTORY")
        hdr.setObjectName("history_header")
        layout.addWidget(hdr)

        self._list = QListWidget()
        self._list.setFixedHeight(200)
        layout.addWidget(self._list)

        btn_clear = QPushButton("Clear History")
        btn_clear.setObjectName("btn_secondary")
        btn_clear.clicked.connect(self._list.clear)
        layout.addWidget(btn_clear)

    def add_entry(self, icon: str, action: str, filename: str, dest: str = ""):
        text = f"{icon}  [{action}]  {filename}"
        if dest:
            text += f"  →  {Path(dest).name}"
        item = QListWidgetItem(text)
        item.setToolTip(dest or filename)
        self._list.insertItem(0, item)


class MainWindow(QMainWindow):
    """SecureVault main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("SecureVault – File Encryption")
        self.setMinimumSize(820, 680)
        self.resize(980, 760)
        self.setAcceptDrops(True)

        self._selected_files: list[Path] = []
        self._worker = None

        self._build_ui()

    # ------------------------------------------------------------------ build
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Left sidebar
        sidebar = self._make_sidebar()
        root.addWidget(sidebar)

        # Main panel (tab widget)
        main_panel = self._make_main_panel()
        root.addWidget(main_panel, stretch=1)

    def _make_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setFixedWidth(240)
        sidebar.setStyleSheet(
            f"background-color: {COLORS['bg_darkest']};"
            f"border-right: 1px solid {COLORS['border_subtle']};"
        )
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(20, 30, 20, 20)
        layout.setSpacing(10)

        # Brand
        brand_icon = QLabel("🔐")
        brand_icon.setStyleSheet("font-size: 42px; background: transparent;")
        brand_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(brand_icon)

        title = QLabel("SecureVault")
        title.setObjectName("title_label")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("AES-256-GCM · Argon2id")
        subtitle.setObjectName("subtitle_label")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        layout.addSpacing(20)

        # Divider
        div = QFrame()
        div.setFrameShape(QFrame.Shape.HLine)
        div.setStyleSheet(f"color: {COLORS['border']};")
        layout.addWidget(div)
        layout.addSpacing(10)

        # Status
        status_hdr = QLabel("STATUS")
        status_hdr.setObjectName("section_label")
        layout.addWidget(status_hdr)

        self._status_label = QLabel("Ready")
        self._status_label.setObjectName("status_label")
        self._status_label.setWordWrap(True)
        layout.addWidget(self._status_label)

        layout.addSpacing(16)

        # Progress
        prog_hdr = QLabel("PROGRESS")
        prog_hdr.setObjectName("section_label")
        layout.addWidget(prog_hdr)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        layout.addWidget(self._progress)

        layout.addStretch()

        # History panel
        self._history = HistoryPanel()
        layout.addWidget(self._history)

        return sidebar

    def _make_main_panel(self) -> QWidget:
        panel = QWidget()
        panel.setStyleSheet(f"background-color: {COLORS['bg_dark']};")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(30, 30, 30, 24)
        layout.setSpacing(16)

        # Tabs: Single File / Batch
        tabs = QTabWidget()
        tabs.addTab(self._make_single_tab(), "⚡  Single File")
        tabs.addTab(self._make_batch_tab(), "📦  Batch")
        layout.addWidget(tabs)

        return panel

    def _make_single_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # Drop zone
        self._drop_zone = DropZone()
        self._drop_zone.set_callback(self._handle_drop_single)
        layout.addWidget(self._drop_zone)

        # Selected files label
        self._file_label = QLabel("No file selected.")
        self._file_label.setStyleSheet(
            f"color: {COLORS['text_secondary']}; font-size: 12px; padding: 4px 0;"
        )
        self._file_label.setWordWrap(True)
        layout.addWidget(self._file_label)

        # Password group
        pw_group = QGroupBox("Passphrase")
        pw_layout = QVBoxLayout(pw_group)
        pw_layout.setSpacing(10)

        self._pw = PasswordStrengthBar("Enter password…")
        pw_layout.addWidget(self._pw)

        self._pw_confirm = PasswordStrengthBar("Confirm password…")
        pw_layout.addWidget(self._pw_confirm)

        # Generate password row
        gen_row = QHBoxLayout()
        self._gen_btn = QPushButton("🎲  Generate Secure Password")
        self._gen_btn.setObjectName("btn_generate")
        self._gen_btn.clicked.connect(self._generate_password)
        gen_row.addWidget(self._gen_btn)
        gen_row.addStretch()
        pw_layout.addLayout(gen_row)

        layout.addWidget(pw_group)

        # Options row
        opts_layout = QHBoxLayout()
        self._compress_cb = QCheckBox("Compress before encryption (gzip)")
        self._compress_cb.setChecked(False)
        opts_layout.addWidget(self._compress_cb)

        self._secure_del_cb = QCheckBox("Securely delete original after encryption")
        self._secure_del_cb.setChecked(False)
        self._secure_del_cb.stateChanged.connect(self._warn_secure_delete)
        opts_layout.addWidget(self._secure_del_cb)
        opts_layout.addStretch()
        layout.addLayout(opts_layout)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self._enc_btn = QPushButton("🔒  Encrypt")
        self._enc_btn.setObjectName("btn_primary")
        self._enc_btn.clicked.connect(self._start_encrypt)

        self._dec_btn = QPushButton("🔓  Decrypt")
        self._dec_btn.setObjectName("btn_danger")
        self._dec_btn.clicked.connect(self._start_decrypt)

        btn_row.addWidget(self._enc_btn)
        btn_row.addWidget(self._dec_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()
        return w

    def _make_batch_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        info = QLabel(
            "Add multiple files to process in sequence.\n"
            "All files use the same password."
        )
        info.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px;")
        layout.addWidget(info)

        self._batch_drop = DropZone()
        self._batch_drop.set_callback(self._handle_drop_batch)
        layout.addWidget(self._batch_drop)

        # File list
        self._batch_list = QListWidget()
        self._batch_list.setFixedHeight(130)
        layout.addWidget(self._batch_list)

        # Clear button
        clear_row = QHBoxLayout()
        clear_btn = QPushButton("🗑  Clear List")
        clear_btn.setObjectName("btn_secondary")
        clear_btn.clicked.connect(self._clear_batch)
        clear_row.addWidget(clear_btn)
        clear_row.addStretch()
        layout.addLayout(clear_row)

        # Shared password
        pw_group = QGroupBox("Passphrase (shared)")
        pw_layout = QVBoxLayout(pw_group)
        self._batch_pw = PasswordStrengthBar("Enter password for all files…")
        pw_layout.addWidget(self._batch_pw)

        gen_btn2 = QPushButton("🎲  Generate Secure Password")
        gen_btn2.setObjectName("btn_generate")
        gen_btn2.clicked.connect(self._generate_batch_password)
        pw_layout.addWidget(gen_btn2)
        layout.addWidget(pw_group)

        # Options
        opts = QHBoxLayout()
        self._batch_compress_cb = QCheckBox("Compress before encryption")
        self._batch_secure_del_cb = QCheckBox("Securely delete originals")
        opts.addWidget(self._batch_compress_cb)
        opts.addWidget(self._batch_secure_del_cb)
        opts.addStretch()
        layout.addLayout(opts)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        b_enc = QPushButton("🔒  Batch Encrypt")
        b_enc.setObjectName("btn_primary")
        b_enc.clicked.connect(self._batch_encrypt)
        b_dec = QPushButton("🔓  Batch Decrypt")
        b_dec.setObjectName("btn_danger")
        b_dec.clicked.connect(self._batch_decrypt)
        btn_row.addWidget(b_enc)
        btn_row.addWidget(b_dec)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()
        return w

    # --------------------------------------------------------------- handlers
    def _handle_drop_single(self, paths):
        if paths is None:
            # open dialog
            paths, _ = QFileDialog.getOpenFileNames(self, "Select Files")
            paths = [Path(p) for p in paths]
        if paths:
            self._selected_files = paths
            names = ", ".join(p.name for p in paths[:5])
            if len(paths) > 5:
                names += f" …+{len(paths)-5} more"
            self._file_label.setText(f"Selected: {names}")

    def _handle_drop_batch(self, paths):
        if paths is None:
            chosen, _ = QFileDialog.getOpenFileNames(self, "Select Files for Batch")
            paths = [Path(p) for p in chosen]
        if paths:
            for p in paths:
                if not any(self._batch_list.item(i).data(Qt.ItemDataRole.UserRole) == str(p)
                           for i in range(self._batch_list.count())):
                    item = QListWidgetItem(f"  {p.name}")
                    item.setData(Qt.ItemDataRole.UserRole, str(p))
                    item.setToolTip(str(p))
                    self._batch_list.addItem(item)

    def _clear_batch(self):
        self._batch_list.clear()

    def _generate_password(self):
        pwd = generate_secure_password()
        self._pw.setText(pwd)
        self._pw_confirm.setText(pwd)

    def _generate_batch_password(self):
        self._batch_pw.setText(generate_secure_password())

    def _warn_secure_delete(self, state):
        if state == Qt.CheckState.Checked.value:
            reply = QMessageBox.warning(
                self,
                "⚠️  Secure Delete Warning",
                "Enabling this will PERMANENTLY destroy the original file\n"
                "after successful encryption using a multi-pass overwrite.\n\n"
                "This cannot be undone. Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                self._secure_del_cb.setChecked(False)

    def _validate_password_for_encrypt(self, pw_widget, confirm_widget) -> str | None:
        """Return password string or None if validation fails."""
        pw  = pw_widget.text()
        cfm = confirm_widget.text()

        if not pw:
            QMessageBox.warning(self, "Password Required", "Please enter a password.")
            return None

        analysis = analyse_password(pw)
        if analysis.level < StrengthLevel.MEDIUM:
            reply = QMessageBox.question(
                self,
                "Weak Password",
                f"Password strength: {analysis.label}\n\n"
                "A weak password greatly reduces security.\n"
                "Encrypt anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return None

        if pw != cfm:
            QMessageBox.critical(self, "Passwords Don't Match",
                                 "Password and confirmation do not match.")
            return None
        return pw

    def _get_batch_files(self) -> list[Path]:
        return [
            Path(self._batch_list.item(i).data(Qt.ItemDataRole.UserRole))
            for i in range(self._batch_list.count())
        ]

    # ----------------------------------------------------------- single ops
    def _start_encrypt(self):
        if not self._selected_files:
            QMessageBox.warning(self, "No File", "Please select at least one file.")
            return
        pw = self._validate_password_for_encrypt(self._pw, self._pw_confirm)
        if pw is None:
            return
        self._run_encrypt(
            self._selected_files, pw,
            self._compress_cb.isChecked(),
            self._secure_del_cb.isChecked(),
        )

    def _start_decrypt(self):
        files = self._selected_files
        if not files:
            QMessageBox.warning(self, "No File", "Please select a .enc file.")
            return
        pw = self._pw.text()
        if not pw:
            QMessageBox.warning(self, "Password Required", "Please enter the password.")
            return
        self._run_decrypt(files, pw)

    # ----------------------------------------------------------- batch ops
    def _batch_encrypt(self):
        files = self._get_batch_files()
        if not files:
            QMessageBox.warning(self, "No Files", "Add files to the batch list first.")
            return
        pw = self._batch_pw.text()
        if not pw:
            QMessageBox.warning(self, "Password Required", "Please enter a password.")
            return
        self._run_encrypt(
            files, pw,
            self._batch_compress_cb.isChecked(),
            self._batch_secure_del_cb.isChecked(),
        )

    def _batch_decrypt(self):
        files = self._get_batch_files()
        if not files:
            QMessageBox.warning(self, "No Files", "Add .enc files to the batch list.")
            return
        pw = self._batch_pw.text()
        if not pw:
            QMessageBox.warning(self, "Password Required", "Please enter the password.")
            return
        self._run_decrypt(files, pw)

    # ------------------------------------------------------ run workers
    def _set_busy(self, busy: bool):
        self._enc_btn.setEnabled(not busy)
        self._dec_btn.setEnabled(not busy)
        if busy:
            self._progress.setValue(0)
            self._status_label.setText("Working…")
        else:
            self._status_label.setText("Done.")

    def _run_encrypt(self, files, pw, compress, secure_del):
        self._set_busy(True)
        self._worker = EncryptWorker(files, pw, compress, secure_del, self)
        self._worker.progress.connect(self._progress.setValue)
        self._worker.file_done.connect(
            lambda src, dst: self._history.add_entry("🔒", "ENCRYPTED", Path(src).name, dst)
        )
        self._worker.error.connect(self._on_error)
        self._worker.all_done.connect(self._on_all_done)
        self._worker.start()

    def _run_decrypt(self, files, pw):
        self._set_busy(True)
        self._worker = DecryptWorker(files, pw, parent=self)
        self._worker.progress.connect(self._progress.setValue)
        self._worker.file_done.connect(
            lambda src, dst: self._history.add_entry("🔓", "DECRYPTED", Path(src).name, dst)
        )
        self._worker.error.connect(self._on_error)
        self._worker.all_done.connect(self._on_all_done)
        self._worker.start()

    def _on_error(self, src: str, msg: str):
        QMessageBox.critical(
            self, "Operation Failed",
            f"File: {Path(src).name}\n\n{msg}",
        )

    def _on_all_done(self, success: int, failure: int):
        self._set_busy(False)
        if failure == 0:
            self._status_label.setText(f"✅  {success} file(s) processed successfully.")
            QMessageBox.information(
                self, "Complete",
                f"{success} file(s) processed successfully."
            )
        else:
            self._status_label.setText(
                f"⚠️  {success} succeeded, {failure} failed."
            )

"""
SecureVault – Design Tokens & Stylesheet
-----------------------------------------
All colours, sizes, and the complete Qt Style Sheet are defined here.
Import STYLESHEET and apply it via ``QApplication.setStyleSheet(STYLESHEET)``.
"""

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
COLORS = {
    # Backgrounds
    "bg_darkest":   "#0a0c12",
    "bg_dark":      "#0f1117",
    "bg_card":      "#161b27",
    "bg_elevated":  "#1e2535",
    "bg_input":     "#141822",
    "bg_hover":     "#252d3d",

    # Accent / brand
    "accent":       "#5b6af5",       # electric indigo
    "accent_hover": "#7b88ff",
    "accent_dim":   "#3a4580",
    "accent2":      "#00d4aa",       # teal-green

    # Semantic
    "success":      "#22c55e",
    "warning":      "#f59e0b",
    "danger":       "#ef4444",
    "info":         "#38bdf8",

    # Text
    "text_primary":   "#e8ecf6",
    "text_secondary": "#8b95b0",
    "text_muted":     "#4a5270",
    "text_disabled":  "#353d54",

    # Borders
    "border":         "#252d3d",
    "border_focus":   "#5b6af5",
    "border_subtle":  "#1c2234",

    # Strength bar
    "strength_vw":  "#e74c3c",
    "strength_w":   "#e67e22",
    "strength_m":   "#f1c40f",
    "strength_s":   "#2ecc71",
    "strength_vs":  "#00d4aa",
}

# ---------------------------------------------------------------------------
# Complete Qt Style Sheet
# ---------------------------------------------------------------------------
STYLESHEET = f"""
/* ─── Global ──────────────────────────────────────────────────────────── */
QWidget {{
    background-color: {COLORS['bg_dark']};
    color: {COLORS['text_primary']};
    font-family: 'Segoe UI', 'Inter', 'Noto Sans', system-ui, sans-serif;
    font-size: 13px;
}}

QMainWindow {{
    background-color: {COLORS['bg_darkest']};
}}

/* ─── Scroll Bars ─────────────────────────────────────────────────────── */
QScrollBar:vertical {{
    background: {COLORS['bg_dark']};
    width: 8px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {COLORS['bg_elevated']};
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {COLORS['accent_dim']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: {COLORS['bg_dark']};
    height: 8px;
    margin: 0;
}}
QScrollBar::handle:horizontal {{
    background: {COLORS['bg_elevated']};
    border-radius: 4px;
    min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {COLORS['accent_dim']};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ─── Labels ──────────────────────────────────────────────────────────── */
QLabel {{
    color: {COLORS['text_primary']};
    background: transparent;
}}
QLabel#title_label {{
    font-size: 26px;
    font-weight: 700;
    color: {COLORS['text_primary']};
    letter-spacing: 1px;
}}
QLabel#subtitle_label {{
    font-size: 12px;
    color: {COLORS['text_secondary']};
}}
QLabel#section_label {{
    font-size: 11px;
    font-weight: 600;
    color: {COLORS['text_secondary']};
    letter-spacing: 1.5px;
    text-transform: uppercase;
}}
QLabel#status_label {{
    font-size: 12px;
    color: {COLORS['text_secondary']};
    padding: 4px 0;
}}
QLabel#history_header {{
    font-size: 12px;
    font-weight: 700;
    color: {COLORS['accent']};
    letter-spacing: 1px;
}}

/* ─── Line Edits ──────────────────────────────────────────────────────── */
QLineEdit {{
    background-color: {COLORS['bg_input']};
    border: 1.5px solid {COLORS['border']};
    border-radius: 8px;
    padding: 10px 14px;
    color: {COLORS['text_primary']};
    font-size: 13px;
    selection-background-color: {COLORS['accent_dim']};
}}
QLineEdit:focus {{
    border-color: {COLORS['border_focus']};
    background-color: {COLORS['bg_card']};
}}
QLineEdit:disabled {{
    color: {COLORS['text_disabled']};
    border-color: {COLORS['border_subtle']};
}}
QLineEdit::placeholder {{
    color: {COLORS['text_muted']};
}}

/* ─── Push Buttons ────────────────────────────────────────────────────── */
QPushButton {{
    background-color: {COLORS['bg_elevated']};
    color: {COLORS['text_primary']};
    border: 1.5px solid {COLORS['border']};
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 13px;
    font-weight: 500;
    outline: none;
}}
QPushButton:hover {{
    background-color: {COLORS['bg_hover']};
    border-color: {COLORS['accent_dim']};
    color: {COLORS['text_primary']};
}}
QPushButton:pressed {{
    background-color: {COLORS['accent_dim']};
}}
QPushButton:disabled {{
    color: {COLORS['text_disabled']};
    border-color: {COLORS['border_subtle']};
    background-color: {COLORS['bg_card']};
}}

QPushButton#btn_primary {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 {COLORS['accent']}, stop:1 #7b55e8);
    color: #ffffff;
    border: none;
    font-weight: 600;
    font-size: 14px;
    padding: 12px 28px;
}}
QPushButton#btn_primary:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 {COLORS['accent_hover']}, stop:1 #9370ff);
}}
QPushButton#btn_primary:pressed {{
    background: {COLORS['accent_dim']};
}}

QPushButton#btn_danger {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #c0392b, stop:1 {COLORS['danger']});
    color: #ffffff;
    border: none;
    font-weight: 600;
    font-size: 14px;
    padding: 12px 28px;
}}
QPushButton#btn_danger:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #e74c3c, stop:1 #ff6b6b);
}}

QPushButton#btn_secondary {{
    background-color: transparent;
    border: 1.5px solid {COLORS['accent']};
    color: {COLORS['accent']};
    font-weight: 600;
}}
QPushButton#btn_secondary:hover {{
    background-color: {COLORS['accent_dim']};
    color: #ffffff;
}}

QPushButton#btn_generate {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #00b090, stop:1 {COLORS['accent2']});
    color: #ffffff;
    border: none;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    padding: 8px 14px;
}}
QPushButton#btn_generate:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #00cca8, stop:1 #4fffde);
}}

QPushButton#btn_icon {{
    background: transparent;
    border: none;
    padding: 4px 8px;
    color: {COLORS['text_secondary']};
    font-size: 16px;
}}
QPushButton#btn_icon:hover {{
    color: {COLORS['accent']};
}}

/* ─── Check Boxes ─────────────────────────────────────────────────────── */
QCheckBox {{
    color: {COLORS['text_secondary']};
    spacing: 8px;
    font-size: 13px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 2px solid {COLORS['border']};
    border-radius: 4px;
    background: {COLORS['bg_input']};
}}
QCheckBox::indicator:checked {{
    background: {COLORS['accent']};
    border-color: {COLORS['accent']};
    image: none;
}}
QCheckBox::indicator:hover {{
    border-color: {COLORS['accent']};
}}
QCheckBox:hover {{
    color: {COLORS['text_primary']};
}}

/* ─── Progress Bar ────────────────────────────────────────────────────── */
QProgressBar {{
    background-color: {COLORS['bg_input']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    height: 10px;
    text-align: center;
    font-size: 10px;
    color: transparent;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 {COLORS['accent']}, stop:1 {COLORS['accent2']});
    border-radius: 6px;
}}

/* ─── List / History Widget ───────────────────────────────────────────── */
QListWidget {{
    background-color: {COLORS['bg_card']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 4px;
    outline: none;
}}
QListWidget::item {{
    padding: 8px 12px;
    border-radius: 6px;
    color: {COLORS['text_secondary']};
    font-size: 12px;
}}
QListWidget::item:selected {{
    background-color: {COLORS['accent_dim']};
    color: {COLORS['text_primary']};
}}
QListWidget::item:hover {{
    background-color: {COLORS['bg_hover']};
    color: {COLORS['text_primary']};
}}

/* ─── Group Boxes ─────────────────────────────────────────────────────── */
QGroupBox {{
    border: 1.5px solid {COLORS['border']};
    border-radius: 10px;
    margin-top: 14px;
    padding: 12px 10px 8px 10px;
    font-size: 12px;
    color: {COLORS['text_secondary']};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 14px;
    top: -1px;
    padding: 0 6px;
    color: {COLORS['accent']};
    font-weight: 600;
    font-size: 11px;
    letter-spacing: 1px;
}}

/* ─── Tab Widget ──────────────────────────────────────────────────────── */
QTabWidget::pane {{
    border: 1.5px solid {COLORS['border']};
    border-radius: 0 10px 10px 10px;
    background: {COLORS['bg_card']};
}}
QTabBar::tab {{
    background: {COLORS['bg_dark']};
    color: {COLORS['text_secondary']};
    padding: 10px 22px;
    border: 1.5px solid {COLORS['border']};
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 2px;
    font-size: 13px;
    font-weight: 500;
}}
QTabBar::tab:selected {{
    background: {COLORS['bg_card']};
    color: {COLORS['accent']};
    border-color: {COLORS['accent']};
    font-weight: 700;
}}
QTabBar::tab:hover:!selected {{
    background: {COLORS['bg_elevated']};
    color: {COLORS['text_primary']};
}}

/* ─── Tool Tips ───────────────────────────────────────────────────────── */
QToolTip {{
    background-color: {COLORS['bg_elevated']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}}

/* ─── Message Box ─────────────────────────────────────────────────────── */
QMessageBox {{
    background-color: {COLORS['bg_card']};
}}
QMessageBox QLabel {{
    color: {COLORS['text_primary']};
    font-size: 13px;
}}

/* ─── Drop Zone ───────────────────────────────────────────────────────── */
QFrame#drop_zone {{
    background-color: {COLORS['bg_input']};
    border: 2px dashed {COLORS['border']};
    border-radius: 12px;
}}
QFrame#drop_zone:hover {{
    border-color: {COLORS['accent_dim']};
    background-color: {COLORS['bg_card']};
}}
"""

"""
views/styles.py
ONE place for colours, fonts and the Qt stylesheet (QSS), so every screen
looks consistent. Change a colour here and the whole app follows.
"""
import config

# Qt stylesheets need forward slashes, even on Windows
ARROW_ICON = (config.ASSETS_DIR / "icons" / "chevron-down.svg").as_posix()
ARROW_UP_ICON = (config.ASSETS_DIR / "icons" / "chevron-up.svg").as_posix()

COLORS = {
    "navy": "#1F2A44",          # sidebar / login brand panel
    "navy_hover": "#2B3A5C",
    "primary": "#2563EB",       # main buttons, active menu item, charts
    "primary_hover": "#1D4ED8",
    "background": "#F4F6FA",    # page background
    "surface": "#FFFFFF",       # cards, tables, inputs
    "border": "#E2E8F0",
    "text": "#1E293B",
    "text_muted": "#64748B",
    "sidebar_text": "#CBD5E1",
    "success": "#15803D",
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
    "warning": "#B45309",
    "grid": "#E5E7EB",
}

FONT_FAMILY = '"Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif'

APP_STYLESHEET = f"""
QWidget {{
    font-family: {FONT_FAMILY};
    font-size: 10pt;
    color: {COLORS['text']};
}}
QMainWindow, QWidget#ContentArea, QWidget#LoginFormPanel {{
    background: {COLORS['background']};
}}
QToolTip {{
    background: {COLORS['text']}; color: white; border: none; padding: 6px;
}}

/* ---------- Sidebar ---------- */
QFrame#Sidebar {{ background: {COLORS['navy']}; }}
QLabel#SidebarTitle {{ color: white; font-size: 17pt; font-weight: 700; }}
QLabel#SidebarSubtitle {{ color: #94A3B8; font-size: 8.5pt; }}
QLabel#SidebarUser {{ color: white; font-weight: 600; }}
QLabel#SidebarRole {{ color: #94A3B8; font-size: 8.5pt; }}
QPushButton#NavButton {{
    background: transparent; color: {COLORS['sidebar_text']};
    text-align: left; padding: 10px 16px; border: none; border-radius: 6px;
    font-size: 10.5pt; font-weight: 500;
}}
QPushButton#NavButton:hover {{ background: {COLORS['navy_hover']}; color: white; }}
QPushButton#NavButton:checked {{ background: {COLORS['primary']}; color: white; font-weight: 600; }}
QPushButton#LogoutButton {{
    background: transparent; color: #FCA5A5; border: 1px solid #7F1D1D;
    border-radius: 6px; padding: 8px; font-weight: 600;
}}
QPushButton#LogoutButton:hover {{ background: #7F1D1D; color: white; }}

/* ---------- Page headings ---------- */
QLabel#PageTitle {{ font-size: 18pt; font-weight: 700; }}
QLabel#PageSubtitle {{ color: {COLORS['text_muted']}; }}
QLabel#SectionTitle {{ font-size: 11pt; font-weight: 600; }}

/* ---------- Cards ---------- */
QFrame#Card {{
    background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 10px;
}}
QLabel#CardTitle {{ color: {COLORS['text_muted']}; font-size: 9pt; font-weight: 600; }}
QLabel#CardValue {{ font-size: 22pt; font-weight: 700; }}
QLabel#CardSubtitle {{ color: {COLORS['text_muted']}; font-size: 8.5pt; }}

/* ---------- Buttons ---------- */
QPushButton {{
    background: {COLORS['primary']}; color: white; border: none; border-radius: 6px;
    padding: 8px 16px; font-weight: 600;
}}
QPushButton:hover {{ background: {COLORS['primary_hover']}; }}
QPushButton:disabled {{ background: #94A3B8; color: #F1F5F9; }}
QPushButton[variant="secondary"] {{
    background: {COLORS['surface']}; color: {COLORS['text']}; border: 1px solid {COLORS['border']};
}}
QPushButton[variant="secondary"]:hover {{ background: #F1F5F9; }}
QPushButton[variant="danger"] {{ background: {COLORS['danger']}; }}
QPushButton[variant="danger"]:hover {{ background: {COLORS['danger_hover']}; }}
QPushButton[variant="link"] {{
    background: transparent; color: {COLORS['primary']}; padding: 2px 4px;
}}
QPushButton[variant="link"]:hover {{ text-decoration: underline; }}

/* ---------- Inputs ---------- */
QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox, QTextEdit, QPlainTextEdit {{
    background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 6px;
    padding: 6px 8px; min-height: 20px;
    selection-background-color: #BFDBFE; selection-color: {COLORS['text']};
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus,
QDoubleSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border: 1px solid {COLORS['primary']};
}}
QLineEdit:read-only {{ background: #F8FAFC; color: {COLORS['text_muted']}; }}
QComboBox::drop-down, QDateEdit::drop-down {{
    subcontrol-origin: padding; subcontrol-position: center right;
    width: 24px; border: none;
}}
QComboBox::down-arrow, QDateEdit::down-arrow {{
    image: url("{ARROW_ICON}"); width: 12px; height: 12px;
}}
QSpinBox::up-button, QDoubleSpinBox::up-button {{
    subcontrol-origin: border; subcontrol-position: top right; width: 22px; border: none;
}}
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-origin: border; subcontrol-position: bottom right; width: 22px; border: none;
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    image: url("{ARROW_UP_ICON}"); width: 10px; height: 10px;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    image: url("{ARROW_ICON}"); width: 10px; height: 10px;
}}
QLabel#FieldLabel {{ font-weight: 600; color: #334155; }}

/* ---------- Tables ---------- */
QTableWidget {{
    background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 8px;
    gridline-color: #EEF2F7; alternate-background-color: #F8FAFC;
    selection-background-color: #DBEAFE; selection-color: {COLORS['text']};
}}
QHeaderView::section {{
    background: #F1F5F9; color: #334155; padding: 8px; border: none;
    border-bottom: 1px solid {COLORS['border']}; font-weight: 600;
}}

/* ---------- Login ---------- */
QFrame#LoginBrand {{ background: {COLORS['navy']}; }}
QLabel#BrandTitle {{ color: white; font-size: 30pt; font-weight: 800; }}
QLabel#BrandSubtitle {{ color: #E2E8F0; font-size: 12pt; }}
QLabel#BrandNote {{ color: #94A3B8; font-size: 9pt; }}
QLabel#LoginTitle {{ font-size: 20pt; font-weight: 700; }}
QLabel#ErrorLabel {{ color: {COLORS['danger']}; font-weight: 600; }}
QLabel#StatusOk {{ color: {COLORS['success']}; font-size: 8.5pt; }}
QLabel#StatusBad {{ color: {COLORS['danger']}; font-size: 8.5pt; }}

QStatusBar {{ background: {COLORS['surface']}; color: {COLORS['text_muted']};
             border-top: 1px solid {COLORS['border']}; }}
"""

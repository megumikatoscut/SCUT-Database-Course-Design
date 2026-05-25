import os


LOGIN_WINDOW_SIZE = (1220, 780)

BRAND_COLORS = {
    "primary": "#9f1d22",
    "primary_dark": "#7a1016",
    "primary_soft": "#f8e7e7",
    "secondary": "#f4f6fb",
    "surface": "#ffffff",
    "surface_alt": "#fbfcff",
    "text": "#1f2937",
    "muted": "#7f8a9c",
    "line": "#e6eaf2",
    "success": "#1f8f63",
    "warning": "#c8821f",
    "danger": "#c94545",
    "info": "#2563eb",
}


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def asset_path(filename):
    return os.path.join(BASE_DIR, filename)


SCUT_QSS = """
QWidget {
    background-color: #f4f6fb;
    color: #1f2937;
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif;
    font-size: 16px;
}

QFrame#SurfaceCard {
    background: #ffffff;
    border: 1px solid #e6eaf2;
    border-radius: 24px;
}

QFrame#HeroCard {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 1,
        stop: 0 #7a1016,
        stop: 0.55 #9f1d22,
        stop: 1 #c73a3a
    );
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 28px;
}

QFrame#MetricCard {
    background: #ffffff;
    border: 1px solid #e6eaf2;
    border-radius: 22px;
}

QFrame#AccentStrip {
    background: #9f1d22;
    border: none;
    border-radius: 3px;
}

QLabel {
    background: transparent;
}

QLabel#HeroEyebrow {
    color: rgba(255, 255, 255, 0.82);
    font-size: 14px;
    font-weight: 600;
    letter-spacing: 1px;
}

QLabel#HeroTitle {
    color: #ffffff;
    font-size: 34px;
    font-weight: 700;
}

QLabel#HeroSubtitle {
    color: rgba(255, 255, 255, 0.88);
    font-size: 17px;
    line-height: 1.5;
}

QLabel#SectionTitle {
    color: #162033;
    font-size: 22px;
    font-weight: 700;
}

QLabel#SectionDesc {
    color: #7f8a9c;
    font-size: 15px;
}

QLabel#StatLabel {
    color: #7f8a9c;
    font-size: 14px;
    font-weight: 600;
}

QLabel#StatValue {
    color: #162033;
    font-size: 34px;
    font-weight: 700;
}

QLabel#StatHint {
    color: #7f8a9c;
    font-size: 14px;
}

QLabel#BadgeLabel {
    background: #f8e7e7;
    color: #9f1d22;
    border: 1px solid #eed1d1;
    border-radius: 13px;
    padding: 4px 10px;
    font-size: 14px;
    font-weight: 700;
}

QLabel#InfoBanner {
    border-radius: 16px;
    padding: 12px 16px;
    font-size: 15px;
    font-weight: 600;
}

QLabel#InfoBanner[tone="info"] {
    background: #edf4ff;
    color: #2458bf;
    border: 1px solid #d4e4ff;
}

QLabel#InfoBanner[tone="warning"] {
    background: #fff8e8;
    color: #a66316;
    border: 1px solid #fde6b3;
}

QLabel#InfoBanner[tone="success"] {
    background: #edf9f3;
    color: #1f8f63;
    border: 1px solid #cdebdc;
}

QPushButton {
    background: #9f1d22;
    color: #ffffff;
    border: none;
    border-radius: 14px;
    padding: 11px 18px;
    font-weight: 700;
}

QPushButton:hover {
    background: #b2272d;
}

QPushButton:pressed {
    background: #7a1016;
}

QPushButton:disabled {
    background: #d7dce5;
    color: #8a95a6;
}

QPushButton[variant="secondary"] {
    background: #eef2fb;
    color: #2458bf;
}

QPushButton[variant="secondary"]:hover {
    background: #dfe8fb;
}

QPushButton[variant="success"] {
    background: #1f8f63;
}

QPushButton[variant="success"]:hover {
    background: #29a977;
}

QPushButton[variant="warning"] {
    background: #c8821f;
}

QPushButton[variant="warning"]:hover {
    background: #dd9732;
}

QPushButton[variant="danger"] {
    background: #c94545;
}

QPushButton[variant="danger"]:hover {
    background: #dd5f5f;
}

QPushButton[variant="ghost"] {
    background: rgba(255, 255, 255, 0.16);
    color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.20);
}

QPushButton[variant="ghost"]:hover {
    background: rgba(255, 255, 255, 0.26);
}

QLineEdit, QComboBox, QSpinBox, QDateEdit, QTextEdit {
    background: #fbfcff;
    border: 1px solid #d7deea;
    border-radius: 14px;
    padding: 10px 14px;
    color: #162033;
    selection-background-color: #dbe7fb;
    selection-color: #162033;
}

QComboBox {
    padding-right: 34px;
    background: #fbfcff;
}

QLineEdit:focus, QSpinBox:focus, QDateEdit:focus, QTextEdit:focus {
    border: 1px solid #9f1d22;
    background: #ffffff;
}

QComboBox:focus {
    border: 1px solid #d7deea;
    background: #fbfcff;
}

QComboBox QLineEdit {
    background: #fbfcff;
    border: none;
    border-radius: 0;
    padding: 0;
    selection-background-color: #dbe7fb;
    selection-color: #162033;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    border: none;
    width: 26px;
    background: #9f1d22;
    border-left: 1px solid #8b1218;
    border-top-right-radius: 14px;
    border-bottom-right-radius: 14px;
    margin: 0;
    padding: 0;
}

QComboBox::down-arrow {
    image: none;
    width: 0;
    height: 0;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 7px solid #ffffff;
    margin-right: 7px;
}

QComboBox:on {
    background: #fbfcff;
    border: 1px solid #d7deea;
}

QComboBox::drop-down:hover {
    background: #b2272d;
}

QComboBox::drop-down:pressed {
    background: #7a1016;
}

QComboBox:on::down-arrow {
    border-top-color: #ffffff;
}

QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid #d7deea;
    selection-background-color: #f8e7e7;
    selection-color: #9f1d22;
}

QTabWidget::pane {
    border: none;
    background: transparent;
}

QTabBar::tab {
    background: transparent;
    color: #657085;
    min-width: 180px;
    padding: 16px 18px;
    margin: 6px 10px;
    border-radius: 18px;
    font-size: 16px;
    font-weight: 700;
    text-align: left;
}

QTabBar::tab:selected {
    background: #9f1d22;
    color: #ffffff;
}

QTabBar::tab:hover:!selected {
    background: #eef2fb;
    color: #162033;
}

QTableWidget {
    background: #ffffff;
    alternate-background-color: #fafbfe;
    border: 1px solid #e6eaf2;
    border-radius: 18px;
    gridline-color: #eef1f6;
    selection-background-color: #f9ebeb;
    selection-color: #9f1d22;
    padding: 4px;
}

QTableCornerButton::section {
    background: #f6f8fc;
    border: none;
}

QHeaderView::section {
    background: #f6f8fc;
    color: #667085;
    border: none;
    border-bottom: 1px solid #e6eaf2;
    padding: 12px 10px;
    font-weight: 700;
}

QCalendarWidget QWidget {
    alternate-background-color: #ffffff;
}

QCalendarWidget QToolButton {
    color: #162033;
    font-weight: 700;
    border-radius: 10px;
    padding: 6px 10px;
}

QCalendarWidget QMenu {
    background: #ffffff;
}

QCalendarWidget QSpinBox {
    min-width: 80px;
}

QCalendarWidget QAbstractItemView:enabled {
    color: #162033;
    selection-background-color: #9f1d22;
    selection-color: #ffffff;
}

QGroupBox {
    background: #ffffff;
    border: 1px solid #e6eaf2;
    border-radius: 20px;
    margin-top: 12px;
    padding-top: 16px;
    font-weight: 700;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 16px;
    padding: 0 6px;
    color: #162033;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 4px;
}

QScrollBar::handle:vertical {
    background: #cfd6e3;
    border-radius: 5px;
    min-height: 30px;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical,
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    border: none;
    background: none;
}
"""

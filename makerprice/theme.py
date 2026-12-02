from PySide6.QtWidgets import QLabel, QPushButton
from .i18n import tr

STYLE = '''
QWidget { color: #dfe8f4; font-family: "Segoe UI", "DejaVu Sans"; font-size: 13px; }
QMainWindow, QWidget#root { background: #10151e; }
QFrame#sidebar { background: #0c1119; border-right: 1px solid #253143; }
QFrame#card { background: #171f2b; border: 1px solid #293548; border-radius: 14px; }
QLabel { background: transparent; }
QLabel#muted { color: #99abc2; }
QLabel#title { font-size: 29px; font-weight: 700; }
QLabel#heading { font-size: 17px; font-weight: 600; }
QLabel#eyebrow { color: #54dfbd; font-size: 11px; font-weight: 700; }
QLabel#price { font-size: 35px; font-weight: 700; color: #71efcd; }
QLabel#error { color: #ffb6a9; background: #362329; padding: 12px; border-radius: 8px; }
QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox, QTextEdit {
 background: #101720; border: 1px solid #35445b; border-radius: 7px;
 padding: 8px; min-height: 20px; selection-background-color: #247b70;
}
QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus, QTextEdit:focus { border-color: #54dfbd; }
QComboBox QAbstractItemView { background: #202d3f; selection-background-color: #29485a; }
QPushButton { background: #233044; border: 1px solid #36465e; border-radius: 7px; padding: 10px 15px; font-weight: 600; }
QPushButton:hover { background: #2d4059; border-color: #708bab; }
QPushButton:disabled { color: #64758b; background: #1b2635; }
QPushButton#primary { background: #54dfbd; color: #09251f; border-color: #54dfbd; }
QPushButton#primary:hover { background: #88f3d5; }
QPushButton#nav { text-align: left; border: 0; background: transparent; padding: 13px 16px; color: #9fb0c6; }
QPushButton#nav:checked { background: #18352f; color: #79edcf; }
QPushButton#nav:hover { background: #1a2836; }
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: #10151e; }
QTableWidget { background: #141d29; alternate-background-color: #1b2737; gridline-color: #293548; border: 1px solid #293548; border-radius: 8px; }
QHeaderView::section { background: #223047; padding: 10px; border: none; font-weight: 600; }
QTableWidget::item { padding: 8px; }
QTableWidget::item:selected { background: #265a53; }
QStatusBar { background: #0c1119; color: #8ca0ba; }
QToolTip { color: #e3ecf7; background: #26384d; border: 1px solid #708bab; padding: 8px; }
QScrollBar:vertical { background: #141c27; width: 10px; }
QScrollBar::handle:vertical { background: #43566f; min-height: 25px; border-radius: 4px; }
'''


def label(text, kind=None, wrap=False):
    widget = QLabel(tr(text))
    if kind:
        widget.setObjectName(kind)
    widget.setWordWrap(wrap)
    return widget


def button(text, callback, primary=False):
    widget = QPushButton(tr(text))
    if primary:
        widget.setObjectName('primary')
    widget.clicked.connect(callback)
    return widget


DASH_STYLE = STYLE + '''
QWidget { font-size: 12px; }
QLabel#heading { font-size: 15px; }
QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox { padding: 3px 6px; min-height: 21px; }
QPushButton { padding: 6px 9px; }
QLabel#price { font-size: 32px; color: #ff89ba; }
QLabel#error { padding: 5px; }
QTextEdit { padding: 5px; }
QDialog { background: #10151e; }
'''



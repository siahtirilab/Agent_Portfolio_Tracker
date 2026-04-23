STYLESHEET = """
QWidget {
    background-color: #060b14;
    color: #f4f7fb;
    font-family: "IRANSansX", "Dana", "Vazirmatn", "Segoe UI", "Tahoma";
    font-size: 13px;
}
QLabel {
    background: transparent;
}
QPushButton {
    background-color: transparent;
}
QMainWindow {
    background:
        qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #183963, stop:0.24 #0d1524, stop:1 #050912);
}
QFrame#Shell {
    background: rgba(7, 10, 18, 0.94);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 18px;
}
QFrame#Sidebar {
    background:
        qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #090e17, stop:1 #171a21);
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}
QFrame#Topbar {
    background: rgba(7, 10, 18, 0.92);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
QFrame#Panel {
    background:
        qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 rgba(12, 15, 23, 0.96), stop:1 rgba(29, 32, 39, 0.94));
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 14px;
}
QFrame#MenuActive {
    background: #f6f8fb;
    border: 1px solid rgba(125, 226, 255, 0.75);
    border-radius: 18px;
}
QFrame#MenuIdle {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 18px;
}
QLabel#LogoText {
    color: #ffffff;
    font-size: 18px;
    font-weight: 900;
}
QLabel#TopTitle {
    color: #ffffff;
    font-size: 26px;
    font-weight: 900;
}
QLabel#SectionTitle {
    color: #ffffff;
    font-size: 14px;
    font-weight: 800;
    letter-spacing: 0.5px;
}
QLabel#TitleMuted {
    color: #99a3b4;
    font-size: 13px;
}
QLabel#ValueMain {
    color: #ffffff;
    font-size: 30px;
    font-weight: 900;
}
QLabel#ValueGreen {
    color: #22c55e;
    font-size: 15px;
    font-weight: 800;
}
QLabel#BodyText {
    color: #d8deea;
}
QLabel#BodyMuted {
    color: #8f98ac;
}
QLabel#MenuTextLight {
    color: #09101c;
    font-size: 13px;
    font-weight: 900;
}
QLabel#MenuText {
    color: #d2d7e2;
    font-size: 13px;
    font-weight: 700;
}
QLabel#PillGreen {
    background: rgba(34, 197, 94, 0.16);
    color: #4ade80;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 800;
}
QLabel#PillYellow {
    background: rgba(245, 158, 11, 0.16);
    color: #fbbf24;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 800;
}
QLabel#PillRed {
    background: rgba(248, 113, 113, 0.16);
    color: #fda4af;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 800;
}
QLineEdit, QDateEdit, QComboBox, QPlainTextEdit {
    background: rgba(13, 17, 26, 0.95);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #ffffff;
    border-radius: 2px;
    padding: 1px 1px;
    selection-background-color: #7de2ff;
}
QLineEdit:focus, QDateEdit:focus, QComboBox:focus, QPlainTextEdit:focus {
    border: 1px solid #9aeaff;
}
QLineEdit#MonthlyBalanceInput {
    padding: 14px 12px;
    font-size: 10px;
    font-weight: 800;
}
QPushButton#PrimaryButton {
    background: #f5f7fb;
    color: #0a1019;
    border: none;
    border-radius: 12px;
    padding: 11px 16px;
    font-weight: 900;
}
QPushButton#PrimaryButton:hover {
    background: #ffffff;
}
QPushButton#GhostButton {
    background: transparent;
    color: #e9eef8;
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 12px;
    padding: 11px 16px;
    font-weight: 800;
}
QPushButton#GhostButton:hover {
    background: rgba(255, 255, 255, 0.06);
}
QPushButton#ConfirmButton {
    background: #E87F24;
    color: #fff8f2;
    border: 1px solid #E87F24;
    border-radius: 12px;
    padding: 5px 10px;
    font-weight: 900;
}
QPushButton#ConfirmButton:hover {
    background: #f28f3d;
    border: 1px solid #f28f3d;
}
QPushButton#ConfirmButton:pressed {
    background: #cf6f1b;
    border: 1px solid #cf6f1b;
}
QPushButton#CircleButton {
    background: transparent;
    color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.34);
    border-radius: 26px;
    min-width: 52px;
    max-width: 52px;
    min-height: 52px;
    max-height: 52px;
    font-size: 18px;
}
QPushButton#RangeButton {
    background: transparent;
    color: #f3f6fb;
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 22px;
    min-width: 56px;
    min-height: 42px;
    font-size: 13px;
    font-weight: 900;
}
QPushButton#RangeButton:checked {
    background: #f7fbff;
    color: #09101c;
    border: 1px solid #9de8ff;
}
QTableWidget {
    background: transparent;
    alternate-background-color: rgba(255, 255, 255, 0.02);
    border: none;
    gridline-color: rgba(255, 255, 255, 0.08);
}
QHeaderView::section {
    background: rgba(255, 255, 255, 0.04);
    color: #9ca6b9;
    border: none;
    padding: 4px 4px;
    font-weight: 800;
}
QTableWidget::item {
    padding: 2px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
QFrame#TradeSelectButton {
    min-width: 34px;
    max-width: 34px;
    min-height: 15px;
    max-height: 15px;
    background: transparent;
    border: 1px solid rgba(255, 255, 255, 0.30);
    border-radius: 2px;
}
QFrame#TradeSelectButton:hover {
    background: rgba(232, 127, 36, 0.10);
    border: 1px solid rgba(232, 127, 36, 0.85);
}
QFrame#TradeSelectButton[selected="true"] {
    background: #E87F24;
    border: 1px solid #E87F24;
}
QFrame#TradeSelectButton[selected="true"]:hover {
    background: #E87F24;
    border: 1px solid #E87F24;
}
QProgressBar {
    background: rgba(255, 255, 255, 0.08);
    border: none;
    border-radius: 5px;
    max-height: 10px;
}
QProgressBar::chunk {
    background: #d9f6ff;
    border-radius: 5px;
}
"""

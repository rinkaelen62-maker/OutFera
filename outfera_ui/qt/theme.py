"""Qt theme implementation for the current OutFera component library."""

APP_STYLE = """
QMainWindow { background: #f5f5f7; }
QStatusBar { background: rgba(226, 234, 247, 145); }
QStatusBar { color: #6e6e73; }
QToolBar {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255, 255, 255, 142), stop:1 rgba(214, 227, 247, 112));
    border: none; border-bottom: 1px solid rgba(255, 255, 255, 135);
    padding: 6px 8px; spacing: 6px;
}
QToolBar QToolButton {
    border: none; border-radius: 6px; padding: 2px 10px;
    font-size: 20px; color: #1d1d1f; background: transparent;
}
QToolBar QToolButton:hover { background: rgba(255, 255, 255, 180); }
QToolBar QToolButton:pressed { background: rgba(205, 217, 236, 190); }
QToolButton::menu-indicator { image: none; }
QLabel#securityLabel { padding: 0 4px; font-size: 13px; color: #1d1d1f; }
QLineEdit#urlBar {
    background: rgba(205, 220, 241, 92); color: #1d1d1f;
    border: 1px solid rgba(255, 255, 255, 110);
    border-radius: 10px; padding: 6px 12px; font-size: 13px;
    selection-background-color: #007aff;
}
QLineEdit#urlBar:focus { background: rgba(255, 255, 255, 248); border: 1px solid #8eaff0; }
QLineEdit#urlBar[incognito="true"] { background: rgba(60, 64, 67, 235); color: #e8eaed; }
QLineEdit#urlBar[incognito="true"]:focus { background: #202124; border: 1px solid #8ab4f8; }
QTabWidget::pane { border: none; }
QTabBar {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(235, 241, 250, 235), stop:1 rgba(218, 228, 243, 220));
    border-bottom: 1px solid rgba(145, 163, 190, 110);
}
QTabBar::tab {
    background: transparent; color: #626a78; padding: 7px 16px 6px;
    min-width: 90px; max-width: 220px; border: none; border-bottom: 3px solid transparent;
    margin: 0;
}
QTabBar::tab:selected {
    background: rgba(255, 255, 255, 72);
    color: #1d1d1f;
    border-bottom: 3px solid #4d82dc;
}
QTabBar::tab:hover:!selected {
    background: rgba(255, 255, 255, 54);
    color: #30343b;
}
QMenu {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(216, 231, 252, 224), stop:0.5 rgba(183, 205, 237, 210),
        stop:1 rgba(153, 180, 218, 198));
    color: #111827;
    border: 1px solid rgba(239, 247, 255, 190);
    border-bottom-color: rgba(73, 99, 139, 125);
    border-radius: 12px;
    padding: 7px;
}
QMenu::item {
    background: transparent; color: #111827; padding: 8px 26px;
    border-radius: 7px; margin: 1px 2px;
}
QMenu::item:selected { background: rgba(87, 136, 209, 155); color: #101722; }
QMenu::separator {
    height: 1px; background: rgba(255, 255, 255, 155); margin: 6px 9px;
}
"""

SIDEBAR_STYLE = """
QWidget#settingsSidebar {
    background: #ffffff;
    color: #202124;
    border-left: 1px solid #dfe1e5;
}
QLabel { color: #202124; }
QLabel#settingsTitle { font-size: 19px; font-weight: 650; }
QLabel#sectionTitle {
    color: #30343b;
    font-size: 15px;
    font-weight: 650;
    padding-top: 7px;
}
QLabel#settingsHint { color: #666b73; font-size: 12px; }
QPushButton {
    background: #f2f3f5;
    color: #202124;
    border: 1px solid #d7d9de;
    border-radius: 6px;
    padding: 8px 10px;
    text-align: left;
}
QPushButton:hover { background: #e8eaed; }
QPushButton:disabled { color: #999da4; }
QLineEdit, QComboBox, QListWidget {
    background: #ffffff;
    color: #202124;
    border: 1px solid #d7d9de;
    border-radius: 5px;
    padding: 7px;
}
QComboBox { selection-background-color: #e8f0fe; selection-color: #202124; }
QComboBox::drop-down {
    background: #f2f3f5;
    border-left: 1px solid #d7d9de;
    border-top-right-radius: 5px;
    border-bottom-right-radius: 5px;
    width: 24px;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    color: #202124;
    selection-background-color: #e8f0fe;
    selection-color: #202124;
    border: 1px solid #d7d9de;
    outline: none;
}
QListWidget { padding: 3px; }
QListWidget::item { padding: 5px; }
QListWidget::item:selected { background: #e8f0fe; color: #202124; }
QScrollArea { border: none; background: transparent; }
QStackedWidget { border: none; background: #ffffff; }
"""

DIALOG_STYLE = """
QDialog#outferaDialog {
    background: transparent;
    border: none;
}
QFrame#dialogSurface {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(205, 224, 250, 132), stop:0.5 rgba(176, 202, 238, 112),
        stop:1 rgba(147, 177, 220, 96));
    color: #111827;
    border: 1px solid rgba(240, 247, 255, 165);
    border-bottom-color: rgba(73, 99, 139, 110);
    border-radius: 16px;
}
QLabel#dialogTitle { color: #101722; font-size: 16px; font-weight: 700; }
QLabel#dialogMessage { color: #172131; font-size: 14px; }
QPushButton {
    background: rgba(104, 132, 174, 48);
    color: #111827;
    border: 1px solid rgba(235, 244, 255, 120);
    border-radius: 7px;
    min-width: 82px;
    padding: 8px 14px;
}
QPushButton:hover { background: rgba(184, 209, 245, 130); }
QPushButton:default {
    background: rgba(108, 151, 216, 130);
    color: #101722;
    border-color: rgba(235, 244, 255, 170);
}
QPushButton:default:hover { background: rgba(124, 166, 229, 170); }
QPushButton#dialogClose {
    min-width: 32px;
    max-width: 32px;
    padding: 4px;
    border: none;
    background: transparent;
    color: #263348;
    font-size: 17px;
}
QPushButton#dialogClose:hover { background: rgba(184, 209, 245, 110); }
QFrame#dialogDivider {
    border: none;
    background: rgba(242, 248, 255, 110);
    max-height: 1px;
}
"""

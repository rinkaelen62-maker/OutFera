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

APP_STYLE_DARK = """
QMainWindow { background: #17191c; color: #e8eaed; }
QStatusBar { background: #202327; color: #bdc1c6; }
QToolBar {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #292d32, stop:1 #202327);
    border: none; border-bottom: 1px solid #3c4043;
    padding: 6px 8px; spacing: 6px;
}
QToolBar QToolButton {
    border: none; border-radius: 6px; padding: 2px 10px;
    font-size: 20px; color: #e8eaed; background: transparent;
}
QToolBar QToolButton:hover { background: #3c4043; }
QToolBar QToolButton:pressed { background: #4a5057; }
QToolButton::menu-indicator { image: none; }
QLabel#securityLabel { padding: 0 4px; font-size: 13px; color: #e8eaed; }
QLineEdit#urlBar {
    background: #30343a; color: #f1f3f4;
    border: 1px solid #4a5057;
    border-radius: 10px; padding: 6px 12px; font-size: 13px;
    selection-background-color: #8ab4f8;
}
QLineEdit#urlBar:focus { background: #25292e; border: 1px solid #8ab4f8; }
QLineEdit#urlBar[incognito="true"] { background: #111315; color: #f1f3f4; }
QLineEdit#urlBar[incognito="true"]:focus { background: #17191c; border: 1px solid #a8c7fa; }
QTabWidget::pane { border: none; }
QTabBar {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #292d32, stop:1 #202327);
    border-bottom: 1px solid #3c4043;
}
QTabBar::tab {
    background: transparent; color: #bdc1c6; padding: 7px 16px 6px;
    min-width: 90px; max-width: 220px; border: none; border-bottom: 3px solid transparent;
    margin: 0;
}
QTabBar::tab:selected {
    background: #343940; color: #f1f3f4; border-bottom: 3px solid #8ab4f8;
}
QTabBar::tab:hover:!selected { background: #30343a; color: #f1f3f4; }
QMenu {
    background: #292d32; color: #f1f3f4;
    border: 1px solid #4a5057; border-radius: 12px; padding: 7px;
}
QMenu::item { background: transparent; color: #f1f3f4; padding: 8px 26px; border-radius: 7px; margin: 1px 2px; }
QMenu::item:selected { background: #3e526d; color: #ffffff; }
QMenu::separator { height: 1px; background: #4a5057; margin: 6px 9px; }
"""

SIDEBAR_STYLE_DARK = """
QWidget#settingsSidebar { background: #202327; color: #e8eaed; border-left: 1px solid #3c4043; }
QLabel { color: #e8eaed; }
QLabel#settingsTitle { font-size: 19px; font-weight: 650; }
QLabel#sectionTitle { color: #f1f3f4; font-size: 15px; font-weight: 650; padding-top: 7px; }
QLabel#settingsHint { color: #bdc1c6; font-size: 12px; }
QPushButton {
    background: #30343a; color: #f1f3f4; border: 1px solid #4a5057;
    border-radius: 6px; padding: 8px 10px; text-align: left;
}
QPushButton:hover { background: #3c4043; }
QPushButton:disabled { color: #9aa0a6; }
QLineEdit, QComboBox, QListWidget {
    background: #17191c; color: #f1f3f4; border: 1px solid #4a5057;
    border-radius: 5px; padding: 7px;
}
QComboBox { selection-background-color: #3e526d; selection-color: #ffffff; }
QComboBox::drop-down { background: #30343a; border-left: 1px solid #4a5057; border-top-right-radius: 5px; border-bottom-right-radius: 5px; width: 24px; }
QComboBox QAbstractItemView { background: #202327; color: #f1f3f4; selection-background-color: #3e526d; selection-color: #ffffff; border: 1px solid #4a5057; outline: none; }
QListWidget { padding: 3px; }
QListWidget::item { padding: 5px; }
QListWidget::item:selected { background: #3e526d; color: #ffffff; }
QScrollArea { border: none; background: transparent; }
QStackedWidget { border: none; background: #202327; }
"""

DIALOG_STYLE_DARK = """
QDialog#outferaDialog { background: transparent; border: none; }
QFrame#dialogSurface {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(53, 59, 67, 248), stop:1 rgba(35, 39, 44, 248));
    color: #f1f3f4; border: 1px solid #5f6872; border-radius: 16px;
}
QLabel#dialogTitle { color: #ffffff; font-size: 16px; font-weight: 700; }
QLabel#dialogMessage { color: #e8eaed; font-size: 14px; }
QPushButton {
    background: #3c434b; color: #f1f3f4; border: 1px solid #68717b;
    border-radius: 7px; min-width: 82px; padding: 8px 14px;
}
QPushButton:hover { background: #4a535e; }
QPushButton:default { background: #38577d; color: #ffffff; border-color: #8ab4f8; }
QPushButton:default:hover { background: #456b98; }
QPushButton#dialogClose { min-width: 32px; max-width: 32px; padding: 4px; border: none; background: transparent; color: #e8eaed; font-size: 17px; }
QPushButton#dialogClose:hover { background: #3c434b; }
QFrame#dialogDivider { border: none; background: #4a5057; max-height: 1px; }
QComboBox { background: #292d32; color: #f1f3f4; border: 1px solid #5f6872; border-radius: 7px; padding: 7px; }
QComboBox QAbstractItemView { background: #292d32; color: #f1f3f4; selection-background-color: #3e526d; }
"""


def app_style(dark_mode=False):
    return APP_STYLE_DARK if dark_mode else APP_STYLE


def sidebar_style(dark_mode=False):
    return SIDEBAR_STYLE_DARK if dark_mode else SIDEBAR_STYLE


def dialog_style(dark_mode=False):
    return DIALOG_STYLE_DARK if dark_mode else DIALOG_STYLE

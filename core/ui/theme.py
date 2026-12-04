"""Application-wide blue themes and portable preference storage."""
import json
from pathlib import Path

PALETTES = {
    'dark': dict(bg='#222327', panel='#222327', text='#e6e7e9', muted='#b4b6bd', border='#34363b', accent='#a3c879', button='#292b30', canvas='#17181b', error='#f08b93', section='#292b30', accent_text='#17200f'),
    'light': dict(bg='#e9f1f8', panel='#ffffff', text='#172e45', muted='#405b73', border='#aabfce', accent='#075e9c', button='#edf4fa', canvas='#d8e5ef', error='#9d2525', section='#f3f8fc', accent_text='#ffffff'),
}


def load_theme(config_dir):
    try:
        name = json.loads((Path(config_dir) / 'ui.json').read_text(encoding='utf-8'))['theme']
        return name if name in PALETTES else 'dark'
    except (OSError, ValueError, KeyError, TypeError):
        return 'dark'


def save_theme(config_dir, name):
    path = Path(config_dir)
    path.mkdir(parents=True, exist_ok=True)
    (path / 'ui.json').write_text(json.dumps({'theme': name}), encoding='utf-8')


def stylesheet(name):
    p = PALETTES[name]
    return """
    QWidget {{ color: {text}; font-family: 'Segoe UI'; font-size: 10pt; }}
    QWidget#workspace {{ background: {bg}; }}
    QWidget#titleBar, QWidget#optionsBar, QWidget#statusBar, QWidget#inspectorHeader {{ background: {panel}; border-bottom: 1px solid {border}; }}
    QWidget#documentBar {{ background: {bg}; border-bottom: 1px solid {border}; }}
    QWidget#inspectorSection {{ border-bottom: 1px solid {border}; }}
    QFrame#chromeSeparator {{ background: {border}; }}
    QLabel#brandMark {{ background: {accent}; border-radius: 5px; }}
    QLabel#brandName, QLabel#documentName {{ font-weight: 600; }}
    QLabel#chromeMuted {{ color: {muted}; font-size: 9pt; }}
    QToolButton#chromeButton {{ background: transparent; border: 1px solid transparent; border-radius: 5px; padding: 0; }}
    QToolButton#chromeButton:hover {{ background: {button}; border-color: {border}; }}
    QToolButton#chromeButton:checked {{ background: {button}; border-color: {accent}; }}
    QToolButton#chromePrimary {{ background: {accent}; border: 0; border-radius: 5px; padding: 0; }}
    QToolButton#inspectorHeading {{ text-align: left; border: 0; background: transparent; font-weight: 600; padding: 3px 0; }}
    QLabel#inspectorMeta {{ color: {muted}; font-size: 9pt; }}
    QLabel#regionBadge {{ background: #61404a; color: #f1cbd0; border-radius: 4px; font-size: 8pt; font-weight: 600; }}
    QToolButton:focus {{ border: 1px solid {accent}; }}
    QSlider::groove:horizontal {{ height: 3px; background: {border}; }}
    QSlider::sub-page:horizontal {{ background: {accent}; }}
    QSlider::handle:horizontal {{ background: {accent}; width: 12px; margin: -5px 0; border-radius: 6px; }}
    QWidget#toolRail {{ background: {panel}; border-right: 1px solid {border}; }}
    QWidget#panel {{ background: {panel}; border-radius: 0px; }}
    QWidget#canvasArea {{ background: {canvas}; border-radius: 0px; }}
    QWidget#section {{ background: {section}; border-radius: 7px; }}
    QLabel {{ background: transparent; }}
    QLabel#muted, QLabel#overline {{ color: {muted}; }}
    QLabel#overline {{ font-size: 8pt; font-weight: 600; }}
    QLabel#heading {{ font-size: 12pt; font-weight: 700; }}
    QLabel#sectionTitle {{ font-size: 10pt; font-weight: 700; }}
    QLabel#emptyTitle {{ font-size: 18pt; font-weight: 700; }}
    QPushButton, QComboBox, QSpinBox {{ background: {button}; border: 1px solid {border}; border-radius: 5px; padding: 7px 10px; }}
    QListWidget {{ background: transparent; border: 1px solid {border}; border-radius: 5px; padding: 4px; }}
    QPushButton:hover, QComboBox:hover {{ border-color: {accent}; }}
    QPushButton:focus, QComboBox:focus, QSpinBox:focus, QListWidget:focus {{ border: 2px solid {accent}; }}
    QPushButton:disabled {{ color: {muted}; background: {panel}; }}
    QPushButton#primary {{ background: {accent}; color: {accent_text}; border-color: {accent}; font-weight: 700; }}
    QPushButton#iconButton {{ padding: 3px; min-width: 24px; max-width: 24px; min-height: 24px; background: transparent; border: 1px solid transparent; font-size: 12pt; }}
    QPushButton#iconButton:hover {{ background: {button}; border-color: {border}; }}
    QToolButton#toolButton {{ min-width: 36px; min-height: 36px; border: 1px solid transparent; border-radius: 4px; background: transparent; }}
    QToolButton#toolButton:hover {{ background: {button}; border-color: {border}; }}
    QToolButton#toolButton:checked {{ background: {button}; border-color: {accent}; }}
    QToolButton#toolButton:focus {{ border: 2px solid {accent}; }}
    QGraphicsView {{ background: {canvas}; border: 0; }}
    QSplitter::handle {{ background: {border}; width: 4px; }}
    QListWidget::item {{ padding: 8px; border-radius: 4px; }}
    QListWidget::item:selected {{ background: {accent}; color: {accent_text}; }}
    QListWidget#layerList {{ border: 0; padding: 0; }}
    QListWidget#layerList::item {{ background: {button}; border: 1px solid transparent; border-radius: 5px; padding: 0; }}
    QListWidget#layerList::item:selected {{ background: {button}; border: 1px solid {accent}; color: {text}; }}
    QListWidget#pageList {{ border: 0; padding: 0; }}
    QListWidget#pageList::item {{ background: {button}; border: 1px solid transparent; padding: 6px; }}
    QListWidget#pageList::item:selected {{ background: {button}; border-color: {accent}; color: {text}; }}
    QPushButton#layerVisibility {{ background: transparent; border: 0; padding: 3px; min-width: 22px; max-width: 22px; }}
    QScrollArea {{ border: 0; background: transparent; }}
    QScrollBar:vertical {{ background: {panel}; width: 10px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: {border}; border-radius: 4px; min-height: 28px; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
    """.format(**p)

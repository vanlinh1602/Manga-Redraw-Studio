"""Application-wide blue themes and portable preference storage."""
import json
from pathlib import Path

PALETTES = {
    'dark': dict(bg='#101a28', panel='#182638', text='#edf5ff', muted='#b4c6da', border='#40536a', accent='#66b6ff', button='#263c55', canvas='#0c1521', error='#ff9c9c'),
    'light': dict(bg='#edf4fb', panel='#ffffff', text='#172e45', muted='#405b73', border='#a6bacb', accent='#075ca8', button='#dcebf7', canvas='#d3e0eb', error='#9d2525'),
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
    QWidget {{ background: {bg}; color: {text}; font-family: 'Segoe UI'; font-size: 10pt; }}
    QWidget#panel {{ background: {panel}; }}
    QLabel#muted {{ color: {muted}; }}
    QLabel#heading {{ font-size: 12pt; font-weight: 600; }}
    QPushButton, QComboBox, QSpinBox, QListWidget {{ background: {button}; border: 1px solid {border}; border-radius: 4px; padding: 6px; }}
    QPushButton:hover, QComboBox:hover {{ border-color: {accent}; }}
    QPushButton:focus, QComboBox:focus, QSpinBox:focus, QListWidget:focus {{ border: 2px solid {accent}; }}
    QPushButton:disabled {{ color: {muted}; background: {panel}; }}
    QPushButton#primary {{ background: {accent}; color: {canvas}; font-weight: 600; }}
    QGraphicsView {{ background: {canvas}; border: 0; }}
    QSplitter::handle {{ background: {border}; width: 4px; }}
    QListWidget::item:selected {{ background: {accent}; color: {canvas}; }}
    """.format(**p)

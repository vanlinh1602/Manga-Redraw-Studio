"""Lucide 0.468.0 icons rendered locally; see resources/lucide/LICENSE."""
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

_ROOT = Path(__file__).parent / 'resources' / 'lucide'
_NAMES = {
    'logo': 'panels-top-left', 'settings': 'settings', 'folder': 'folder-open',
    'save': 'save', 'undo': 'undo-2', 'redo': 'redo-2', 'detect': 'scan-text',
    'spark': 'wand-sparkles', 'queue': 'list-checks', 'export': 'download',
    'pointer': 'mouse-pointer-2', 'rect': 'square-dashed', 'lasso': 'lasso',
    'brush': 'paintbrush', 'eraser': 'eraser', 'hand': 'hand', 'zoom': 'zoom-in',
    'eye': 'eye', 'compare': 'columns-2', 'pages': 'panel-left', 'panel': 'panel-right',
    'maximize': 'maximize', 'image': 'image', 'raw': 'image', 'minus': 'minus',
    'plus': 'plus', 'fit': 'maximize-2', 'trash': 'trash-2', 'check': 'check',
    'lock': 'lock-keyhole', 'cpu': 'cpu', 'eye-off': 'eye-off',
    'up': 'arrow-up', 'down': 'arrow-down', 'x': 'x',
}


def icon(name, color='#e6e7e9'):
    """Render a named SVG at high resolution for Qt's icon scaling."""
    stroke = QColor(color)
    if not stroke.isValid():
        raise ValueError('Invalid icon color')
    svg = (_ROOT / (_NAMES[name] + '.svg')).read_text(encoding='utf-8')
    svg = svg.replace('currentColor', stroke.name())
    renderer = QSvgRenderer(QByteArray(svg.encode('utf-8')))
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, 48, 48))
    painter.end()
    return QIcon(pixmap)

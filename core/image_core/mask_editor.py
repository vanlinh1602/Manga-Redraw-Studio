"""Binary mask editing at original pixel resolution."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

class MaskEditor:
    def __init__(self, width, height):
        if width <= 0 or height <= 0: raise ValueError('Invalid dimensions')
        self._image = Image.new('L', (width, height))
        self._undo = []
        self._redo = []

    @property
    def mask(self):
        return np.array(self._image)

    def _begin(self):
        self._undo.append(self._image.copy())
        self._redo.clear()

    def stroke(self, points, size=1, erase=False):
        if not points or not isinstance(size, int) or size < 1: raise ValueError('Invalid stroke')
        points = [(int(x), int(y)) for x,y in points]
        self._begin()
        draw = ImageDraw.Draw(self._image)
        fill = 0 if erase else 255
        if len(points) > 1:
            draw.line(points, fill=fill, width=size, joint='curve')
        radius = (size - 1) / 2
        for x,y in points:
            if size == 1:
                draw.point((x,y), fill=fill)
            else:
                draw.ellipse((round(x-radius), round(y-radius), round(x+radius), round(y+radius)), fill=fill)

    def rectangle(self, start, end, erase=False):
        x0,x1 = sorted((int(start[0]),int(end[0])))
        y0,y1 = sorted((int(start[1]),int(end[1])))
        if x0 == x1 or y0 == y1: return
        self._begin()
        ImageDraw.Draw(self._image).rectangle((x0,y0,x1-1,y1-1), fill=0 if erase else 255)

    def polygon(self, points, erase=False):
        if len(points) < 3: raise ValueError('Polygon needs three points')
        self._begin()
        ImageDraw.Draw(self._image).polygon([(int(x),int(y)) for x,y in points], fill=0 if erase else 255)

    def grow(self, radius):
        if not isinstance(radius, int) or radius < 1: raise ValueError('Invalid grow radius')
        self._begin()
        self._image = self._image.filter(ImageFilter.MaxFilter(radius * 2 + 1))

    def undo(self):
        if self._undo:
            self._redo.append(self._image.copy())
            self._image = self._undo.pop()
            return True
        return False

    def redo(self):
        if self._redo:
            self._undo.append(self._image.copy())
            self._image = self._redo.pop()
            return True
        return False

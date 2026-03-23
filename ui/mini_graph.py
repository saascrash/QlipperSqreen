"""Line chart — Windows Mobile style."""

from PIL import ImageDraw, Image
from ui.widget import Widget
from ui import theme
from ui.draw_helpers import draw_sunken


class MiniGraph(Widget):
    def __init__(self, x, y, w, h, y_min=0.0, y_max=300.0):
        super().__init__(x, y, w, h)
        self.y_min = y_min
        self.y_max = y_max
        self.series = {}

    def add_series(self, name, data, color):
        self.series[name] = (data, color)

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        # Sunken white area
        draw_sunken(draw, self.x, self.y, self.w, self.h,
                     fill=(255, 255, 255, 255))

        if self.y_max <= self.y_min:
            return

        # Grid lines (light gray)
        f = theme.font(theme.FONT_MICRO)
        grid_color = (220, 220, 216, 255)
        y_range = self.y_max - self.y_min
        step = 50.0
        val = step
        while val < self.y_max:
            py = self.y + self.h - int((val - self.y_min) / y_range * self.h)
            if self.y + 2 < py < self.y + self.h - 2:
                draw.line([(self.x + 1, py), (self.x + self.w - 2, py)],
                          fill=grid_color, width=1)
                draw.text((self.x + 3, py - 8), f"{int(val)}",
                          fill=theme.TEXT_DIM, font=f)
            val += step

        # Data series (2px width)
        for name, (data, color) in self.series.items():
            if len(data) < 2:
                continue
            points = []
            n = len(data)
            for i, val in enumerate(data):
                px = self.x + 1 + int(i * (self.w - 3) / max(n - 1, 1))
                py = self.y + self.h - 1 - int((val - self.y_min) / y_range * (self.h - 2))
                py = max(self.y + 1, min(self.y + self.h - 2, py))
                points.append((px, py))
            if len(points) > 1:
                draw.line(points, fill=color, width=2)

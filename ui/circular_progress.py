"""Circular progress indicator — Windows Mobile style."""

import math
from PIL import ImageDraw, Image
from ui.widget import Widget
from ui import theme


class CircularProgress(Widget):
    def __init__(self, x, y, w, h, progress=0.0):
        super().__init__(x, y, w, h)
        self.progress = progress
        self.ring_width = 6
        self.fg_color = theme.PROGRESS_FG
        self.bg_color = theme.BG_DIM
        self.text = ""

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        cx = self.x + self.w // 2
        cy = self.y + self.h // 2
        radius = min(self.w, self.h) // 2 - 2

        draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                     fill=self.bg_color, outline=theme.EDGE_DARK)

        p = max(0.0, min(1.0, self.progress))
        if p > 0.001:
            start = -90
            end = start + int(360 * p)
            draw.pieslice([cx - radius, cy - radius, cx + radius, cy + radius],
                          start, end, fill=self.fg_color)

        inner_r = radius - self.ring_width
        if inner_r > 0:
            draw.ellipse([cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r],
                         fill=theme.BG)

        pct_text = f"{int(p * 100)}%"
        f = theme.font(theme.FONT_LG, bold=True)
        tw, th = theme.textsize_cached(draw, pct_text, theme.FONT_LG, True)
        draw.text((cx - tw // 2, cy - th // 2 - 2), pct_text,
                  fill=theme.TEXT, font=f)

        if self.text:
            f2 = theme.font(theme.FONT_XS)
            tw2, _ = theme.textsize_cached(draw, self.text, theme.FONT_XS)
            draw.text((cx - tw2 // 2, cy + th // 2 + 1), self.text,
                      fill=theme.TEXT_DIM, font=f2)

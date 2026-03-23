"""Horizontal slider widget — Windows Mobile style."""

from PIL import ImageDraw, Image
from ui.widget import Widget
from ui import theme
from ui.draw_helpers import draw_sunken


class Slider(Widget):
    def __init__(self, x, y, w, h, value=0.0, min_val=0.0, max_val=1.0,
                 label="", format_str="{:.0f}", suffix="%",
                 on_change=None, font_size=None):
        super().__init__(x, y, w, h)
        self.value = value
        self.min_val = min_val
        self.max_val = max_val
        self.label = label
        self.format_str = format_str
        self.suffix = suffix
        self.on_change_cb = on_change
        self.font_size = font_size or theme.FONT_SM
        self._label_w = 0
        self._value_w = 50
        self._track_h = 8
        self._knob_r = 7

    def _track_rect(self):
        lw = self._label_w
        vw = self._value_w
        tx = self.x + lw + 4
        tw = self.w - lw - vw - 8
        ty = self.y + self.h // 2 - self._track_h // 2
        return tx, ty, tw

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        f = theme.font(self.font_size)

        # Label
        if self.label:
            lw, lh = theme.textsize_cached(draw, self.label, self.font_size)
            self._label_w = lw
            draw.text((self.x, self.y + (self.h - lh) // 2), self.label,
                      fill=theme.TEXT, font=f)

        # Track (sunken)
        tx, ty, tw = self._track_rect()
        draw_sunken(draw, tx, ty, tw, self._track_h)

        # Fill (blue)
        ratio = 0.0
        if self.max_val > self.min_val:
            ratio = (self.value - self.min_val) / (self.max_val - self.min_val)
        ratio = max(0.0, min(1.0, ratio))
        fill_w = int((tw - 2) * ratio)
        if fill_w > 1:
            draw.rectangle([tx + 1, ty + 1, tx + fill_w, ty + self._track_h - 2],
                            fill=theme.PROGRESS_FG)

        # Knob (raised 3D rectangle)
        kx = tx + fill_w
        ky = self.y + self.h // 2
        kr = self._knob_r
        draw.rectangle([kx - kr, ky - kr, kx + kr, ky + kr], fill=theme.BUTTON)
        draw.line([(kx - kr, ky - kr), (kx + kr - 1, ky - kr)], fill=theme.EDGE_LIGHT)
        draw.line([(kx - kr, ky - kr), (kx - kr, ky + kr - 1)], fill=theme.EDGE_LIGHT)
        draw.line([(kx + kr, ky - kr), (kx + kr, ky + kr)], fill=theme.EDGE_DARK)
        draw.line([(kx - kr, ky + kr), (kx + kr, ky + kr)], fill=theme.EDGE_DARK)

        # Value text
        val_text = self.format_str.format(self.value) + self.suffix
        vw, vh = theme.textsize_cached(draw, val_text, self.font_size)
        draw.text((self.x + self.w - vw, self.y + (self.h - vh) // 2),
                  val_text, fill=theme.TEXT_VALUE, font=f)

    def set_from_x(self, screen_x):
        tx, ty, tw = self._track_rect()
        if tw <= 0:
            return
        ratio = (screen_x - tx) / tw
        ratio = max(0.0, min(1.0, ratio))
        self.value = self.min_val + ratio * (self.max_val - self.min_val)
        if self.on_change_cb:
            self.on_change_cb(self.value)

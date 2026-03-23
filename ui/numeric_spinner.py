"""Numeric spinner: [-] value [+] — Windows Mobile style."""

from PIL import ImageDraw, Image
from ui.widget import Widget
from ui import theme
from ui.draw_helpers import draw_sunken


class NumericSpinner(Widget):
    def __init__(self, x, y, w, h, value=0.0, min_val=0.0, max_val=100.0,
                 step=1.0, format_str="{:.0f}", suffix="", label="",
                 on_change=None, font_size=None):
        super().__init__(x, y, w, h)
        self.value = value
        self.min_val = min_val
        self.max_val = max_val
        self.step = step
        self.format_str = format_str
        self.suffix = suffix
        self.label = label
        self.on_change_cb = on_change
        self.font_size = font_size or theme.FONT_MD
        self._btn_w = 32

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        f = theme.font(self.font_size)
        fb = theme.font(self.font_size, bold=True)

        label_w = 0
        if self.label:
            lw, _ = theme.textsize_cached(draw, self.label, self.font_size)
            draw.text((self.x, self.y + (self.h - 14) // 2), self.label,
                      fill=theme.TEXT, font=f)
            label_w = lw + 6

        text_color = theme.TEXT if self.enabled else theme.TEXT_DISABLED

        # [-] button (raised 3D)
        bx = self.x + label_w
        draw.rectangle([bx, self.y, bx + self._btn_w - 1, self.y + self.h - 1],
                        fill=theme.BUTTON)
        if self.enabled:
            draw.line([(bx, self.y), (bx + self._btn_w - 2, self.y)], fill=theme.EDGE_LIGHT)
            draw.line([(bx, self.y), (bx, self.y + self.h - 2)], fill=theme.EDGE_LIGHT)
            draw.line([(bx + self._btn_w - 1, self.y), (bx + self._btn_w - 1, self.y + self.h - 1)], fill=theme.EDGE_DARK)
            draw.line([(bx, self.y + self.h - 1), (bx + self._btn_w - 1, self.y + self.h - 1)], fill=theme.EDGE_DARK)
        tw, th = theme.textsize_cached(draw, "-", self.font_size, True)
        draw.text((bx + (self._btn_w - tw) // 2, self.y + (self.h - th) // 2),
                  "-", fill=text_color, font=fb)

        # [+] button
        bx2 = self.x + self.w - self._btn_w
        draw.rectangle([bx2, self.y, bx2 + self._btn_w - 1, self.y + self.h - 1],
                        fill=theme.BUTTON)
        if self.enabled:
            draw.line([(bx2, self.y), (bx2 + self._btn_w - 2, self.y)], fill=theme.EDGE_LIGHT)
            draw.line([(bx2, self.y), (bx2, self.y + self.h - 2)], fill=theme.EDGE_LIGHT)
            draw.line([(bx2 + self._btn_w - 1, self.y), (bx2 + self._btn_w - 1, self.y + self.h - 1)], fill=theme.EDGE_DARK)
            draw.line([(bx2, self.y + self.h - 1), (bx2 + self._btn_w - 1, self.y + self.h - 1)], fill=theme.EDGE_DARK)
        tw, th = theme.textsize_cached(draw, "+", self.font_size, True)
        draw.text((bx2 + (self._btn_w - tw) // 2, self.y + (self.h - th) // 2),
                  "+", fill=text_color, font=fb)

        # Value (sunken center)
        val_x = bx + self._btn_w + 2
        val_w = bx2 - val_x - 2
        draw_sunken(draw, val_x, self.y, val_w, self.h)

        val_text = self.format_str.format(self.value) + self.suffix
        vw, vh = theme.textsize_cached(draw, val_text, self.font_size, True)
        draw.text((val_x + (val_w - vw) // 2, self.y + (self.h - vh) // 2),
                  val_text, fill=theme.TEXT_VALUE, font=fb)

    def hit_test(self, tx, ty):
        return (self.visible and self.enabled and
                self.x <= tx < self.x + self.w and
                self.y <= ty < self.y + self.h)

    def on_tap_at(self, tx):
        label_w = 0
        if self.label:
            label_w = 80
        bx_minus = self.x + label_w
        bx_plus = self.x + self.w - self._btn_w

        if tx < bx_minus + self._btn_w:
            self.value = max(self.min_val, self.value - self.step)
        elif tx >= bx_plus:
            self.value = min(self.max_val, self.value + self.step)
        else:
            return

        if self.on_change_cb:
            self.on_change_cb(self.value)

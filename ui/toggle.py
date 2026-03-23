"""On/Off toggle switch — Windows Mobile style."""

from PIL import ImageDraw, Image
from ui.widget import Widget
from ui import theme


class Toggle(Widget):
    def __init__(self, x, y, w, h, state=False, label="", on_change=None):
        super().__init__(x, y, w, h)
        self.state = state
        self.label = label
        self.on_change_cb = on_change

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        f = theme.font(theme.FONT_SM)

        label_w = 0
        if self.label:
            lw, lh = theme.textsize_cached(draw, self.label, theme.FONT_SM)
            label_w = lw + 6
            draw.text((self.x, self.y + (self.h - lh) // 2), self.label,
                      fill=theme.TEXT, font=f)

        tw = 48
        th = self.h - 4
        tx = self.x + label_w
        ty = self.y + 2

        if self.state:
            track_color = theme.PROGRESS_FG
            text = "ON"
            text_color = (255, 255, 255, 255)
            knob_x = tx + tw - th - 1
        else:
            track_color = theme.BUTTON
            text = "OFF"
            text_color = theme.TEXT_DIM
            knob_x = tx + 1

        # Track with bevel
        draw.rectangle([tx, ty, tx + tw - 1, ty + th - 1], fill=track_color)
        draw.line([(tx, ty), (tx + tw - 2, ty)], fill=theme.EDGE_DARK)
        draw.line([(tx, ty), (tx, ty + th - 2)], fill=theme.EDGE_DARK)
        draw.line([(tx + tw - 1, ty), (tx + tw - 1, ty + th - 1)], fill=theme.EDGE_LIGHT)
        draw.line([(tx, ty + th - 1), (tx + tw - 1, ty + th - 1)], fill=theme.EDGE_LIGHT)

        # Knob (raised)
        draw.rectangle([knob_x, ty + 1, knob_x + th - 2, ty + th - 2], fill=theme.BUTTON)
        draw.line([(knob_x, ty + 1), (knob_x + th - 3, ty + 1)], fill=theme.EDGE_LIGHT)
        draw.line([(knob_x, ty + 1), (knob_x, ty + th - 3)], fill=theme.EDGE_LIGHT)
        draw.line([(knob_x + th - 2, ty + 1), (knob_x + th - 2, ty + th - 2)], fill=theme.EDGE_DARK)
        draw.line([(knob_x, ty + th - 2), (knob_x + th - 2, ty + th - 2)], fill=theme.EDGE_DARK)

        tw2, th2 = theme.textsize_cached(draw, text, theme.FONT_SM)
        if self.state:
            text_x = tx + 4
        else:
            text_x = tx + th + 2
        draw.text((text_x, ty + (th - th2) // 2), text, fill=text_color, font=f)

    def on_tap(self):
        if self.enabled:
            self.state = not self.state
            if self.on_change_cb:
                self.on_change_cb(self.state)

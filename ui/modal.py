"""Modal overlay — Windows Mobile dialog style."""

from PIL import ImageDraw, Image
from ui import theme
from ui.button import Button
from ui.draw_helpers import draw_title_bar

_overlay_cache = None


def _get_overlay():
    global _overlay_cache
    if _overlay_cache is None:
        _overlay_cache = Image.new("RGBA", (theme.SCREEN_W, theme.SCREEN_H), (0, 0, 0, 120))
    return _overlay_cache


class Modal:
    def __init__(self, app, title="", message="", buttons=None, modal_type="confirm"):
        self.app = app
        self.title = title
        self.message = message
        self.modal_type = modal_type
        self._buttons = []

        self.dialog_w = 300
        self.dialog_h = 150
        self.dialog_x = (theme.SCREEN_W - self.dialog_w) // 2
        self.dialog_y = (theme.SCREEN_H - self.dialog_h) // 2

        if buttons:
            n = len(buttons)
            btn_w = (self.dialog_w - 20 - (n - 1) * 8) // n
            btn_y = self.dialog_y + self.dialog_h - 40
            for i, (label, callback) in enumerate(buttons):
                bx = self.dialog_x + 10 + i * (btn_w + 8)
                btn = Button(bx, btn_y, btn_w, 30, label,
                             font_size=theme.FONT_SM)
                btn.on_tap_cb = callback
                self._buttons.append(btn)

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        image.paste(Image.alpha_composite(image, _get_overlay()), (0, 0))
        draw = ImageDraw.Draw(image)

        dx, dy = self.dialog_x, self.dialog_y
        dw, dh = self.dialog_w, self.dialog_h

        # Dialog background with 3D border
        draw.rectangle([dx, dy, dx + dw - 1, dy + dh - 1], fill=theme.BG)
        draw.line([(dx, dy), (dx + dw - 2, dy)], fill=theme.EDGE_LIGHT)
        draw.line([(dx, dy), (dx, dy + dh - 2)], fill=theme.EDGE_LIGHT)
        draw.line([(dx + dw - 1, dy), (dx + dw - 1, dy + dh - 1)], fill=theme.EDGE_DARK)
        draw.line([(dx, dy + dh - 1), (dx + dw - 1, dy + dh - 1)], fill=theme.EDGE_DARK)

        # Title bar (blue gradient)
        draw_title_bar(draw, dx + 2, dy + 2, dw - 4, 18)
        f = theme.font(theme.FONT_SM, bold=True)
        draw.text((dx + 6, dy + 4), self.title, fill=(255, 255, 255, 255), font=f)

        # Message
        f = theme.font(theme.FONT_SM)
        words = self.message.split()
        lines = []
        line = ""
        for word in words:
            test = line + " " + word if line else word
            bb2 = f.getbbox(test)
            tw2 = bb2[2] - bb2[0]
            if tw2 > dw - 20:
                if line:
                    lines.append(line)
                line = word
            else:
                line = test
        if line:
            lines.append(line)

        msg_y = dy + 26
        for ln in lines[:4]:
            draw.text((dx + 10, msg_y), ln, fill=theme.TEXT, font=f)
            msg_y += 16

        for btn in self._buttons:
            btn.draw(draw, image)

    def handle_touch(self, event_type, x, y):
        if event_type == "up":
            for btn in self._buttons:
                if btn.hit_test(x, y):
                    btn.on_tap()
                    return True
        return True

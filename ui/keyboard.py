"""On-screen keyboards."""

from PIL import ImageDraw, Image
from ui import theme
from ui.button import Button
from ui.draw_helpers import draw_card, draw_sunken


class NumericKeyboard:
    """Numeric keypad modal for entering numbers."""

    KEYS = [
        ["1", "2", "3"],
        ["4", "5", "6"],
        ["7", "8", "9"],
        [".", "0", "<"],
    ]

    def __init__(self, app, title="Enter Value", value="", on_submit=None, on_cancel=None):
        self.app = app
        self.title = title
        self.value = value
        self.on_submit = on_submit
        self.on_cancel = on_cancel
        self._buttons = []
        self._build()

    def _build(self):
        self.w = 260
        self.h = 240
        self.x = (theme.SCREEN_W - self.w) // 2
        self.y = (theme.SCREEN_H - self.h) // 2

        self._buttons = []
        key_w, key_h = 72, 38
        gap = 4
        start_y = self.y + 60

        for row_i, row in enumerate(self.KEYS):
            for col_i, key in enumerate(row):
                bx = self.x + 10 + col_i * (key_w + gap)
                by = start_y + row_i * (key_h + gap)
                label = key if key != "<" else "DEL"
                btn = Button(bx, by, key_w, key_h, label, font_size=theme.FONT_LG)
                btn._key = key
                btn.on_tap_cb = lambda k=key: self._on_key(k)
                self._buttons.append(btn)

        btn_y = start_y + 4 * (key_h + gap) + 4
        cancel_btn = Button(self.x + 10, btn_y, 115, 32, "Cancel",
                            color=theme.DANGER, font_size=theme.FONT_MD)
        cancel_btn.on_tap_cb = self._cancel
        self._buttons.append(cancel_btn)

        ok_btn = Button(self.x + 135, btn_y, 115, 32, "OK",
                        color=theme.ACCENT, font_size=theme.FONT_MD)
        ok_btn.on_tap_cb = self._submit
        self._buttons.append(ok_btn)

    def _on_key(self, key):
        if key == "<":
            self.value = self.value[:-1]
        elif key == "." and "." in self.value:
            pass
        else:
            self.value += key

    def _submit(self):
        if self.on_submit:
            try:
                val = float(self.value) if self.value else 0.0
                self.on_submit(val)
            except ValueError:
                pass
        self.app.pop_modal()

    def _cancel(self):
        if self.on_cancel:
            self.on_cancel()
        self.app.pop_modal()

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        overlay = Image.new("RGBA", (theme.SCREEN_W, theme.SCREEN_H), (0, 0, 0, 150))
        image.paste(Image.alpha_composite(image.convert("RGBA"), overlay), (0, 0))
        draw = ImageDraw.Draw(image)

        draw_card(draw, self.x, self.y, self.w, self.h, fill=theme.PANEL_LIGHT)

        f = theme.font(theme.FONT_MD, bold=True)
        draw.text((self.x + 10, self.y + 6), self.title, fill=theme.ACCENT, font=f)

        fy = self.y + 28
        draw_sunken(draw, self.x + 10, fy, self.w - 20, 26)
        fb = theme.font(theme.FONT_LG, bold=True)
        draw.text((self.x + 14, fy + 3), self.value + "_", fill=theme.TEXT_VALUE, font=fb)

        for btn in self._buttons:
            btn.draw(draw, image)

    def handle_touch(self, event_type, x, y):
        if event_type == "up":
            for btn in self._buttons:
                if btn.hit_test(x, y):
                    btn.on_tap()
                    return True
        return True


class FullKeyboard:
    """Full keyboard with QWERTY, digits row, and symbol toggle for G-code entry."""

    ALPHA_ROWS = [
        list("1234567890"),
        list("QWERTYUIOP"),
        list("ASDFGHJKL"),
        list("ZXCVBNM"),
    ]

    SYM_ROWS = [
        list("1234567890"),
        list("!@#$%^&*()"),
        list("-_=+[]{}\\"),
        list(".,;:'\"/<>"),
    ]

    def __init__(self, app, title="Input", value="", on_submit=None, on_cancel=None):
        self.app = app
        self.title = title
        self.value = value
        self.on_submit = on_submit
        self.on_cancel = on_cancel
        self.sym_mode = False
        self._buttons = []
        self._build()

    def _build(self):
        self._buttons = []
        rows = self.SYM_ROWS if self.sym_mode else self.ALPHA_ROWS
        key_w = 42
        key_h = 30
        gap = 2
        num_rows = len(rows) + 1  # +1 for bottom row (space/send/cancel)
        total_kb_h = num_rows * (key_h + gap)
        start_y = theme.SCREEN_H - total_kb_h - 4

        self.input_y = start_y - 28

        for row_i, row in enumerate(rows):
            row_w = len(row) * (key_w + gap)
            start_x = (theme.SCREEN_W - row_w) // 2
            for col_i, key in enumerate(row):
                bx = start_x + col_i * (key_w + gap)
                by = start_y + row_i * (key_h + gap)
                btn = Button(bx, by, key_w, key_h, key, font_size=theme.FONT_SM)
                btn._key = key
                btn.on_tap_cb = lambda k=key: self._on_key(k)
                self._buttons.append(btn)

        # Bottom row: SYM | SPACE | DEL | SEND | X
        bot_y = start_y + len(rows) * (key_h + gap)
        bw = theme.SCREEN_W

        # SYM toggle
        sym_label = "ABC" if self.sym_mode else "SYM"
        sym_btn = Button(4, bot_y, 50, key_h, sym_label, font_size=theme.FONT_SM)
        sym_btn.on_tap_cb = self._toggle_sym
        self._buttons.append(sym_btn)

        # SPACE
        space_btn = Button(58, bot_y, 180, key_h, "SPACE", font_size=theme.FONT_SM)
        space_btn._key = " "
        space_btn.on_tap_cb = lambda: self._on_key(" ")
        self._buttons.append(space_btn)

        # DEL
        del_btn = Button(242, bot_y, 50, key_h, "DEL", font_size=theme.FONT_SM)
        del_btn.on_tap_cb = lambda: self._on_key("DEL")
        self._buttons.append(del_btn)

        # SEND
        send_btn = Button(296, bot_y, 100, key_h, "SEND",
                          color=theme.ACCENT, font_size=theme.FONT_SM)
        send_btn.on_tap_cb = self._submit
        self._buttons.append(send_btn)

        # Cancel
        cancel_btn = Button(400, bot_y, 76, key_h, "CANCEL",
                            color=theme.DANGER, font_size=theme.FONT_SM)
        cancel_btn.on_tap_cb = self._cancel
        self._buttons.append(cancel_btn)

    def _toggle_sym(self):
        self.sym_mode = not self.sym_mode
        self._build()

    def _on_key(self, key):
        if key == "DEL":
            self.value = self.value[:-1]
        else:
            self.value += key

    def _submit(self):
        if self.on_submit and self.value.strip():
            self.on_submit(self.value.strip())
        self.app.pop_modal()

    def _cancel(self):
        if self.on_cancel:
            self.on_cancel()
        self.app.pop_modal()

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        # Dim overlay on upper part
        if self.input_y > 0:
            overlay = Image.new("RGBA", (theme.SCREEN_W, self.input_y), (0, 0, 0, 120))
            image.paste(Image.alpha_composite(
                image.crop((0, 0, theme.SCREEN_W, self.input_y)).convert("RGBA"),
                overlay), (0, 0))
            draw = ImageDraw.Draw(image)

        # Keyboard background
        draw.rectangle([0, self.input_y, theme.SCREEN_W - 1, theme.SCREEN_H - 1],
                        fill=theme.PANEL)

        # Input field
        draw_sunken(draw, 4, self.input_y + 2, theme.SCREEN_W - 8, 22)
        f = theme.font(theme.FONT_SM)
        display = self.value[-50:] + "_"
        draw.text((8, self.input_y + 5), display, fill=theme.TEXT_VALUE, font=f)

        # Keys
        for btn in self._buttons:
            btn.draw(draw, image)

    def handle_touch(self, event_type, x, y):
        if event_type == "up":
            for btn in self._buttons:
                if btn.hit_test(x, y):
                    btn.on_tap()
                    return True
        return True

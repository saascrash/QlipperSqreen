import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui.numeric_spinner import NumericSpinner
from ui import theme
from ui.draw_helpers import draw_card, draw_rule

SHAPER_TYPES = ["mzv", "ei", "2hump_ei", "3hump_ei"]


class InputShaperScreen(Screen):
    title = "Input Shaper"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 6

        # X shaper
        self.x_title = Label(cx + 8, y, 100, 20, "X Axis:",
                             font_size=theme.FONT_SM, bold=True, color=theme.AMBER)
        y += 22
        self.freq_x_spinner = NumericSpinner(cx + 8, y, cw - 16, 28, value=0,
                                              min_val=0, max_val=200,
                                              step=0.2, format_str="{:.1f}", suffix=" Hz",
                                              label="Freq:", on_change=self._set_freq_x)
        y += 32
        self.type_x_buttons = []
        btn_w = (cw - 16 - 12) // 4
        for i, st in enumerate(SHAPER_TYPES):
            btn = Button(cx + 8 + i * (btn_w + 4), y, btn_w, 24, st,
                         font_size=theme.FONT_SM)
            btn.on_tap_cb = lambda t=st: self._set_type_x(t)
            self.type_x_buttons.append(btn)

        y += 34
        # Y shaper
        self.y_title = Label(cx + 8, y, 100, 20, "Y Axis:",
                             font_size=theme.FONT_SM, bold=True, color=theme.AMBER)
        y += 22
        self.freq_y_spinner = NumericSpinner(cx + 8, y, cw - 16, 28, value=0,
                                              min_val=0, max_val=200,
                                              step=0.2, format_str="{:.1f}", suffix=" Hz",
                                              label="Freq:", on_change=self._set_freq_y)
        y += 32
        self.type_y_buttons = []
        for i, st in enumerate(SHAPER_TYPES):
            btn = Button(cx + 8 + i * (btn_w + 4), y, btn_w, 24, st,
                         font_size=theme.FONT_SM)
            btn.on_tap_cb = lambda t=st: self._set_type_y(t)
            self.type_y_buttons.append(btn)

        self.widgets = [
            self.x_title, self.freq_x_spinner, *self.type_x_buttons,
            self.y_title, self.freq_y_spinner, *self.type_y_buttons,
        ]

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        base_y = theme.CONTENT_Y
        draw_card(draw, cx + 2, base_y + 2, cw - 4, 86, border=True)
        draw_rule(draw, cx + 2, base_y + 91, cw - 4)
        draw_card(draw, cx + 2, base_y + 94, cw - 4, 86, border=True)

        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _set_freq_x(self, val):
        asyncio.ensure_future(self.app.moonraker.set_input_shaper(freq_x=val))

    def _set_freq_y(self, val):
        asyncio.ensure_future(self.app.moonraker.set_input_shaper(freq_y=val))

    def _set_type_x(self, t):
        asyncio.ensure_future(self.app.moonraker.set_input_shaper(type_x=t))

    def _set_type_y(self, t):
        asyncio.ensure_future(self.app.moonraker.set_input_shaper(type_y=t))

    def update(self, state):
        self.freq_x_spinner.value = state.shaper_freq_x or 0
        self.freq_y_spinner.value = state.shaper_freq_y or 0
        for btn in self.type_x_buttons:
            btn.color = theme.AMBER if btn.label == state.shaper_type_x else theme.BUTTON
        for btn in self.type_y_buttons:
            btn.color = theme.AMBER if btn.label == state.shaper_type_y else theme.BUTTON

    def handle_touch(self, event_type, x, y):
        if event_type == "up":
            for w in self.widgets:
                if isinstance(w, NumericSpinner) and w.hit_test(x, y):
                    w.on_tap_at(x)
                    return True
            for w in self.widgets:
                if isinstance(w, Button) and w.hit_test(x, y):
                    w.on_tap()
                    return True
        return False

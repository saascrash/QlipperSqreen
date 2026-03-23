import asyncio
from ui.screen import Screen
from ui.numeric_spinner import NumericSpinner
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


class RetractionScreen(Screen):
    title = "Retraction"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 8

        self.length_spinner = NumericSpinner(cx + 8, y, cw - 16, 30, value=0.8,
                                              min_val=0, max_val=10, step=0.1,
                                              format_str="{:.1f}", suffix=" mm",
                                              label="Length:",
                                              on_change=self._on_length)
        y += 38
        self.speed_spinner = NumericSpinner(cx + 8, y, cw - 16, 30, value=30,
                                            min_val=1, max_val=200, step=5,
                                            format_str="{:.0f}", suffix=" mm/s",
                                            label="Speed:",
                                            on_change=self._on_speed)
        y += 38
        self.extra_spinner = NumericSpinner(cx + 8, y, cw - 16, 30, value=0,
                                            min_val=-2, max_val=2, step=0.05,
                                            format_str="{:.2f}", suffix=" mm",
                                            label="Extra:",
                                            on_change=self._on_extra)
        y += 38
        self.unretract_speed_spinner = NumericSpinner(cx + 8, y, cw - 16, 30, value=30,
                                                       min_val=1, max_val=200, step=5,
                                                       format_str="{:.0f}", suffix=" mm/s",
                                                       label="Unret Spd:",
                                                       on_change=self._on_unretract_speed)

        self.widgets = [
            self.length_spinner, self.speed_spinner,
            self.extra_spinner, self.unretract_speed_spinner,
        ]

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        base_y = theme.CONTENT_Y
        for i in range(4):
            ry = base_y + 4 + i * 40
            draw_card(draw, cx + 2, ry, cw - 4, 36, border=True)
            if i < 3:
                draw_rule(draw, cx + 6, ry + 38, cw - 12)

        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _on_length(self, val):
        asyncio.ensure_future(self.app.moonraker.set_retraction(length=val))

    def _on_speed(self, val):
        asyncio.ensure_future(self.app.moonraker.set_retraction(speed=val))

    def _on_extra(self, val):
        asyncio.ensure_future(self.app.moonraker.set_retraction(unretract_extra=val))

    def _on_unretract_speed(self, val):
        asyncio.ensure_future(self.app.moonraker.set_retraction(unretract_speed=val))

    def update(self, state):
        self.length_spinner.value = state.retract_length
        self.speed_spinner.value = state.retract_speed
        self.extra_spinner.value = state.unretract_extra
        self.unretract_speed_spinner.value = state.unretract_speed

    def handle_touch(self, event_type, x, y):
        if event_type == "up":
            for w in self.widgets:
                if isinstance(w, NumericSpinner) and w.hit_test(x, y):
                    w.on_tap_at(x)
                    return True
        return False

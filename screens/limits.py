import asyncio
from ui.screen import Screen
from ui.numeric_spinner import NumericSpinner
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


class LimitsScreen(Screen):
    title = "Limits"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 8

        self.vel_spinner = NumericSpinner(cx + 8, y, cw - 16, 30, value=300,
                                          min_val=10, max_val=1000, step=50,
                                          format_str="{:.0f}", suffix=" mm/s",
                                          label="Velocity:",
                                          on_change=self._on_vel)
        y += 38
        self.accel_spinner = NumericSpinner(cx + 8, y, cw - 16, 30, value=3000,
                                            min_val=100, max_val=50000, step=500,
                                            format_str="{:.0f}", suffix=" mm/s2",
                                            label="Accel:",
                                            on_change=self._on_accel)
        y += 38
        self.scv_spinner = NumericSpinner(cx + 8, y, cw - 16, 30, value=5.0,
                                          min_val=0.1, max_val=20.0, step=0.5,
                                          format_str="{:.1f}", suffix=" mm/s",
                                          label="SCV:",
                                          on_change=self._on_scv)

        self.widgets = [self.vel_spinner, self.accel_spinner, self.scv_spinner]

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        base_y = theme.CONTENT_Y
        draw_card(draw, cx + 2, base_y + 4, cw - 4, 36, border=True)
        draw_rule(draw, cx + 6, base_y + 42, cw - 12)
        draw_card(draw, cx + 2, base_y + 44, cw - 4, 36, border=True)
        draw_rule(draw, cx + 6, base_y + 82, cw - 12)
        draw_card(draw, cx + 2, base_y + 84, cw - 4, 36, border=True)

        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _on_vel(self, val):
        asyncio.ensure_future(self.app.moonraker.set_velocity_limit(velocity=val))

    def _on_accel(self, val):
        asyncio.ensure_future(self.app.moonraker.set_velocity_limit(accel=val))

    def _on_scv(self, val):
        asyncio.ensure_future(self.app.moonraker.set_velocity_limit(square_corner_velocity=val))

    def update(self, state):
        self.vel_spinner.value = state.max_velocity or 300
        self.accel_spinner.value = state.max_accel or 3000
        self.scv_spinner.value = state.square_corner_velocity or 5.0

    def handle_touch(self, event_type, x, y):
        if event_type == "up":
            for w in self.widgets:
                if isinstance(w, NumericSpinner) and w.hit_test(x, y):
                    w.on_tap_at(x)
                    return True
        return False

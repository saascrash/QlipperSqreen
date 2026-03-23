import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui.slider import Slider
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


class FineTuneScreen(Screen):
    title = "Fine Tune"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 2
        row_h = 30
        gap = 3
        btn_w = 48
        val_w = 72

        # Z Offset row
        self.z_label = Label(cx + 8, y, 66, row_h, "Z Offset:",
                             font_size=theme.FONT_SM)
        self.z_val = Label(cx + 76, y, val_w, row_h, "+0.000",
                           font_size=theme.FONT_MD, bold=True, align="center")
        offsets = [(-0.05, "-0.05"), (-0.01, "-0.01"), (0.01, "+0.01"), (0.05, "+0.05")]
        self.z_buttons = []
        for i, (delta, label) in enumerate(offsets):
            bx = cx + 156 + i * (btn_w + gap)
            btn = Button(bx, y + 1, btn_w, row_h - 2, label, font_size=theme.FONT_SM)
            btn.on_tap_cb = lambda d=delta: self._adjust_z(d)
            self.z_buttons.append(btn)

        y += row_h + gap
        # Speed row
        self.speed_label = Label(cx + 8, y, 66, row_h, "Speed:",
                                 font_size=theme.FONT_SM)
        self.speed_val = Label(cx + 76, y, val_w, row_h, "100%",
                               font_size=theme.FONT_MD, bold=True, align="center")
        speed_deltas = [(-10, "-10"), (-5, "-5"), (5, "+5"), (10, "+10")]
        self.speed_buttons = []
        for i, (delta, label) in enumerate(speed_deltas):
            bx = cx + 156 + i * (btn_w + gap)
            btn = Button(bx, y + 1, btn_w, row_h - 2, label, font_size=theme.FONT_SM)
            btn.on_tap_cb = lambda d=delta: self._adjust_speed(d)
            self.speed_buttons.append(btn)

        y += row_h + gap
        # Flow row
        self.flow_label = Label(cx + 8, y, 66, row_h, "Flow:",
                                font_size=theme.FONT_SM)
        self.flow_val = Label(cx + 76, y, val_w, row_h, "100%",
                              font_size=theme.FONT_MD, bold=True, align="center")
        flow_deltas = [(-5, "-5"), (-1, "-1"), (1, "+1"), (5, "+5")]
        self.flow_buttons = []
        for i, (delta, label) in enumerate(flow_deltas):
            bx = cx + 156 + i * (btn_w + gap)
            btn = Button(bx, y + 1, btn_w, row_h - 2, label, font_size=theme.FONT_SM)
            btn.on_tap_cb = lambda d=delta: self._adjust_flow(d)
            self.flow_buttons.append(btn)

        y += row_h + gap
        # Fan slider
        self.fan_slider = Slider(cx + 4, y, cw - 8, 26, value=0, min_val=0, max_val=100,
                                 label="Fan:", format_str="{:.0f}", suffix="%",
                                 on_change=self._set_fan)

        y += 30 + gap
        # PA row
        self.pa_label = Label(cx + 8, y, 66, row_h, "PA:",
                              font_size=theme.FONT_SM)
        self.pa_val = Label(cx + 76, y, val_w, row_h, "0.000",
                            font_size=theme.FONT_MD, bold=True, align="center")
        pa_deltas = [(-0.005, "-.005"), (-0.001, "-.001"), (0.001, "+.001"), (0.005, "+.005")]
        self.pa_buttons = []
        for i, (delta, label) in enumerate(pa_deltas):
            bx = cx + 156 + i * (btn_w + gap)
            btn = Button(bx, y + 1, btn_w, row_h - 2, label, font_size=9)
            btn.on_tap_cb = lambda d=delta: self._adjust_pa(d)
            self.pa_buttons.append(btn)

        y += row_h + gap
        # Pause/Resume/Cancel
        bw = (cw - 24) // 3
        self.pause_btn = Button(cx + 4, y, bw, 26, "PAUSE",
                                color=theme.WARNING, font_size=theme.FONT_SM)
        self.pause_btn.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.pause_print())
        self.resume_btn = Button(cx + 4 + bw + 8, y, bw, 26, "RESUME",
                                 color=theme.SUCCESS, font_size=theme.FONT_SM)
        self.resume_btn.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.resume_print())
        self.cancel_btn = Button(cx + 4 + (bw + 8) * 2, y, bw, 26, "CANCEL",
                                 color=theme.DANGER, font_size=theme.FONT_SM)
        self.cancel_btn.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.cancel_print())

        self.widgets = [
            self.z_label, self.z_val, *self.z_buttons,
            self.speed_label, self.speed_val, *self.speed_buttons,
            self.flow_label, self.flow_val, *self.flow_buttons,
            self.fan_slider,
            self.pa_label, self.pa_val, *self.pa_buttons,
            self.pause_btn, self.resume_btn, self.cancel_btn,
        ]

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y
        row_h = 30
        gap = 3

        # Card panels for the 3 adjustment rows
        draw_card(draw, cx, y, cw, row_h * 3 + gap * 2 + 4, fill=theme.PANEL)
        # Rules between rows
        draw_rule(draw, cx + 4, y + row_h + gap + 1, cw - 8)
        draw_rule(draw, cx + 4, y + (row_h + gap) * 2 + 1, cw - 8)

        # Fan slider area
        fan_y = y + row_h * 3 + gap * 3 + 4
        draw_card(draw, cx, fan_y - 2, cw, 30, fill=theme.PANEL)

        # PA row card
        pa_y = fan_y + 32
        draw_card(draw, cx, pa_y - 2, cw, row_h + 4, fill=theme.PANEL)

        # Draw widgets on top
        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _adjust_z(self, delta):
        asyncio.ensure_future(self.app.moonraker.set_z_offset(delta))

    def _adjust_speed(self, delta):
        new = max(10, min(300, int(self.app.state.speed_factor * 100 + delta)))
        asyncio.ensure_future(self.app.moonraker.send_gcode(f"M220 S{new}"))

    def _adjust_flow(self, delta):
        new = max(50, min(200, int(self.app.state.extrude_factor * 100 + delta)))
        asyncio.ensure_future(self.app.moonraker.send_gcode(f"M221 S{new}"))

    def _set_fan(self, value):
        asyncio.ensure_future(self.app.moonraker.set_fan_speed(value))

    def _adjust_pa(self, delta):
        new = max(0.0, self.app.state.pressure_advance + delta)
        asyncio.ensure_future(self.app.moonraker.set_pressure_advance(new))

    def update(self, state):
        self.z_val.text = f"{state.z_offset:+.3f}"
        self.speed_val.text = f"{(state.speed_factor or 1) * 100:.0f}%"
        self.flow_val.text = f"{(state.extrude_factor or 1) * 100:.0f}%"
        self.fan_slider.value = max(0, min(100, (state.fan_speed or 0) * 100))
        self.pa_val.text = f"{state.pressure_advance:.3f}"

    def handle_touch(self, event_type, x, y):
        # Slider needs special handling
        if event_type == "up" and self.fan_slider.hit_test(x, y):
            self.fan_slider.set_from_x(x)
            return True
        return super().handle_touch(event_type, x, y)

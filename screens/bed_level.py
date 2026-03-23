import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


class BedLevelScreen(Screen):
    title = "Bed Level"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 4

        self.status_label = Label(cx + 4, y, cw - 8, 18,
                                  "Tap Calibrate to measure screw adjustments",
                                  font_size=theme.FONT_SM, color=theme.TEXT_DIM,
                                  align="center")

        # Corner labels (positioned to represent bed corners)
        pad_x = 26
        mid_x = cx + cw // 2
        top_y = y + 28
        bot_y = y + 120

        self.fl_label = Label(cx + pad_x, top_y, 160, 30, "FL: --",
                              font_size=theme.FONT_MD, bold=True)
        self.fr_label = Label(mid_x + 20, top_y, 160, 30, "FR: --",
                              font_size=theme.FONT_MD, bold=True, align="right")
        self.rl_label = Label(cx + pad_x, bot_y, 160, 30, "RL: --",
                              font_size=theme.FONT_MD, bold=True)
        self.rr_label = Label(mid_x + 20, bot_y, 160, 30, "RR: --",
                              font_size=theme.FONT_MD, bold=True, align="right")

        self.ref_label = Label(mid_x - 60, (top_y + bot_y) // 2, 120, 24,
                               "Reference", font_size=theme.FONT_SM,
                               color=theme.ACCENT, align="center")

        # Calibrate button
        self.cal_btn = Button(mid_x - 80, bot_y + 38, 160, 30,
                              "Calibrate Screws", color=theme.ACCENT,
                              font_size=theme.FONT_MD)
        self.cal_btn.on_tap_cb = lambda: self._calibrate()

        self.widgets = [
            self.status_label,
            self.fl_label, self.fr_label, self.rl_label, self.rr_label,
            self.ref_label, self.cal_btn,
        ]

        self._results = {}

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 4
        mid_x = cx + cw // 2
        top_y = y + 28
        bot_y = y + 120

        # Card panel representing the bed
        bed_x = cx + 16
        bed_y = y + 22
        bed_w = cw - 32
        bed_h = bot_y - y - 22 + 36
        draw_card(draw, bed_x, bed_y, bed_w, bed_h, fill=theme.PANEL)

        # Faint cross lines between corners
        cross_color = theme.SEPARATOR
        center_y = (top_y + bot_y + 15) // 2
        # Horizontal cross line
        draw.line([(bed_x + 10, center_y), (bed_x + bed_w - 10, center_y)],
                  fill=cross_color, width=1)
        # Vertical cross line
        draw.line([(mid_x, bed_y + 10), (mid_x, bed_y + bed_h - 10)],
                  fill=cross_color, width=1)

        # Draw widgets on top
        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _calibrate(self):
        self.status_label.text = "Calibrating..."
        self._results = {}

        # Listen for gcode responses containing screw results
        def on_response(line):
            line = str(line)
            if ":" in line and ("CW" in line or "CCW" in line):
                parts = line.split(":")
                if len(parts) >= 2:
                    name = parts[0].strip()
                    adj = parts[1].strip()
                    self._results[name.lower()] = adj
                    self._update_labels()

        self.app.moonraker._gcode_response_cb = on_response
        asyncio.ensure_future(self.app.moonraker.send_gcode("SCREWS_TILT_CALCULATE"))

    def _update_labels(self):
        for key, label in [
            ("front left", self.fl_label),
            ("front right", self.fr_label),
            ("rear left", self.rl_label),
            ("rear right", self.rr_label),
        ]:
            for rkey, rval in self._results.items():
                if key in rkey.lower():
                    label.text = f"{key[:2].upper()}: {rval}"
                    break
        self.status_label.text = "Adjust screws as indicated"

    def update(self, state):
        pass

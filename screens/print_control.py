import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui.progress_bar import ProgressBar
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


def _fmt_time(seconds):
    if seconds <= 0:
        return "--:--:--"
    h = int(seconds) // 3600
    m = (int(seconds) % 3600) // 60
    s = int(seconds) % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


class PrintControlScreen(Screen):
    title = "Print"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 4

        self.filename = Label(cx + 8, y + 2, cw - 16, 16, "No file",
                              font_size=theme.FONT_SM, color=theme.TEXT_DIM)
        y += 22
        self.progress = ProgressBar(cx + 8, y, cw - 16, 20)
        y += 26
        self.elapsed = Label(cx + 8, y, cw - 16, 16, "Elapsed: --:--:--",
                             font_size=theme.FONT_SM)
        y += 26

        # Control buttons
        bw = (cw - 32) // 3
        bh = 36
        self.pause_btn = Button(cx + 4, y, bw, bh, "PAUSE",
                                color=theme.WARNING, font_size=theme.FONT_MD)
        self.pause_btn.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.pause_print())
        self.resume_btn = Button(cx + 4 + bw + 8, y, bw, bh, "RESUME",
                                 color=theme.SUCCESS, font_size=theme.FONT_MD)
        self.resume_btn.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.resume_print())
        self.cancel_btn = Button(cx + 4 + (bw + 8) * 2, y, bw, bh, "CANCEL",
                                 color=theme.DANGER, font_size=theme.FONT_MD)
        self.cancel_btn.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.cancel_print())

        y += bh + 10
        # Speed/Flow controls
        half = (cw - 16) // 2
        self.speed_label = Label(cx + 4, y, 100, 24, "Speed: 100%",
                                 font_size=theme.FONT_SM)
        self.speed_down = Button(cx + 108, y, 36, 24, "-", font_size=theme.FONT_MD)
        self.speed_down.on_tap_cb = lambda: self._adjust_speed(-5)
        self.speed_up = Button(cx + 148, y, 36, 24, "+", font_size=theme.FONT_MD)
        self.speed_up.on_tap_cb = lambda: self._adjust_speed(5)

        self.flow_label = Label(cx + half + 8, y, 100, 24, "Flow: 100%",
                                font_size=theme.FONT_SM)
        self.flow_down = Button(cx + half + 112, y, 36, 24, "-", font_size=theme.FONT_MD)
        self.flow_down.on_tap_cb = lambda: self._adjust_flow(-5)
        self.flow_up = Button(cx + half + 152, y, 36, 24, "+", font_size=theme.FONT_MD)
        self.flow_up.on_tap_cb = lambda: self._adjust_flow(5)

        self.widgets = [
            self.filename, self.progress, self.elapsed,
            self.pause_btn, self.resume_btn, self.cancel_btn,
            self.speed_label, self.speed_down, self.speed_up,
            self.flow_label, self.flow_down, self.flow_up,
        ]

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y
        # File info + progress card
        draw_card(draw, cx, y, cw, 70, fill=theme.PANEL)
        # Rule
        draw_rule(draw, cx, y + 73, cw)
        # Control buttons card
        draw_card(draw, cx, y + 76, cw, 80, fill=theme.PANEL)

        # Draw widgets on top
        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _adjust_speed(self, delta):
        new_speed = max(10, min(300, int(self.app.state.speed_factor * 100 + delta)))
        asyncio.ensure_future(self.app.moonraker.send_gcode(f"M220 S{new_speed}"))

    def _adjust_flow(self, delta):
        new_flow = max(50, min(200, int(self.app.state.extrude_factor * 100 + delta)))
        asyncio.ensure_future(self.app.moonraker.send_gcode(f"M221 S{new_flow}"))

    def update(self, state):
        self.filename.text = state.filename or "No file"
        self.progress.progress = state.progress
        self.elapsed.text = f"Elapsed: {_fmt_time(state.print_duration)}"
        self.speed_label.text = f"Speed: {(state.speed_factor or 1) * 100:.0f}%"
        self.flow_label.text = f"Flow: {(state.extrude_factor or 1) * 100:.0f}%"

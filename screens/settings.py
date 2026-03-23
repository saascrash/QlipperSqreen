from ui.screen import Screen
from ui.label import Label
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


class SettingsScreen(Screen):
    title = "Settings"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 8

        self.moonraker_label = Label(cx + 8, y, cw - 16, 18, "", font_size=theme.FONT_SM)
        y += 22
        self.mode_label = Label(cx + 8, y, cw - 16, 18, "", font_size=theme.FONT_SM)
        y += 22
        self.fps_label = Label(cx + 8, y, cw - 16, 18, "", font_size=theme.FONT_SM)
        y += 22
        self.display_label = Label(cx + 8, y, cw - 16, 18, "", font_size=theme.FONT_SM)
        y += 22
        self.touch_label = Label(cx + 8, y, cw - 16, 18, "", font_size=theme.FONT_SM)
        y += 32

        self.version_label = Label(cx + 8, y, cw - 16, 18, "QlipperSqreen v1.0",
                                   font_size=theme.FONT_MD, bold=True, color=theme.AMBER)
        y += 22
        self.about_label = Label(cx + 8, y, cw - 16, 16,
                                 "Framebuffer dashboard for Qidi Q2",
                                 font_size=theme.FONT_SM, color=theme.AMBER_DIM)

        self.widgets = [
            self.moonraker_label, self.mode_label, self.fps_label,
            self.display_label, self.touch_label,
            self.version_label, self.about_label,
        ]

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        base_y = theme.CONTENT_Y
        draw_card(draw, cx + 2, base_y + 2, cw - 4, 118, border=True)
        draw_rule(draw, cx + 2, base_y + 124, cw - 4)
        draw_card(draw, cx + 2, base_y + 128, cw - 4, 46, border=True)

        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def on_enter(self):
        cfg = self.app.config
        self.moonraker_label.text = f"Moonraker: {cfg.moonraker_host}:{cfg.moonraker_port}"
        self.mode_label.text = f"Klipper Mode: {cfg.klipper_mode}"
        self.fps_label.text = f"Max FPS: {cfg.max_fps}"
        self.display_label.text = f"Display: {cfg.fb_device} ({cfg.screen_width}x{cfg.screen_height})"
        self.touch_label.text = f"Touch: {cfg.touch_device}"

    def update(self, state):
        pass

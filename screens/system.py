import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui.modal import Modal
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


class SystemScreen(Screen):
    title = "System"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 6
        bw = (cw - 16) // 2
        bh = 38
        gap = 8

        # Row 1: Klipper controls
        self.restart_btn = Button(cx + 4, y, bw, bh, "Restart Klipper",
                                  font_size=theme.FONT_MD)
        self.restart_btn.on_tap_cb = lambda: self._confirm(
            "Restart Klipper?", self.app.moonraker.restart_klipper)

        self.fw_restart_btn = Button(cx + 4 + bw + gap, y, bw, bh, "Restart Firmware",
                                     font_size=theme.FONT_MD)
        self.fw_restart_btn.on_tap_cb = lambda: self._confirm(
            "Restart firmware?", self.app.moonraker.restart_firmware)

        y += bh + gap
        # Row 2: Host controls
        self.reboot_btn = Button(cx + 4, y, bw, bh, "Reboot Host",
                                 color=theme.WARNING, font_size=theme.FONT_MD)
        self.reboot_btn.on_tap_cb = lambda: self._confirm(
            "Reboot the host machine?", self.app.moonraker.reboot)

        self.shutdown_btn = Button(cx + 4 + bw + gap, y, bw, bh, "Shutdown Host",
                                   color=theme.WARNING, font_size=theme.FONT_MD)
        self.shutdown_btn.on_tap_cb = lambda: self._confirm(
            "Shut down the host machine?", self.app.moonraker.shutdown)

        y += bh + gap + 4
        # Emergency stop
        self.estop_btn = Button(cx + 4, y, cw - 8, 42,
                                "EMERGENCY STOP", color=theme.DANGER,
                                font_size=theme.FONT_LG)
        self.estop_btn.on_tap_cb = lambda: self._confirm(
            "EMERGENCY STOP? This will halt the printer immediately.",
            self.app.moonraker.emergency_stop, modal_type="error")

        y += 48
        # Info
        self.info_label = Label(cx + 8, y, cw - 16, 16, "",
                                font_size=theme.FONT_SM, color=theme.TEXT_DIM)

        self.widgets = [
            self.restart_btn, self.fw_restart_btn,
            self.reboot_btn, self.shutdown_btn,
            self.estop_btn, self.info_label,
        ]

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        base_y = theme.CONTENT_Y
        # Klipper controls card
        draw_card(draw, cx, base_y + 2, cw, 44, fill=theme.PANEL)
        # Host controls card
        draw_card(draw, cx, base_y + 52, cw, 44, fill=theme.PANEL)
        # Rule before e-stop
        draw_rule(draw, cx, base_y + 100, cw)
        # E-stop card
        draw_card(draw, cx, base_y + 104, cw, 48, fill=theme.PANEL)

        # Draw widgets on top
        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _confirm(self, message, action_coro, modal_type="confirm"):
        def do_action():
            asyncio.ensure_future(action_coro())
            self.app.pop_modal()

        modal = Modal(
            self.app,
            title="Confirm",
            message=message,
            buttons=[
                ("Cancel", lambda: self.app.pop_modal()),
                ("OK", do_action),
            ],
            modal_type=modal_type
        )
        self.app.push_modal(modal)

    def update(self, state):
        mode = self.app.config.klipper_mode
        ver = state.klipper_version or "unknown"
        self.info_label.text = f"Klipper: {ver} | Mode: {mode}"

import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


class ExtrudeScreen(Screen):
    title = "Extrude"

    def __init__(self, app):
        super().__init__(app)
        self.amount = 25.0
        self.speed = 5.0

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 2

        # Temp display
        self.temp_label = Label(cx + 8, y, cw - 16, 18,
                                "Temp: 0/0 (must be >170C to extrude)",
                                font_size=theme.FONT_SM, color=theme.TEXT_DIM)
        y += 24

        # Amount selector
        self.amount_label = Label(cx + 8, y, 56, 24, "Amount:",
                                  font_size=theme.FONT_SM)
        amounts = self.app.config.extrude_amounts
        self.amount_buttons = []
        for i, a in enumerate(amounts):
            lbl = str(int(a)) if a >= 1 else str(a)
            btn = Button(cx + 68 + i * 68, y, 64, 24, f"{lbl}mm",
                         font_size=theme.FONT_SM)
            btn._value = a
            btn.on_tap_cb = lambda v=a: self._set_amount(v)
            self.amount_buttons.append(btn)
        y += 30

        # Speed selector
        self.speed_label_w = Label(cx + 8, y, 56, 24, "Speed:",
                                   font_size=theme.FONT_SM)
        speeds = self.app.config.extrude_speeds
        self.speed_buttons = []
        for i, s in enumerate(speeds):
            lbl = str(int(s)) if s >= 1 else str(s)
            btn = Button(cx + 68 + i * 68, y, 64, 24, f"{lbl}mm/s",
                         font_size=theme.FONT_SM)
            btn._value = s
            btn.on_tap_cb = lambda v=s: self._set_speed(v)
            self.speed_buttons.append(btn)
        y += 36

        # Extrude / Retract buttons
        bw = (cw - 16) // 2
        bh = 42
        self.extrude_btn = Button(cx + 4, y, bw, bh, "EXTRUDE",
                                  color=theme.SUCCESS, font_size=theme.FONT_LG)
        self.extrude_btn.on_tap_cb = lambda: self._extrude(self.amount)
        self.retract_btn = Button(cx + 4 + bw + 8, y, bw, bh, "RETRACT",
                                  color=theme.WARNING, font_size=theme.FONT_LG)
        self.retract_btn.on_tap_cb = lambda: self._extrude(-self.amount)
        y += bh + 6

        # Load / Unload buttons
        self.load_btn = Button(cx + 4, y, bw, bh, "LOAD",
                               color=theme.ACCENT, font_size=theme.FONT_LG)
        self.load_btn.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.load_filament())
        self.unload_btn = Button(cx + 4 + bw + 8, y, bw, bh, "UNLOAD",
                                 color=theme.ACCENT, font_size=theme.FONT_LG)
        self.unload_btn.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.unload_filament())

        self.widgets = [
            self.temp_label,
            self.amount_label, *self.amount_buttons,
            self.speed_label_w, *self.speed_buttons,
            self.extrude_btn, self.retract_btn,
            self.load_btn, self.unload_btn,
        ]

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        base_y = theme.CONTENT_Y
        # Selectors card (temp + amount + speed)
        draw_card(draw, cx, base_y, cw, 82, fill=theme.PANEL)
        # Rule
        draw_rule(draw, cx, base_y + 85, cw)
        # Action buttons card
        draw_card(draw, cx, base_y + 88, cw, 96, fill=theme.PANEL)

        # Draw widgets on top
        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _set_amount(self, val):
        self.amount = val

    def _set_speed(self, val):
        self.speed = val

    def _extrude(self, amount):
        speed_mm_min = self.speed * 60
        asyncio.ensure_future(self.app.moonraker.send_gcode(
            f"M83\nG1 E{amount} F{speed_mm_min}\nM82"
        ))

    def update(self, state):
        temp = state.extruder_temp or 0
        target = state.extruder_target or 0
        can_extrude = temp >= 170
        self.temp_label.text = f"Temp: {temp:.0f}/{target:.0f}C" + ("" if can_extrude else " (must be >170C)")
        self.temp_label.color = theme.TEXT if can_extrude else theme.WARNING

        self.extrude_btn.enabled = can_extrude
        self.retract_btn.enabled = can_extrude

        # Highlight active amount/speed (numeric comparison)
        for btn in self.amount_buttons:
            btn.color = theme.ACCENT if btn._value == self.amount else theme.BUTTON
        for btn in self.speed_buttons:
            btn.color = theme.ACCENT if btn._value == self.speed else theme.BUTTON

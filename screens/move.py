import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


class MoveScreen(Screen):
    title = "Move"

    def __init__(self, app):
        super().__init__(app)
        self.step_size = 10.0

    def build(self):
        CX = theme.CONTENT_X
        CY = theme.CONTENT_Y
        CW = theme.CONTENT_W
        CH = theme.CONTENT_H

        y = CY + 2
        bsz = 48           # d-pad button size (larger for touch)
        gap = 4
        steps = self.app.config.move_steps

        # Home buttons row (top)
        hbw = 68
        hbh = 28
        hgap = 4
        hx = CX + 4
        self.home_btn = Button(hx, y, hbw, hbh, "HOME ALL",
                               color=theme.ACCENT, font_size=theme.FONT_SM)
        self.home_btn.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.home())
        self.home_x = Button(hx + hbw + hgap, y, 44, hbh, "X", font_size=theme.FONT_SM)
        self.home_x.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.home("X"))
        self.home_y = Button(hx + hbw + 44 + hgap * 2, y, 44, hbh, "Y", font_size=theme.FONT_SM)
        self.home_y.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.home("Y"))
        self.home_z = Button(hx + hbw + 88 + hgap * 3, y, 44, hbh, "Z", font_size=theme.FONT_SM)
        self.home_z.on_tap_cb = lambda: asyncio.ensure_future(self.app.moonraker.home("Z"))

        # Disable motors button (right side)
        motors_x = CX + CW - 4 - 80
        self.motors_btn = Button(motors_x, y, 80, hbh, "Motors Off",
                                 color=theme.WARNING, font_size=theme.FONT_SM)
        self.motors_btn.on_tap_cb = lambda: asyncio.ensure_future(
            self.app.moonraker.send_gcode("M84"))

        # D-pad area: center the d-pad + Z group in content
        dpad_zone_w = bsz * 3 + gap * 2   # XY d-pad width
        z_zone_w = bsz + 16               # Z column width + gap
        total_controls_w = dpad_zone_w + z_zone_w + 20
        controls_start = CX + (CW - total_controls_w) // 2

        cx = controls_start + dpad_zone_w // 2   # center of d-pad
        cy = y + 36 + bsz + gap                  # vertical center of d-pad

        # XY D-pad (48x48 buttons)
        self.yp = Button(cx - bsz // 2, cy - bsz - gap, bsz, bsz, "Y+",
                         font_size=theme.FONT_SM)
        self.yp.on_tap_cb = lambda: self._move("Y", self.step_size)
        self.ym = Button(cx - bsz // 2, cy + gap, bsz, bsz, "Y-",
                         font_size=theme.FONT_SM)
        self.ym.on_tap_cb = lambda: self._move("Y", -self.step_size)
        self.xm = Button(cx - bsz - gap - bsz // 2, cy - bsz // 2, bsz, bsz, "X-",
                         font_size=theme.FONT_SM)
        self.xm.on_tap_cb = lambda: self._move("X", -self.step_size)
        self.xp = Button(cx + gap + bsz // 2, cy - bsz // 2, bsz, bsz, "X+",
                         font_size=theme.FONT_SM)
        self.xp.on_tap_cb = lambda: self._move("X", self.step_size)

        # Z column (right of d-pad)
        zx = controls_start + dpad_zone_w + 20
        self.zp = Button(zx, cy - bsz - gap, bsz, bsz, "Z+", font_size=theme.FONT_SM)
        self.zp.on_tap_cb = lambda: self._move("Z", self.step_size)
        self.zm = Button(zx, cy + gap, bsz, bsz, "Z-", font_size=theme.FONT_SM)
        self.zm.on_tap_cb = lambda: self._move("Z", -self.step_size)

        # Position display (below d-pad area)
        pos_y = cy + bsz + gap + 8
        pos_w = CW // 3 - 4
        self.pos_x = Label(CX + 8, pos_y, pos_w, 18, "X: 0.0",
                           font_size=theme.FONT_SM, bold=True)
        self.pos_y = Label(CX + 8 + pos_w, pos_y, pos_w, 18, "Y: 0.0",
                           font_size=theme.FONT_SM, bold=True, align="center")
        self.pos_z = Label(CX + 8 + pos_w * 2, pos_y, pos_w, 18, "Z: 0.00",
                           font_size=theme.FONT_SM, bold=True, align="right")

        # Homed indicator (below positions)
        self.homed_label = Label(CX + 8, pos_y + 20, CW - 16, 14, "Not homed",
                                 font_size=theme.FONT_XS, color=theme.TEXT_DIM,
                                 align="center")

        # Step size buttons (bottom row)
        sy = CY + CH - 34
        self.step_buttons = []
        n = len(steps)
        total_w = CW - 8
        sw = (total_w - (n - 1) * gap) // n
        for i, s in enumerate(steps):
            lbl = str(int(s)) if s >= 1 else str(s)
            btn = Button(CX + 4 + i * (sw + gap), sy, sw, 28, lbl,
                         font_size=theme.FONT_SM)
            btn._step_value = s  # store actual value for comparison
            btn.on_tap_cb = lambda sz=s: self._set_step(sz)
            self.step_buttons.append(btn)

        self.widgets = [
            self.home_btn, self.home_x, self.home_y, self.home_z, self.motors_btn,
            self.yp, self.ym, self.xm, self.xp,
            self.zp, self.zm,
            self.pos_x, self.pos_y, self.pos_z, self.homed_label,
            *self.step_buttons,
        ]

    def render(self, draw, image):
        CX = theme.CONTENT_X
        CY = theme.CONTENT_Y
        CW = theme.CONTENT_W
        CH = theme.CONTENT_H

        y = CY + 2
        bsz = 48
        gap = 4

        # Home row card
        draw_card(draw, CX, y - 2, CW, 32, fill=theme.PANEL)

        # D-pad + Z column backgrounds
        dpad_zone_w = bsz * 3 + gap * 2
        z_zone_w = bsz + 16
        total_controls_w = dpad_zone_w + z_zone_w + 20
        controls_start = CX + (CW - total_controls_w) // 2
        cx = controls_start + dpad_zone_w // 2
        cy = y + 36 + bsz + gap

        pad = 6
        # XY background
        xy_x = cx - bsz - gap - bsz // 2 - pad
        xy_y = cy - bsz - gap - pad
        xy_w = bsz * 3 + gap * 2 + pad * 2
        xy_h = bsz * 2 + gap + pad * 2
        draw_card(draw, xy_x, xy_y, xy_w, xy_h, fill=theme.PANEL)

        # Z background
        zx = controls_start + dpad_zone_w + 20
        z_x = zx - pad
        z_y = cy - bsz - gap - pad
        z_w = bsz + pad * 2
        z_h = bsz * 2 + gap + pad * 2
        draw_card(draw, z_x, z_y, z_w, z_h, fill=theme.PANEL)

        # Step row card
        sy = CY + CH - 34
        draw_card(draw, CX, sy - 18, CW, 50, fill=theme.PANEL)

        # Step size label
        f = theme.font(theme.FONT_XS)
        draw.text((CX + 4, sy - 14), "Step (mm):", fill=theme.TEXT_DIM, font=f)

        # Position row separator
        pos_y = cy + bsz + gap + 4
        draw_rule(draw, CX + 4, pos_y, CW - 8)

        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _move(self, axis, dist):
        speed = self.app.config.z_speed if axis == "Z" else self.app.config.xy_speed
        asyncio.ensure_future(self.app.moonraker.move(axis, dist, speed))

    def _set_step(self, size):
        self.step_size = size

    def update(self, state):
        x, y, z = state.position
        homed = state.homed_axes or ""

        # Color-code position labels by homed state
        self.pos_x.text = f"X: {x:.1f}"
        self.pos_x.color = theme.SUCCESS if "x" in homed else theme.TEXT_DIM
        self.pos_y.text = f"Y: {y:.1f}"
        self.pos_y.color = theme.SUCCESS if "y" in homed else theme.TEXT_DIM
        self.pos_z.text = f"Z: {z:.2f}"
        self.pos_z.color = theme.SUCCESS if "z" in homed else theme.TEXT_DIM

        # Homed status text
        if homed == "xyz":
            self.homed_label.text = "All axes homed"
            self.homed_label.color = theme.SUCCESS
        elif homed:
            self.homed_label.text = f"Homed: {homed.upper()}"
            self.homed_label.color = theme.WARNING
        else:
            self.homed_label.text = "Not homed"
            self.homed_label.color = theme.DANGER

        # Disable movement buttons when relevant axes not homed
        xy_homed = "x" in homed and "y" in homed
        z_homed = "z" in homed
        self.xp.enabled = xy_homed
        self.xm.enabled = xy_homed
        self.yp.enabled = xy_homed
        self.ym.enabled = xy_homed
        self.zp.enabled = z_homed
        self.zm.enabled = z_homed

        # Highlight active step size (numeric comparison, not string)
        for btn in self.step_buttons:
            btn.color = theme.ACCENT if btn._step_value == self.step_size else theme.BUTTON

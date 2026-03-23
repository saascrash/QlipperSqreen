"""Dashboard screen — information-dense summary of printer state."""

import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.progress_bar import ProgressBar
from ui.button import Button
from ui.mini_graph import MiniGraph
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


_CX = theme.CONTENT_X
_CY = theme.CONTENT_Y
_CW = theme.CONTENT_W
_CH = theme.CONTENT_H
_PAD = 6
_LX = _CX + _PAD
_IW = _CW - 2 * _PAD


def _fmt_time(seconds):
    if seconds is None or seconds <= 0:
        return "--:--:--"
    s = int(seconds)
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def _fmt_temp(current, target):
    current = current or 0
    target = target or 0
    if target > 0:
        return f"{current:.0f}/{target:.0f}"
    return f"{current:.0f}"


def _temp_color(current, target):
    current = current or 0
    target = target or 0
    if target > 0 and abs(current - target) > 3:
        return theme.HEAT_HEATING
    if target > 0:
        return theme.HEAT_AT_TARGET
    if current > 40:
        return theme.TEXT_VALUE
    return theme.HEAT_COLD


class DashboardScreen(Screen):
    title = "Dashboard"

    def build(self):
        y = _CY + 2

        # === ROW 1: Temperature readouts (3 columns) ===
        col_w = _IW // 3
        self.ext_tag = Label(_LX, y, 28, 14, "EXT",
                             font_size=theme.FONT_SM, color=theme.TEXT_DIM)
        self.ext_val = Label(_LX + 30, y, col_w - 34, 14, "",
                             font_size=theme.FONT_SM, bold=True)
        col2 = _LX + col_w
        self.bed_tag = Label(col2, y, 28, 14, "BED",
                             font_size=theme.FONT_SM, color=theme.TEXT_DIM)
        self.bed_val = Label(col2 + 30, y, col_w - 34, 14, "",
                             font_size=theme.FONT_SM, bold=True)
        col3 = _LX + 2 * col_w
        self.chm_tag = Label(col3, y, 28, 14, "CHM",
                             font_size=theme.FONT_SM, color=theme.TEXT_DIM)
        self.chm_val = Label(col3 + 30, y, col_w - 34, 14, "",
                             font_size=theme.FONT_SM, bold=True)
        y += 16

        # === ROW 2: Temp sparkline graph ===
        self.graph = MiniGraph(_LX, y, _IW, 28, y_min=0.0, y_max=300.0)
        y += 30

        self._rule1_y = y
        y += 3

        # === ROW 3: File / State info ===
        self.file_label = Label(_LX, y, _IW, 13, "",
                                font_size=theme.FONT_SM, color=theme.TEXT)
        y += 14

        # === ROW 4: Progress bar ===
        self.progress = ProgressBar(_LX, y, _IW, 13, show_text=True)
        y += 15

        # === ROW 5: Time / ETA ===
        hw = _IW // 2
        self.time_label = Label(_LX, y, hw, 13, "", font_size=theme.FONT_SM)
        self.eta_label = Label(_LX + hw, y, hw, 13, "",
                               font_size=theme.FONT_SM, align="right")
        y += 14

        # === ROW 6: Layer / Z ===
        self.layer_label = Label(_LX, y, hw, 13, "",
                                 font_size=theme.FONT_SM, color=theme.TEXT_DIM)
        self.z_label = Label(_LX + hw, y, hw, 13, "",
                             font_size=theme.FONT_SM, color=theme.TEXT_DIM, align="right")
        y += 15

        self._rule2_y = y
        y += 3

        # === ROW 7: Speed / Flow / Fan / PA ===
        qw = _IW // 4
        self.spd_label = Label(_LX, y, qw, 13, "", font_size=theme.FONT_SM)
        self.flw_label = Label(_LX + qw, y, qw, 13, "", font_size=theme.FONT_SM)
        self.fan_label = Label(_LX + 2 * qw, y, qw, 13, "", font_size=theme.FONT_SM)
        self.pa_label = Label(_LX + 3 * qw, y, qw, 13, "",
                              font_size=theme.FONT_SM, color=theme.TEXT_DIM, align="right")
        y += 15

        self._rule3_y = y
        y += 3

        # === ROW 8: Position + Homing + Mesh + Limits summary ===
        third = _IW // 3
        self.pos_label = Label(_LX, y, third, 13, "",
                               font_size=theme.FONT_XS, color=theme.TEXT_DIM)
        self.homed_label = Label(_LX + third, y, third, 13, "",
                                 font_size=theme.FONT_XS, align="center")
        self.mesh_label = Label(_LX + 2 * third, y, third, 13, "",
                                font_size=theme.FONT_XS, color=theme.TEXT_DIM, align="right")
        y += 13

        # === ROW 9: Velocity / Accel / SCV / Shaper ===
        self.limits_label = Label(_LX, y, _IW // 2, 13, "",
                                  font_size=theme.FONT_XS, color=theme.TEXT_DIM)
        self.shaper_label = Label(_LX + _IW // 2, y, _IW // 2, 13, "",
                                  font_size=theme.FONT_XS, color=theme.TEXT_DIM, align="right")
        y += 13

        # === ROW 10: Filament used / Z-offset / Connection ===
        self.filament_label = Label(_LX, y, _IW // 2, 13, "",
                                    font_size=theme.FONT_XS, color=theme.TEXT_DIM)
        self.zoffset_label = Label(_LX + _IW // 2, y, _IW // 2, 13, "",
                                   font_size=theme.FONT_XS, color=theme.TEXT_DIM, align="right")
        y += 16

        # === Quick action buttons (printing only) ===
        btn_y = _CY + _CH - 26
        btn_w = (_IW - 8) // 3
        self.btn_pause = Button(_LX, btn_y, btn_w, 22, "PAUSE",
                                font_size=theme.FONT_SM,
                                on_tap=lambda: asyncio.ensure_future(
                                    self.app.moonraker.pause_print()))
        self.btn_resume = Button(_LX + btn_w + 4, btn_y, btn_w, 22, "RESUME",
                                 color=theme.SUCCESS, font_size=theme.FONT_SM,
                                 on_tap=lambda: asyncio.ensure_future(
                                     self.app.moonraker.resume_print()))
        self.btn_cancel = Button(_LX + 2 * (btn_w + 4), btn_y, btn_w, 22, "CANCEL",
                                 color=theme.DANGER, font_size=theme.FONT_SM,
                                 text_color=(255, 255, 255, 255),
                                 on_tap=lambda: asyncio.ensure_future(
                                     self.app.moonraker.cancel_print()))
        self.btn_pause.visible = False
        self.btn_resume.visible = False
        self.btn_cancel.visible = False

        self.widgets = [
            self.ext_tag, self.ext_val,
            self.bed_tag, self.bed_val,
            self.chm_tag, self.chm_val,
            self.graph,
            self.file_label, self.progress,
            self.time_label, self.eta_label,
            self.layer_label, self.z_label,
            self.spd_label, self.flw_label, self.fan_label, self.pa_label,
            self.pos_label, self.homed_label, self.mesh_label,
            self.limits_label, self.shaper_label,
            self.filament_label, self.zoffset_label,
            self.btn_pause, self.btn_resume, self.btn_cancel,
        ]

    def render(self, draw, image):
        draw_rule(draw, _LX, self._rule1_y, _IW)
        draw_rule(draw, _LX, self._rule2_y, _IW)
        draw_rule(draw, _LX, self._rule3_y, _IW)

        state = self.app.state
        self.graph.series = {}
        if state.temp_history_ext:
            self.graph.add_series("ext", list(state.temp_history_ext), theme.ACCENT)
        if state.temp_history_bed:
            self.graph.add_series("bed", list(state.temp_history_bed), theme.ACCENT_DIM)

        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def update(self, state):
        # --- Temperatures ---
        et, ett = state.extruder_temp or 0, state.extruder_target or 0
        bt, btt = state.bed_temp or 0, state.bed_target or 0
        ct, ctt = state.chamber_temp or 0, state.chamber_target or 0

        self.ext_val.text = _fmt_temp(et, ett)
        self.ext_val.color = _temp_color(et, ett)
        self.bed_val.text = _fmt_temp(bt, btt)
        self.bed_val.color = _temp_color(bt, btt)
        self.chm_val.text = _fmt_temp(ct, ctt) if ctt > 0 else f"{ct:.0f}"
        self.chm_val.color = _temp_color(ct, ctt)

        # --- Print info ---
        printing = state.state in ("printing", "paused")

        if printing:
            fname = state.filename or "--"
            if len(fname) > 50:
                fname = fname[:47] + "..."
            self.file_label.text = fname
            self.progress.progress = state.progress or 0.0

            elapsed = state.print_duration or 0
            self.time_label.text = f"Elapsed: {_fmt_time(elapsed)}"
            prog = state.progress or 0
            if prog > 0.01 and elapsed > 10:
                eta = elapsed / prog - elapsed
                self.eta_label.text = f"ETA: {_fmt_time(eta)}"
            else:
                self.eta_label.text = "ETA: --:--:--"

            if state.total_layers and state.total_layers > 0:
                self.layer_label.text = f"Layer {state.current_layer or 0}/{state.total_layers}"
            else:
                self.layer_label.text = ""

            _, _, z = state.position
            self.z_label.text = f"Z: {z:.2f}mm"
        else:
            self.file_label.text = state.state.capitalize()
            self.file_label.color = {
                "ready": theme.SUCCESS,
                "error": theme.DANGER,
                "disconnected": theme.TEXT_DIM,
                "standby": theme.TEXT_DIM,
            }.get(state.state, theme.TEXT)
            self.progress.progress = 0.0
            self.time_label.text = ""
            self.eta_label.text = ""
            self.layer_label.text = ""
            self.z_label.text = ""

        # --- Speed / Flow / Fan / PA ---
        spd = (state.speed_factor or 1) * 100
        flw = (state.extrude_factor or 1) * 100
        fan = (state.fan_speed or 0) * 100
        pa = state.pressure_advance or 0.0
        self.spd_label.text = f"Spd:{spd:.0f}%"
        self.flw_label.text = f"Flw:{flw:.0f}%"
        self.fan_label.text = f"Fan:{fan:.0f}%"
        self.pa_label.text = f"PA:{pa:.3f}"

        # --- Position + Homing ---
        x, y, z = state.position
        self.pos_label.text = f"X:{x:.1f} Y:{y:.1f} Z:{z:.2f}"

        homed = state.homed_axes or ""
        if homed == "xyz":
            self.homed_label.text = "Homed: XYZ"
            self.homed_label.color = theme.SUCCESS
        elif homed:
            self.homed_label.text = f"Homed: {homed.upper()}"
            self.homed_label.color = theme.WARNING
        else:
            self.homed_label.text = "Not homed"
            self.homed_label.color = theme.DANGER

        # --- Mesh profile ---
        mesh = state.mesh_profile
        self.mesh_label.text = f"Mesh: {mesh}" if mesh else "Mesh: --"

        # --- Limits ---
        vel = state.max_velocity or 0
        acc = state.max_accel or 0
        self.limits_label.text = f"Vel:{vel:.0f} Acc:{acc:.0f}"

        # --- Input Shaper ---
        sfx = state.shaper_freq_x or 0
        sfy = state.shaper_freq_y or 0
        stx = state.shaper_type_x or ""
        sty = state.shaper_type_y or ""
        if sfx > 0 or sfy > 0:
            self.shaper_label.text = f"IS: {stx}@{sfx:.0f} {sty}@{sfy:.0f}"
        else:
            self.shaper_label.text = "IS: --"

        # --- Filament / Z-offset ---
        if printing and state.filament_used:
            fil_m = state.filament_used / 1000.0
            self.filament_label.text = f"Filament: {fil_m:.1f}m"
        else:
            self.filament_label.text = ""

        zo = state.z_offset or 0
        self.zoffset_label.text = f"Z-offset: {zo:+.3f}"

        # --- Button visibility ---
        self.btn_pause.visible = state.state == "printing"
        self.btn_resume.visible = state.state == "paused"
        self.btn_cancel.visible = printing

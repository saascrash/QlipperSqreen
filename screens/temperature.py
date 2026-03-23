import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui.mini_graph import MiniGraph
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


def _temp_color(current, target):
    if target > 0 and abs(current - target) > 3:
        return theme.HEAT_HEATING
    if target > 0:
        return theme.HEAT_AT_TARGET
    return theme.AMBER


class TemperatureScreen(Screen):
    title = "Temperature"

    def build(self):
        has_chamber = self.app.moonraker.features.get("chamber_heater", False)

        cx = theme.CONTENT_X
        cy = theme.CONTENT_Y
        cw = theme.CONTENT_W
        pad = 6

        # --- 3-column temperature readouts ---
        col_w = 140
        col_gap = (cw - 3 * col_w) // 4  # even spacing between columns
        col_positions = [
            cx + col_gap,
            cx + col_gap + col_w + col_gap,
            cx + 2 * (col_gap + col_w) + col_gap,
        ]

        y = cy + 4

        # Column headers
        self.ext_title = Label(col_positions[0], y, col_w, 14, "EXT",
                               font_size=theme.FONT_SM, bold=True, color=theme.AMBER)
        self.bed_title = Label(col_positions[1], y, col_w, 14, "BED",
                               font_size=theme.FONT_SM, bold=True, color=theme.AMBER)
        self.chamber_title = Label(col_positions[2], y, col_w, 14, "CHM",
                                   font_size=theme.FONT_SM, bold=True, color=theme.AMBER)

        # Temperature values
        y += 16
        self.ext_temp = Label(col_positions[0], y, col_w, 24, "0/0",
                              font_size=theme.FONT_LG, bold=True, color=theme.AMBER)
        self.bed_temp = Label(col_positions[1], y, col_w, 24, "0/0",
                              font_size=theme.FONT_LG, bold=True, color=theme.AMBER)
        self.chamber_temp_label = Label(col_positions[2], y, col_w, 24, "0",
                                        font_size=theme.FONT_LG, bold=True, color=theme.AMBER)

        # --- Mini graph ---
        graph_y = cy + 48
        graph_h = 100
        self.graph = MiniGraph(cx + pad, graph_y, cw - 2 * pad, graph_h,
                               y_min=0.0, y_max=300.0)

        # --- Preset button grids ---
        btn_y = graph_y + graph_h + 6
        bh = 22
        gap = 3

        self.ext_buttons = self._build_preset_col(
            col_positions[0], btn_y, col_w, bh, gap,
            self.app.config.extruder_presets, self._set_ext)

        self.bed_buttons = self._build_preset_col(
            col_positions[1], btn_y, col_w, bh, gap,
            self.app.config.bed_presets, self._set_bed)

        self.chamber_buttons = []
        if has_chamber:
            self.chamber_buttons = self._build_preset_col(
                col_positions[2], btn_y, col_w, bh, gap,
                self.app.config.chamber_presets, self._set_chamber)

        # --- Preheat profile buttons (bottom row) ---
        profiles = self.app.config.preheat_profiles
        preheat_y = cy + theme.CONTENT_H - bh - 4
        self.preheat_buttons = []
        if profiles:
            total_gap = (len(profiles) - 1) * 4
            pw = min(140, (cw - 2 * pad - total_gap) // max(len(profiles), 1))
            for i, profile in enumerate(profiles):
                bx = cx + pad + i * (pw + 4)
                btn = Button(bx, preheat_y, pw, bh, profile["name"],
                             color=theme.AMBER, font_size=theme.FONT_SM)
                btn.on_tap_cb = lambda p=profile: self._apply_preheat(p)
                self.preheat_buttons.append(btn)

        self.widgets = [
            self.ext_title, self.ext_temp,
            self.bed_title, self.bed_temp,
            self.chamber_title, self.chamber_temp_label,
            self.graph,
            *self.ext_buttons, *self.bed_buttons,
            *self.chamber_buttons, *self.preheat_buttons,
        ]

    def _build_preset_col(self, x, y, col_w, bh, gap, presets, set_fn):
        """Build a 3-column grid of preset buttons + OFF button."""
        buttons = []
        bw = (col_w - 2 * gap) // 3
        for i, temp in enumerate(presets):
            col = i % 3
            row = i // 3
            bx = x + col * (bw + gap)
            by = y + row * (bh + gap)
            btn = Button(bx, by, bw, bh, f"{temp}", font_size=theme.FONT_SM)
            btn.on_tap_cb = lambda t=temp: set_fn(t)
            buttons.append(btn)
        off_row = (len(presets) + 2) // 3
        btn_off = Button(x, y + off_row * (bh + gap), bw, bh,
                         "OFF", color=theme.HEAT_OVER, font_size=theme.FONT_SM)
        btn_off.on_tap_cb = lambda: set_fn(0)
        buttons.append(btn_off)
        return buttons

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        pad = 6

        # Rule below temperature readouts
        draw_rule(draw, cx + pad, theme.CONTENT_Y + 44, cw - 2 * pad)

        # Rule above preheat row
        preheat_rule_y = theme.CONTENT_Y + theme.CONTENT_H - 30
        draw_rule(draw, cx + pad, preheat_rule_y, cw - 2 * pad)

        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _set_ext(self, temp):
        asyncio.ensure_future(self.app.moonraker.set_temp("extruder", temp))

    def _set_bed(self, temp):
        asyncio.ensure_future(self.app.moonraker.set_temp("heater_bed", temp))

    def _set_chamber(self, temp):
        asyncio.ensure_future(self.app.moonraker.set_temp("chamber", temp))

    def _apply_preheat(self, profile):
        if profile.get("extruder"):
            asyncio.ensure_future(self.app.moonraker.set_temp("extruder", profile["extruder"]))
        if profile.get("bed"):
            asyncio.ensure_future(self.app.moonraker.set_temp("heater_bed", profile["bed"]))
        if profile.get("chamber") and self.app.moonraker.features.get("chamber_heater"):
            asyncio.ensure_future(self.app.moonraker.set_temp("chamber", profile["chamber"]))

    def update(self, state):
        # Update temperature labels
        self.ext_temp.text = f"{state.extruder_temp:.0f}/{state.extruder_target:.0f}"
        self.ext_temp.color = _temp_color(state.extruder_temp, state.extruder_target)

        self.bed_temp.text = f"{state.bed_temp:.0f}/{state.bed_target:.0f}"
        self.bed_temp.color = _temp_color(state.bed_temp, state.bed_target)

        ct = state.chamber_temp or 0
        ctar = state.chamber_target or 0
        if ctar > 0:
            self.chamber_temp_label.text = f"{ct:.0f}/{ctar:.0f}"
        else:
            self.chamber_temp_label.text = f"{ct:.0f}"
        self.chamber_temp_label.color = _temp_color(ct, ctar)

        # Update graph series from ring buffers
        self.graph.series.clear()
        self.graph.add_series("ext", state.temp_history_ext, theme.AMBER)
        self.graph.add_series("bed", state.temp_history_bed, theme.AMBER_DIM)
        self.graph.add_series("chm", state.temp_history_chamber, theme.HEAT_COLD)

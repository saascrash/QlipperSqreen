import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui import theme
from ui.draw_helpers import draw_card, lerp_color


class BedMeshScreen(Screen):
    title = "Bed Mesh"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y + 2
        bottom = theme.CONTENT_Y + theme.CONTENT_H

        self.profile_label = Label(cx + 4, y, 200, 22, "Profile: --",
                                   font_size=theme.FONT_SM, bold=True)
        self.calibrate_btn = Button(cx + cw - 216, y, 90, 22, "Calibrate",
                                    color=theme.ACCENT, font_size=theme.FONT_SM)
        self.calibrate_btn.on_tap_cb = lambda: asyncio.ensure_future(
            self.app.moonraker.send_gcode("BED_MESH_CALIBRATE"))
        self.clear_btn = Button(cx + cw - 120, y, 70, 22, "Clear",
                                color=theme.DANGER, font_size=theme.FONT_SM)
        self.clear_btn.on_tap_cb = lambda: asyncio.ensure_future(
            self.app.moonraker.send_gcode("BED_MESH_CLEAR"))

        self.range_label = Label(cx + 4, bottom - 18,
                                 cw - 8, 16, "", font_size=theme.FONT_SM,
                                 color=theme.TEXT_DIM)

        self.widgets = [
            self.profile_label, self.calibrate_btn, self.clear_btn,
            self.range_label,
        ]

    def _draw_mesh(self, draw, matrix):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W

        if not matrix or not matrix[0]:
            f = theme.font(theme.FONT_MD)
            draw.text((cx + cw // 2 - 60, theme.CONTENT_Y + 80),
                      "No mesh data", fill=theme.TEXT_DIM, font=f)
            return

        rows = len(matrix)
        cols = len(matrix[0])
        # Flatten for min/max
        flat = [v for row in matrix for v in row]
        vmin, vmax = min(flat), max(flat)
        vrange = max(vmax - vmin, 0.001)

        # Draw area within content bounds
        mx = cx + 12
        my = theme.CONTENT_Y + 30
        mw = cw - 24
        mh = theme.CONTENT_H - 56

        cell_w = mw // cols
        cell_h = mh // rows

        # Color scheme: deep blue-green (low) -> amber (mid) -> warm green (high)
        color_low = (40, 80, 100, 255)
        color_mid = (180, 130, 30, 255)
        color_high = (60, 200, 100, 255)

        for r in range(rows):
            for c in range(cols):
                val = matrix[r][c]
                ratio = (val - vmin) / vrange
                if ratio < 0.5:
                    color = lerp_color(color_low, color_mid, ratio * 2)
                else:
                    color = lerp_color(color_mid, color_high, (ratio - 0.5) * 2)

                x1 = mx + c * cell_w
                y1 = my + r * cell_h
                draw.rectangle([x1, y1, x1 + cell_w - 1, y1 + cell_h - 1],
                                fill=color)

                # Value text
                f = theme.font(9)
                txt = f"{val:.3f}"
                bb = f.getbbox(txt)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                if cell_w > tw + 2 and cell_h > th + 2:
                    draw.text((x1 + (cell_w - tw) // 2, y1 + (cell_h - th) // 2),
                              txt, fill=(0, 0, 0, 255), font=f)

        self.range_label.text = f"Range: {vrange:.4f}mm  Min: {vmin:.4f}  Max: {vmax:.4f}"

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        # Border around mesh visualization area
        mx = cx + 8
        my = theme.CONTENT_Y + 26
        mw = cw - 16
        mh = theme.CONTENT_H - 50
        draw_card(draw, mx, my, mw, mh, fill=theme.BG_DIM, border=True)

        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)
        self._draw_mesh(draw, self.app.state.mesh_matrix)

    def update(self, state):
        self.profile_label.text = f"Profile: {state.mesh_profile or '--'}"

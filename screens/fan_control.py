import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


def _pretty_name(obj_name):
    """Convert 'fan_generic cooling_fan' -> 'Cooling Fan'."""
    if " " in obj_name:
        name = obj_name.split(" ", 1)[1]
    else:
        name = obj_name
    return name.replace("_", " ").title()


class FanControlScreen(Screen):
    title = "Fans"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        self._fan_rows = []
        self.widgets = []

        y = theme.CONTENT_Y + 2
        row_h = 54  # height per fan section
        bh = 24
        gap = 3

        # Get only controllable fan objects (exclude firmware-controlled fans)
        fan_objects = [o for o in getattr(self.app.moonraker, '_fan_objects', [])
                       if o == "fan" or o.startswith("fan_generic ")]

        def sort_key(name):
            if name == "fan":
                return (0, name)
            return (1, name)

        fan_objects = sorted(fan_objects, key=sort_key)

        # Also include chamber heater if present
        has_chamber = self.app.moonraker.features.get("chamber_heater", False)

        for fan_obj in fan_objects:
            name = _pretty_name(fan_obj)

            # Title + value
            title = Label(cx + 8, y, 240, 16, name,
                          font_size=theme.FONT_SM, bold=True, color=theme.ACCENT)
            value = Label(cx + cw - 108, y, 100, 16, "0%",
                          font_size=theme.FONT_SM, bold=True, color=theme.TEXT_DIM,
                          align="right")
            self.widgets.extend([title, value])

            # Preset buttons
            buttons = []
            by = y + 18
            presets = [0, 25, 50, 75, 100]
            pw = 56
            for i, pct in enumerate(presets):
                label = "OFF" if pct == 0 else f"{pct}%"
                color = theme.DANGER if pct == 0 else theme.BUTTON
                btn = Button(cx + 4 + i * (pw + gap), by, pw, bh, label,
                             color=color, font_size=theme.FONT_SM)
                btn.on_tap_cb = lambda v=pct, fn=fan_obj: self._set_fan(v, fn)
                buttons.append(btn)
                self.widgets.append(btn)

            self._fan_rows.append({
                "obj": fan_obj,
                "title": title,
                "value": value,
                "buttons": buttons,
            })

            y += row_h

        # Chamber heater section
        if has_chamber:
            self._chamber_y = y
            ch_title = Label(cx + 8, y, 240, 16, "Chamber Heater",
                             font_size=theme.FONT_SM, bold=True, color=theme.ACCENT)
            self.ch_value = Label(cx + cw - 108, y, 100, 16, "0C",
                                  font_size=theme.FONT_SM, bold=True, color=theme.TEXT_DIM,
                                  align="right")
            self.widgets.extend([ch_title, self.ch_value])

            by = y + 18
            ch_presets = [0, 40, 50, 60]
            pw = 56
            self.ch_buttons = []
            for i, temp in enumerate(ch_presets):
                label = "OFF" if temp == 0 else f"{temp}C"
                color = theme.DANGER if temp == 0 else theme.BUTTON
                btn = Button(cx + 4 + i * (pw + gap), by, pw, bh, label,
                             color=color, font_size=theme.FONT_SM)
                btn.on_tap_cb = lambda t=temp: self._set_chamber(t)
                self.ch_buttons.append(btn)
                self.widgets.append(btn)
            y += row_h
        else:
            self.ch_value = None
            self.ch_buttons = []
            self._chamber_y = None

        self._total_h = y - theme.CONTENT_Y

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        base_y = theme.CONTENT_Y
        draw_card(draw, cx, base_y, cw,
                  min(self._total_h + 4, theme.CONTENT_H), fill=theme.PANEL)

        # Rules between sections
        y = base_y + 54
        for i in range(len(self._fan_rows) - 1):
            draw_rule(draw, cx + 4, y - 2, cw - 8)
            y += 54
        if self._chamber_y is not None and self._fan_rows:
            draw_rule(draw, cx + 4, self._chamber_y - 2, cw - 8)

        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def _set_fan(self, speed_pct, fan_obj):
        asyncio.ensure_future(self.app.moonraker.set_fan_speed(speed_pct, fan_obj))

    def _set_chamber(self, temp):
        asyncio.ensure_future(self.app.moonraker.set_temp("chamber", temp))

    def update(self, state):
        for row in self._fan_rows:
            obj = row["obj"]
            spd = state.fan_speeds.get(obj, 0)
            pct = spd * 100
            row["value"].text = f"{pct:.0f}%"
            row["value"].color = theme.ACCENT if pct > 0 else theme.TEXT_DIM

            # Highlight active preset
            for btn in row["buttons"]:
                if btn.label == "OFF":
                    continue
                p = int(btn.label.replace("%", ""))
                btn.color = theme.ACCENT if abs(pct - p) < 2 else theme.BUTTON

        if self.ch_value:
            ct = state.chamber_temp or 0
            ctar = state.chamber_target or 0
            if ctar > 0:
                self.ch_value.text = f"{ct:.0f}/{ctar:.0f}C"
                self.ch_value.color = theme.WARNING if abs(ct - ctar) > 3 else theme.SUCCESS
            else:
                self.ch_value.text = f"{ct:.0f}C"
                self.ch_value.color = theme.TEXT_DIM

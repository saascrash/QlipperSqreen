import asyncio
from ui.screen import Screen
from ui.button import Button
from ui import theme


class MacrosScreen(Screen):
    title = "Macros"

    def build(self):
        self._build_buttons()

    def on_enter(self):
        self._build_buttons()

    def _build_buttons(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        self.widgets = []
        macros = self.app.config.macro_buttons

        # Also discover macros from Moonraker if available
        if not macros:
            available = self.app.moonraker._available_objects
            macros = []
            for obj in sorted(available):
                if obj.startswith("gcode_macro "):
                    name = obj.split(" ", 1)[1]
                    if not name.startswith("_") and name not in ("PAUSE", "RESUME",
                            "CANCEL_PRINT", "PRINT_START", "PRINT_END",
                            "M600", "M601", "M602", "M603", "M604"):
                        macros.append(name)

        if not macros:
            return

        # Grid: 4 columns
        cols = 4
        gap = 4
        pad = 4
        bw = (cw - 2 * pad - (cols - 1) * gap) // cols
        bh = 34
        y = theme.CONTENT_Y + 4

        for i, name in enumerate(macros[:20]):  # max 20
            col = i % cols
            row = i // cols
            bx = cx + pad + col * (bw + gap)
            by = y + row * (bh + gap)
            # Truncate long names
            label = name[:12] if len(name) > 12 else name
            btn = Button(bx, by, bw, bh, label, font_size=theme.FONT_SM)
            btn.on_tap_cb = lambda n=name: self._run_macro(n)
            self.widgets.append(btn)

    def _run_macro(self, name):
        asyncio.ensure_future(self.app.moonraker.send_gcode(name))

    def update(self, state):
        pass

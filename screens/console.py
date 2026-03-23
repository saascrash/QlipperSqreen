import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui.scroll_list import ScrollList
from ui.keyboard import FullKeyboard
from ui import theme
from ui.draw_helpers import draw_card


class ConsoleScreen(Screen):
    title = "Console"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y
        bottom = theme.CONTENT_Y + theme.CONTENT_H

        self.output_list = ScrollList(cx, y, cw, theme.CONTENT_H - 32,
                                      item_height=16)
        self.output_list.render_item = self._render_line

        # Input area
        iy = bottom - 30
        self.input_btn = Button(cx + 4, iy, cw - 84, 26, "Tap to enter G-code...",
                                color=theme.BG, text_color=theme.TEXT_DIM,
                                font_size=theme.FONT_SM)
        self.input_btn.on_tap_cb = self._open_keyboard

        self.send_btn = Button(cx + cw - 76, iy, 68, 26, "SEND",
                               color=theme.ACCENT, font_size=theme.FONT_SM)
        self.send_btn.on_tap_cb = self._send_last

        self._last_cmd = ""
        self.widgets = [self.input_btn, self.send_btn]

    def on_enter(self):
        self._sync_output()

    def _sync_output(self):
        lines = list(self.app.state.console_output)
        was_at_bottom = (self.output_list.scroll_offset >= self.output_list.max_scroll - 2)
        old_count = len(self.output_list.items)
        self.output_list.items = lines
        # Auto-scroll to bottom if user was already at bottom or new items arrived
        if was_at_bottom or len(lines) != old_count:
            self.output_list.scroll_offset = self.output_list.max_scroll

    def _render_line(self, draw, item, x, y, w, h, selected):
        f = theme.font(9)
        text = str(item)
        color = theme.ACCENT if text.startswith("//") else theme.TEXT_DIM
        draw.text((x + 4, y + 1), text[:80], fill=color, font=f)

    def _open_keyboard(self):
        kb = FullKeyboard(self.app, title="G-code", value="",
                          on_submit=self._on_submit)
        self.app.push_modal(kb)

    def _on_submit(self, text):
        self._last_cmd = text
        self.app.state.console_output.append(f"> {text}")
        asyncio.ensure_future(self.app.moonraker.send_gcode(text))

    def _send_last(self):
        if self._last_cmd:
            self.app.state.console_output.append(f"> {self._last_cmd}")
            asyncio.ensure_future(self.app.moonraker.send_gcode(self._last_cmd))

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        bottom = theme.CONTENT_Y + theme.CONTENT_H
        # Input area background
        iy = bottom - 32
        draw_card(draw, cx, iy, cw, 30, fill=theme.PANEL, border=True)

        self.output_list.draw(draw, image)
        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def handle_touch(self, event_type, x, y):
        if event_type == "up":
            for w in self.widgets:
                if w.hit_test(x, y):
                    w.on_tap()
                    return True
        return False

    def handle_drag(self, dx, dy, x, y):
        if self.output_list.hit_test(x, y):
            self.output_list.handle_drag(dy)

    def update(self, state):
        self._sync_output()

import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.button import Button
from ui.modal import Modal
from ui import theme
from ui.draw_helpers import draw_card, draw_rule


def _fmt_size(size_bytes):
    if size_bytes < 1024:
        return f"{size_bytes}B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f}KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f}MB"


class FileBrowserScreen(Screen):
    title = "Files"

    ITEM_H = 36
    ITEMS_PER_PAGE = (theme.CONTENT_H - 24) // 36

    def __init__(self, app):
        super().__init__(app)
        self._files = []
        self._path = "/gcodes"
        self._loading = False
        self._scroll_offset = 0

    def build(self):
        CX = theme.CONTENT_X
        CY = theme.CONTENT_Y
        CW = theme.CONTENT_W

        y = CY

        # Path label within content area
        self.path_label = Label(CX + 6, y + 2, CW - 90, 18, "Path: /gcodes/",
                                font_size=theme.FONT_SM, color=theme.TEXT_DIM)

        # Refresh button at top-right of content area
        self.refresh_btn = Button(CX + CW - 78, y, 72, 20, "Refresh",
                                  font_size=theme.FONT_SM, color=theme.ACCENT)
        self.refresh_btn.on_tap_cb = lambda: self._refresh()

        self.status_label = Label(CX, y + 24 + 60, CW, 18, "Loading...",
                                  font_size=theme.FONT_SM, color=theme.TEXT_DIM,
                                  align="center")

        # Page up/down buttons at top-right (below header bar)
        btn_w = 36
        btn_h = 20
        btn_x = CX + CW - btn_w * 2 - 6
        self.up_btn = Button(btn_x, y + 22, btn_w, btn_h, "<<",
                             font_size=theme.FONT_SM)
        self.up_btn.on_tap_cb = self._scroll_up
        self.down_btn = Button(btn_x + btn_w + 4, y + 22, btn_w, btn_h, ">>",
                               font_size=theme.FONT_SM)
        self.down_btn.on_tap_cb = self._scroll_down

        self.widgets = [self.path_label, self.refresh_btn, self.status_label,
                        self.up_btn, self.down_btn]

    def on_enter(self):
        self._refresh()

    def _refresh(self):
        if self._loading:
            return
        self._loading = True
        self._scroll_offset = 0
        self.status_label.text = "Loading..."
        self.status_label.visible = True
        asyncio.ensure_future(self._load_files())

    async def _load_files(self):
        try:
            result = await self.app.moonraker.list_files()
            if result and isinstance(result, list):
                self._files = sorted(result, key=lambda f: f.get("modified", 0),
                                     reverse=True)
            elif result and isinstance(result, dict):
                self._files = sorted(result.get("result", []),
                                     key=lambda f: f.get("modified", 0), reverse=True)
            else:
                self._files = []

            if self._files:
                self.status_label.visible = False
            else:
                self.status_label.text = "No files found"
                self.status_label.visible = True
        except Exception as e:
            self.status_label.text = f"Error: {e}"
        finally:
            self._loading = False
            self.app._force_render = True

    def _scroll_up(self):
        if self._scroll_offset > 0:
            self._scroll_offset -= self.ITEMS_PER_PAGE
            if self._scroll_offset < 0:
                self._scroll_offset = 0
            self.app._force_render = True

    def _scroll_down(self):
        max_offset = max(0, len(self._files) - self.ITEMS_PER_PAGE)
        if self._scroll_offset < max_offset:
            self._scroll_offset += self.ITEMS_PER_PAGE
            if self._scroll_offset > max_offset:
                self._scroll_offset = max_offset
            self.app._force_render = True

    def _render_file_item(self, draw, item, x, y, w, h, selected):
        if selected:
            draw.rectangle([x, y, x + w - 1, y + h - 1], fill=theme.ACCENT)
        elif ((y - theme.CONTENT_Y) // h) % 2 == 0:
            draw.rectangle([x, y, x + w - 1, y + h - 1], fill=theme.PANEL)

        f = theme.font(theme.FONT_SM)
        name = item.get("path", item.get("filename", "???"))
        if len(name) > 38:
            name = name[:35] + "..."
        color = theme.TEXT if not selected else (255, 255, 255, 255)
        draw.text((x + 6, y + 3), name, fill=color, font=f)

        size = item.get("size", 0)
        size_text = _fmt_size(size)
        bb = f.getbbox(size_text)
        sw = bb[2] - bb[0]
        draw.text((x + w - sw - 6, y + 3), size_text, fill=theme.AMBER_DIM, font=f)

        modified = item.get("modified", 0)
        if modified:
            import time as _time
            date_str = _time.strftime("%m/%d %H:%M", _time.localtime(modified))
            draw.text((x + 6, y + 18), date_str, fill=theme.AMBER_DIM,
                      font=theme.font(theme.FONT_XS))

    def _on_file_tap(self, index):
        if index < 0 or index >= len(self._files):
            return
        item = self._files[index]
        filename = item.get("path", item.get("filename", ""))
        if not filename:
            return
        size_text = _fmt_size(item.get("size", 0))

        def start_print():
            asyncio.ensure_future(self.app.moonraker.start_print(filename))
            self.app.pop_modal()
            self.app.switch_screen("dashboard")

        modal = Modal(
            self.app,
            title="Print File",
            message=f"{filename}\nSize: {size_text}\n\nStart printing this file?",
            buttons=[
                ("Cancel", lambda: self.app.pop_modal()),
                ("PRINT", start_print),
            ],
            modal_type="confirm"
        )
        self.app.push_modal(modal)

    def render(self, draw, image):
        CX = theme.CONTENT_X
        CY = theme.CONTENT_Y
        CW = theme.CONTENT_W
        CH = theme.CONTENT_H

        y = CY

        # Header bar card
        draw_card(draw, CX, y, CW, 22, fill=theme.PANEL)

        # File list area
        list_y = y + 24
        list_w = CW
        item_h = self.ITEM_H
        visible = self._files[self._scroll_offset:self._scroll_offset + self.ITEMS_PER_PAGE]

        # Dark background for list area
        draw.rectangle([CX, list_y, CX + list_w - 1, list_y + CH - 24 - 1],
                       fill=theme.BG_DIM)

        for i, item in enumerate(visible):
            iy = list_y + i * item_h
            self._render_file_item(draw, item, CX, iy, list_w, item_h, False)
            # Separator rule
            if i < len(visible) - 1:
                draw_rule(draw, CX + 4, iy + item_h - 1, list_w - 8)

        # Update button states
        self.up_btn.enabled = self._scroll_offset > 0
        self.down_btn.enabled = self._scroll_offset + self.ITEMS_PER_PAGE < len(self._files)

        # Draw widgets (header labels, page buttons)
        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

        # Page indicator next to page buttons
        if len(self._files) > self.ITEMS_PER_PAGE:
            page = self._scroll_offset // self.ITEMS_PER_PAGE + 1
            total = (len(self._files) + self.ITEMS_PER_PAGE - 1) // self.ITEMS_PER_PAGE
            page_text = f"{page}/{total}"
            f = theme.font(theme.FONT_XS)
            tw, _ = theme.textsize_cached(draw, page_text, theme.FONT_XS)
            # Draw between the two page buttons area
            pg_x = CX + CW - 36 * 2 - 6 - tw - 8
            draw.text((pg_x, y + 25), page_text, fill=theme.TEXT_DIM, font=f)

    def handle_touch(self, event_type, x, y):
        if event_type != "up":
            return False
        # Widget buttons (refresh, page up/down)
        for w in self.widgets:
            if w.hit_test(x, y):
                w.on_tap()
                return True
        # File item taps
        CX = theme.CONTENT_X
        CW = theme.CONTENT_W
        list_y = theme.CONTENT_Y + 24
        list_bottom = theme.CONTENT_Y + theme.CONTENT_H
        if CX <= x < CX + CW and list_y <= y < list_bottom:
            rel_idx = (y - list_y) // self.ITEM_H
            abs_idx = self._scroll_offset + rel_idx
            if 0 <= abs_idx < len(self._files):
                self._on_file_tap(abs_idx)
                return True
        return False

    def update(self, state):
        pass

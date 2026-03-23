"""Scrollable list — Windows Mobile style."""

from PIL import ImageDraw, Image
from ui.widget import Widget
from ui import theme
from ui.draw_helpers import draw_sunken


class ScrollList(Widget):
    def __init__(self, x, y, w, h, item_height=28, on_select=None):
        super().__init__(x, y, w, h)
        self.item_height = item_height
        self.items = []
        self.render_item = None
        self.scroll_offset = 0
        self.selected_index = -1
        self.on_select_cb = on_select
        self._drag_start_offset = 0
        self._scrollbar_w = 6

    @property
    def visible_count(self):
        return self.h // self.item_height

    @property
    def max_scroll(self):
        total = len(self.items) * self.item_height
        return max(0, total - self.h)

    def set_items(self, items):
        self.items = items
        self.scroll_offset = 0
        self.selected_index = -1

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        if not self.render_item:
            return

        # Sunken list area
        draw_sunken(draw, self.x, self.y, self.w, self.h,
                     fill=(255, 255, 255, 255))

        first = self.scroll_offset // self.item_height
        pixel_offset = self.scroll_offset % self.item_height
        count = self.visible_count + 2

        content_w = self.w - self._scrollbar_w - 2

        for i in range(count):
            idx = first + i
            if idx < 0 or idx >= len(self.items):
                continue
            iy = self.y - pixel_offset + i * self.item_height
            if iy + self.item_height < self.y or iy >= self.y + self.h:
                continue
            selected = (idx == self.selected_index)
            self.render_item(draw, self.items[idx], self.x + 1, iy, content_w,
                             self.item_height, selected)
            # Separator
            sep_y = iy + self.item_height - 1
            if self.y < sep_y < self.y + self.h - 1:
                draw.line([(self.x + 2, sep_y), (self.x + content_w - 2, sep_y)],
                          fill=theme.BG_DIM)

        # Scrollbar (raised 3D bar)
        if self.max_scroll > 0 and len(self.items) > 0:
            total_h = len(self.items) * self.item_height
            bar_h = max(12, int(self.h * self.h / total_h))
            bar_y = int(self.scroll_offset * (self.h - bar_h) / self.max_scroll)
            sx = self.x + self.w - self._scrollbar_w
            # Scrollbar track
            draw.rectangle([sx, self.y + 1, sx + self._scrollbar_w - 1, self.y + self.h - 2],
                           fill=theme.BG_DIM)
            # Scrollbar thumb (raised)
            draw.rectangle([sx, self.y + bar_y, sx + self._scrollbar_w - 1, self.y + bar_y + bar_h],
                           fill=theme.BUTTON)
            draw.line([(sx, self.y + bar_y), (sx + self._scrollbar_w - 2, self.y + bar_y)],
                      fill=theme.EDGE_LIGHT)
            draw.line([(sx, self.y + bar_y + bar_h), (sx + self._scrollbar_w - 1, self.y + bar_y + bar_h)],
                      fill=theme.EDGE_DARK)

    def handle_drag(self, dy):
        self.scroll_offset = max(0, min(self.max_scroll,
                                        self._drag_start_offset - dy))

    def start_drag(self):
        self._drag_start_offset = self.scroll_offset

    def handle_tap(self, x, y):
        if not self.hit_test(x, y):
            return False
        rel_y = y - self.y + self.scroll_offset
        idx = rel_y // self.item_height
        if 0 <= idx < len(self.items):
            self.selected_index = idx
            if self.on_select_cb:
                self.on_select_cb(idx, self.items[idx])
            return True
        return False

from ui.screen import Screen
from ui.button import Button
from ui import theme
from ui.draw_helpers import draw_card, draw_rule
from icons import ICONS
from ui.nav import MENU_PAGE_1, MENU_PAGE_2


# All menu items in a single flat list (no _more/_back)
ALL_MENU_ITEMS = [item for item in MENU_PAGE_1 if not item[0].startswith("_")] + \
                 [item for item in MENU_PAGE_2 if not item[0].startswith("_")]


class MainMenuScreen(Screen):
    title = "Menu"

    def __init__(self, app):
        super().__init__(app)
        self.page = 0

    def build(self):
        self._build_page()

    @property
    def _items_per_page(self):
        return 12  # 4 cols x 3 rows

    @property
    def _total_pages(self):
        items = self._get_available_items()
        return max(1, (len(items) + self._items_per_page - 1) // self._items_per_page)

    def _get_available_items(self):
        return [(k, l, ic) for k, l, ic in ALL_MENU_ITEMS if self._is_available(k)]

    def _build_page(self):
        self.widgets = []
        items = self._get_available_items()
        per_page = self._items_per_page
        start = self.page * per_page
        page_items = items[start:start + per_page]

        CX = theme.CONTENT_X
        CY = theme.CONTENT_Y
        CW = theme.CONTENT_W
        CH = theme.CONTENT_H

        # Grid: 4 cols x 3 rows
        pad = 6
        gap = 4
        cols, rows = 4, 3
        has_arrows = self._total_pages > 1
        arrow_w = 36 if has_arrows else 0
        grid_w = CW - 2 * pad - arrow_w
        cell_w = (grid_w - (cols - 1) * gap) // cols
        cell_h = (CH - 2 * pad - (rows - 1) * gap) // rows

        for i, (key, label, icon_name) in enumerate(page_items):
            if i >= cols * rows:
                break
            col = i % cols
            row = i // cols
            x = CX + pad + col * (cell_w + gap)
            y = CY + pad + row * (cell_h + gap)

            btn = Button(x, y, cell_w, cell_h, "",
                         color=theme.MENU_CELL,
                         font_size=theme.FONT_SM)
            btn._menu_key = key
            btn._menu_label = label
            btn._menu_icon = icon_name
            btn.enabled = True
            btn.on_tap_cb = lambda k=key: self._on_item_tap(k)
            self.widgets.append(btn)

        # Arrow buttons on far right if multi-page
        if has_arrows:
            arrow_x = CX + CW - pad - arrow_w + 2
            arrow_h = 40

            # Up arrow
            self.up_btn = Button(arrow_x, CY + pad, arrow_w - 4, arrow_h,
                                 "^", font_size=theme.FONT_LG)
            self.up_btn.on_tap_cb = self._page_up
            self.up_btn.enabled = self.page > 0
            self.widgets.append(self.up_btn)

            # Page indicator text (stored for render)
            self._page_text = f"{self.page + 1}/{self._total_pages}"

            # Down arrow
            self.down_btn = Button(arrow_x, CY + CH - pad - arrow_h,
                                   arrow_w - 4, arrow_h, "v", font_size=theme.FONT_LG)
            self.down_btn.on_tap_cb = self._page_down
            self.down_btn.enabled = self.page < self._total_pages - 1
            self.widgets.append(self.down_btn)

    def _is_available(self, key):
        if key.startswith("_"):
            return True
        always = {"dashboard", "temps", "move", "extrude", "files", "fans",
                  "fine_tune", "console", "macros", "system", "settings",
                  "main_menu"}
        if key in always:
            return True
        features = getattr(self.app, "_features", {})
        feature_map = {
            "bed_mesh": "bed_mesh",
            "fans": "fan",
            "limits": "toolhead",
            "input_shaper": "input_shaper",
            "retraction": "firmware_retraction",
            "exclude_objects": "exclude_object",
            "bed_level": "screws_tilt_adjust",
        }
        if key in feature_map:
            return features.get(feature_map[key], True)
        return True

    def _on_item_tap(self, key):
        if key in self.app.screens:
            self.app.switch_screen(key)

    def _page_up(self):
        if self.page > 0:
            self.page -= 1
            self._build_page()
            self.app._force_render = True

    def _page_down(self):
        if self.page < self._total_pages - 1:
            self.page += 1
            self._build_page()
            self.app._force_render = True

    def render(self, draw, image):
        CX = theme.CONTENT_X
        CY = theme.CONTENT_Y
        CW = theme.CONTENT_W
        CH = theme.CONTENT_H

        pad = 6
        gap = 4
        cols, rows = 4, 3
        has_arrows = self._total_pages > 1
        arrow_w = 36 if has_arrows else 0
        grid_w = CW - 2 * pad - arrow_w
        cell_h = (CH - 2 * pad - (rows - 1) * gap) // rows

        # Amber rules between rows
        for r in range(1, rows):
            sep_y = CY + pad + r * (cell_h + gap) - gap // 2 - 1
            draw_rule(draw, CX + pad, sep_y, grid_w)

        for w in self.widgets:
            if not w.visible:
                continue

            # Menu grid cells get custom rendering
            if hasattr(w, "_menu_key"):
                draw_card(draw, w.x, w.y, w.w, w.h,
                          fill=w.color if w.enabled else theme.BUTTON_DISABLED)
                icon_name = getattr(w, "_menu_icon", None)
                label = getattr(w, "_menu_label", "")
                icon_color = theme.ACCENT
                text_color = theme.TEXT

                cx = w.x + w.w // 2
                if icon_name and icon_name in ICONS:
                    ICONS[icon_name](draw, cx, w.y + w.h // 2 - 10, 24, icon_color)
                f = theme.font(theme.FONT_SM)
                tw, _ = theme.textsize_cached(draw, label, theme.FONT_SM)
                draw.text((cx - tw // 2, w.y + w.h - 18), label, fill=text_color, font=f)
            else:
                # Arrow buttons -- draw normally
                w.draw(draw, image)

        # Page indicator between arrows
        if has_arrows:
            page_text = f"{self.page + 1}/{self._total_pages}"
            f = theme.font(theme.FONT_XS)
            tw, _ = theme.textsize_cached(draw, page_text, theme.FONT_XS)
            arrow_x = CX + CW - pad - arrow_w + 2
            mid_y = CY + CH // 2
            draw.text((arrow_x + (arrow_w - 4 - tw) // 2, mid_y - 4),
                      page_text, fill=theme.TEXT_DIM, font=f)

    def update(self, state):
        pass

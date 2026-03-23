import asyncio
from ui.screen import Screen
from ui.label import Label
from ui.scroll_list import ScrollList
from ui.modal import Modal
from ui import theme
from ui.draw_helpers import draw_card


class ExcludeObjectsScreen(Screen):
    title = "Exclude Objects"

    def build(self):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y

        self.status_label = Label(cx + 8, y + 2, cw - 16, 18, "Objects in current print:",
                                  font_size=theme.FONT_SM, color=theme.TEXT_DIM)

        self.obj_list = ScrollList(cx, y + 22, cw, theme.CONTENT_H - 22,
                                   item_height=28, on_select=self._on_select)
        self.obj_list.render_item = self._render_object

        self.widgets = [self.status_label]

    def _render_object(self, draw, item, x, y, w, h, selected):
        name = item.get("name", "???")
        excluded = name in (self.app.state.excluded_objects or [])
        current = name == self.app.state.current_object

        if selected:
            draw.rectangle([x, y, x + w, y + h - 1], fill=theme.ACCENT)
        elif excluded:
            draw.rectangle([x, y, x + w, y + h - 1], fill=theme.BG_DIM)

        f = theme.font(theme.FONT_SM)
        prefix = "[ ] " if excluded else "[X] "
        color = theme.TEXT_DISABLED if excluded else theme.TEXT
        if current and not excluded:
            color = theme.SUCCESS
        draw.text((x + 6, y + 5), prefix + name, fill=color, font=f)

        if current and not excluded:
            draw.text((x + w - 60, y + 5), "(active)", fill=theme.SUCCESS,
                      font=theme.font(9))

    def _on_select(self, index, item):
        name = item.get("name", "")
        if name in (self.app.state.excluded_objects or []):
            return  # already excluded

        modal = Modal(
            self.app,
            title="Exclude Object",
            message=f"Exclude '{name}' from the current print?",
            buttons=[
                ("Cancel", lambda: self.app.pop_modal()),
                ("Exclude", lambda: self._exclude(name)),
            ],
            modal_type="warning"
        )
        self.app.push_modal(modal)

    def _exclude(self, name):
        asyncio.ensure_future(self.app.moonraker.exclude_object(name))
        self.app.pop_modal()

    def render(self, draw, image):
        cx = theme.CONTENT_X
        cw = theme.CONTENT_W
        y = theme.CONTENT_Y
        # Status label panel header
        draw_card(draw, cx, y, cw, 22, fill=theme.PANEL)

        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)
        self.obj_list.draw(draw, image)

    def handle_touch(self, event_type, x, y):
        if event_type == "up":
            return self.obj_list.handle_tap(x, y)
        return False

    def handle_drag(self, dx, dy, x, y):
        if self.obj_list.hit_test(x, y):
            self.obj_list.handle_drag(dy)

    def update(self, state):
        objects = state.print_objects or []
        self.obj_list.set_items(objects)
        n_excl = len(state.excluded_objects or [])
        self.status_label.text = f"Objects: {len(objects)} ({n_excl} excluded)"

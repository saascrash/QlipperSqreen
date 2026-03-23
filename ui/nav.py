"""Navigation system: vertical rail + status stripe — Windows Mobile 6.1 style."""

from PIL import ImageDraw, Image
from ui import theme
from ui.draw_helpers import draw_title_bar, draw_gradient_h, lerp_color
from icons import ICONS


# Nav rail tab configs: (key, icon_name)
IDLE_TABS = [
    ("dashboard", "home"),
    ("temps", "thermometer"),
    ("move", "move"),
    ("files", "file"),
    ("main_menu", "menu"),
]

PRINT_TABS = [
    ("dashboard", "home"),
    ("fine_tune", "tune"),
    ("console", "console"),
    ("files", "file"),
    ("main_menu", "menu"),
]

# Main menu page definitions: list of (key, label, icon_name)
MENU_PAGE_1 = [
    ("dashboard", "DASH", "home"),
    ("temps", "TEMP", "thermometer"),
    ("move", "MOVE", "move"),
    ("extrude", "EXTR", "extrude"),
    ("files", "FILE", "file"),
    ("fans", "FANS", "fan"),
    ("fine_tune", "TUNE", "tune"),
    ("console", "TERM", "console"),
]

MENU_PAGE_2 = [
    ("macros", "MACRO", "gear"),
    ("bed_mesh", "MESH", "mesh"),
    ("bed_level", "LEVEL", "level"),
    ("exclude_objects", "EXCL", "gear"),
    ("system", "SYS", "system"),
    ("settings", "CONF", "gear"),
    ("limits", "LIM", "limits"),
    ("input_shaper", "SHAPR", "shaper"),
    ("retraction", "RETR", "retract"),
]


class NavRail:
    """Vertical navigation rail — Windows Mobile blue sidebar."""

    CELL_H = 44
    ICON_SIZE = 20

    def __init__(self, app):
        self.app = app
        self.tab_defs = IDLE_TABS

    def update_context(self, printer_state):
        is_printing = printer_state in ("printing", "paused")
        self.tab_defs = PRINT_TABS if is_printing else IDLE_TABS

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        rail_w = theme.RAIL_W
        top = theme.STRIPE_H

        # Blue gradient background (WinMo sidebar)
        draw_gradient_h(draw, 0, top, rail_w, theme.SCREEN_H - top,
                        theme.NAV_BG, theme.RAIL_BG, steps=6)

        # Right edge highlight
        draw.line([(rail_w - 1, top), (rail_w - 1, theme.SCREEN_H - 1)],
                  fill=theme.EDGE_DARK)

        for i, (key, icon_name) in enumerate(self.tab_defs):
            cy = top + i * self.CELL_H + self.CELL_H // 2
            cx = rail_w // 2
            is_active = (key == self.app.active_key)

            # Active: bright white highlight box
            if is_active:
                hl_top = top + i * self.CELL_H + 2
                hl_bot = top + (i + 1) * self.CELL_H - 2
                # Semi-transparent white highlight
                draw.rectangle([2, hl_top, rail_w - 3, hl_bot],
                               fill=(255, 255, 255, 50))
                # Left indicator bar
                draw.rectangle([0, hl_top + 4, 2, hl_bot - 4],
                               fill=(255, 255, 255, 255))

            color = (255, 255, 255, 255) if is_active else (180, 200, 230, 255)

            if icon_name in ICONS:
                ICONS[icon_name](draw, cx, cy, self.ICON_SIZE, color)

    def handle_touch(self, event_type, x, y):
        if event_type == "up" and x < theme.RAIL_W and y >= theme.STRIPE_H:
            idx = (y - theme.STRIPE_H) // self.CELL_H
            if 0 <= idx < len(self.tab_defs):
                key = self.tab_defs[idx][0]
                self.app.switch_screen(key)
                return True
        return False


class StatusStripe:
    """Windows Mobile title bar — blue gradient with white text."""

    STATE_COLORS = {
        "ready": theme.STATE_READY,
        "printing": (255, 255, 255, 255),
        "paused": (255, 220, 100, 255),
        "error": (255, 100, 100, 255),
        "disconnected": (180, 180, 180, 255),
        "standby": (180, 200, 230, 255),
    }

    def __init__(self, app):
        self.app = app

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        h = theme.STRIPE_H

        # Blue gradient title bar
        draw_title_bar(draw, 0, 0, theme.SCREEN_W, h)

        state = self.app.state
        f_micro = theme.font(theme.FONT_MICRO)

        # Connection dot
        dot_color = (0, 255, 0, 255) if state.connected else (255, 0, 0, 255)
        draw.ellipse([3, 4, 9, 10], fill=dot_color)

        # State text (white on blue)
        state_text = state.state.capitalize()
        state_color = self.STATE_COLORS.get(state.state, (255, 255, 255, 255))
        draw.text((13, 2), state_text, fill=state_color, font=f_micro)

        # Filename (center)
        fname = state.filename or ""
        if fname:
            if len(fname) > 28:
                fname = fname[:25] + "..."
            fw, _ = theme.textsize_cached(draw, fname, theme.FONT_MICRO)
            fx = (theme.SCREEN_W - fw) // 2
            draw.text((fx, 2), fname, fill=(200, 220, 255, 255), font=f_micro)

        # Mini temp readouts (right, white on blue)
        ext = state.extruder_temp or 0
        bed = state.bed_temp or 0
        chm = state.chamber_temp or 0
        temp_text = f"E:{ext:.0f} B:{bed:.0f} C:{chm:.0f}"
        tw, _ = theme.textsize_cached(draw, temp_text, theme.FONT_MICRO)
        draw.text((theme.SCREEN_W - tw - 4, 2), temp_text,
                  fill=(200, 220, 255, 255), font=f_micro)

    def handle_touch(self, event_type, x, y):
        return False


# Backward compat aliases
NavBar = NavRail
Header = StatusStripe

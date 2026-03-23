#!/usr/bin/env python3
"""QlipperSqreen: Framebuffer printer dashboard with dirty-region rendering."""

import asyncio
import logging
import sys
import time

from PIL import Image, ImageDraw

from config import Config
from framebuffer import Framebuffer
from touch import TouchHandler
from moonraker import MoonrakerClient
from state import PrinterState
from ui import theme
from ui.nav import NavRail, StatusStripe
from ui.draw_helpers import draw_scanlines
from screens.main_menu import MainMenuScreen
from screens.dashboard import DashboardScreen
from screens.temperature import TemperatureScreen
from screens.move import MoveScreen
from screens.print_control import PrintControlScreen
from screens.file_browser import FileBrowserScreen
from screens.fine_tune import FineTuneScreen
from screens.extrude import ExtrudeScreen
from screens.fan_control import FanControlScreen
from screens.console import ConsoleScreen
from screens.macros import MacrosScreen
from screens.system import SystemScreen
from screens.settings import SettingsScreen
from screens.bed_mesh import BedMeshScreen
from screens.bed_level import BedLevelScreen
from screens.limits import LimitsScreen
from screens.input_shaper import InputShaperScreen
from screens.retraction import RetractionScreen
from screens.exclude_objects import ExcludeObjectsScreen

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("fbscreen")

SWIPE_THRESHOLD = 30
SWIPE_EDGE_ZONE = 25


def _state_fingerprint(state):
    """Return a tuple of key state values for change detection.
    Round aggressively to avoid redraws from sub-degree temp noise."""
    return (
        state.state, state.connected,
        round(state.extruder_temp), round(state.extruder_target),
        round(state.bed_temp), round(state.bed_target),
        round(state.chamber_temp), round(state.chamber_target),
        state.filename, round(state.progress, 2),
        int(state.print_duration or 0) // 5,  # only update every 5 seconds
        state.current_layer, state.total_layers,
        tuple(round(p, 1) for p in state.position),
        state.homed_axes,
        round(state.speed_factor, 2), round(state.extrude_factor, 2),
        round(state.fan_speed, 2), round(state.pressure_advance, 3),
        round(state.z_offset, 3),
        state.mesh_profile,
        round(state.max_velocity or 0), round(state.max_accel or 0),
    )


def _stripe_fingerprint(state):
    """Fingerprint for the status stripe (changes less often)."""
    return (
        state.state, state.connected,
        round(state.extruder_temp), round(state.bed_temp), round(state.chamber_temp),
        state.filename,
    )


class App:
    def __init__(self, config: Config):
        self.config = config
        self.state = PrinterState()
        self.fb = None
        self.touch = None
        self.moonraker = MoonrakerClient(config.moonraker_host, config.moonraker_port, self.state)

        self.screens = {}
        self.active_key = "main_menu"
        self.nav = NavRail(self)
        self.stripe = StatusStripe(self)
        self.modal_stack = []

        self._features = {}
        self._screen_history = []
        self._last_render = 0.0
        self._force_render = True
        self._canvas = None
        self._prev_printer_state = ""

        # Dirty region tracking
        self._rail_cache = None       # Cached rail image (PIL)
        self._rail_active_key = None  # What tab was active when cached
        self._rail_tab_defs = None    # What tabs were shown
        self._stripe_cache = None     # Cached stripe image (PIL)
        self._stripe_fp = None        # Stripe fingerprint
        self._content_fp = None       # Content fingerprint
        self._prev_active_key = None  # Detect screen switches

        # Touch state
        self._ts_down_x = 0
        self._ts_down_y = 0
        self._ts_down_time = 0.0

    def _init_screens(self):
        self.screens = {
            "main_menu": MainMenuScreen(self),
            "dashboard": DashboardScreen(self),
            "temps": TemperatureScreen(self),
            "move": MoveScreen(self),
            "print": PrintControlScreen(self),
            "files": FileBrowserScreen(self),
            "fine_tune": FineTuneScreen(self),
            "extrude": ExtrudeScreen(self),
            "fans": FanControlScreen(self),
            "console": ConsoleScreen(self),
            "macros": MacrosScreen(self),
            "system": SystemScreen(self),
            "settings": SettingsScreen(self),
            "bed_mesh": BedMeshScreen(self),
            "bed_level": BedLevelScreen(self),
            "limits": LimitsScreen(self),
            "input_shaper": InputShaperScreen(self),
            "retraction": RetractionScreen(self),
            "exclude_objects": ExcludeObjectsScreen(self),
        }
        for s in self.screens.values():
            s.build()

    def register_screen(self, key, screen_cls):
        s = screen_cls(self)
        s.build()
        self.screens[key] = s

    def switch_screen(self, key):
        if key in self.screens and key != self.active_key:
            old = self.screens.get(self.active_key)
            if old:
                old.on_exit()
            self._screen_history.append(self.active_key)
            if len(self._screen_history) > 10:
                self._screen_history = self._screen_history[-10:]
            self.active_key = key
            new = self.screens.get(key)
            if new:
                new.on_enter()
            self._force_render = True

    def go_back(self):
        if self._screen_history:
            prev = self._screen_history.pop()
            old = self.screens.get(self.active_key)
            if old:
                old.on_exit()
            self.active_key = prev
            new = self.screens.get(prev)
            if new:
                new.on_enter()
            self._force_render = True

    @property
    def active_screen(self):
        return self.screens.get(self.active_key)

    def push_modal(self, modal):
        self.modal_stack.append(modal)
        self._force_render = True

    def pop_modal(self):
        if self.modal_stack:
            self.modal_stack.pop()
            self._force_render = True

    async def _on_touch(self, event_type, x, y):
        if self.modal_stack:
            modal = self.modal_stack[-1]
            if hasattr(modal, "handle_touch"):
                modal.handle_touch(event_type, x, y)
            self._force_render = True
            return

        if event_type == "down":
            self._ts_down_x = x
            self._ts_down_y = y
            self._ts_down_time = time.monotonic()
            if self.active_screen and x >= theme.RAIL_W and y >= theme.STRIPE_H:
                self.active_screen.handle_touch("down", x, y)
            self._force_render = True
            return

        if event_type != "up":
            return

        self._force_render = True
        dx = x - self._ts_down_x
        dy = y - self._ts_down_y

        if (self._ts_down_x < SWIPE_EDGE_ZONE and
                dx > SWIPE_THRESHOLD and
                abs(dy) < abs(dx) and
                self._screen_history):
            self.go_back()
            return

        tx, ty = self._ts_down_x, self._ts_down_y

        if tx < theme.RAIL_W:
            if self.nav.handle_touch("up", tx, ty):
                return

        if ty < theme.STRIPE_H:
            return

        if self.active_screen:
            self.active_screen.handle_touch("up", tx, ty)

    def _rebuild_feature_screens(self):
        log.info("Rebuilding feature-dependent screens")
        for key in ("fans", "temps", "main_menu"):
            if key in self.screens:
                self.screens[key].build()

    def _render_rail(self, draw, image):
        """Render nav rail, using cache when possible."""
        tab_id = (self.active_key, id(self.nav.tab_defs))
        if self._rail_active_key == tab_id and self._rail_cache is not None:
            # Paste cached rail
            image.paste(self._rail_cache, (0, theme.STRIPE_H))
            return False  # not dirty
        # Redraw rail
        self.nav.draw(draw, image)
        # Cache it
        rail_region = image.crop((0, theme.STRIPE_H, theme.RAIL_W, theme.SCREEN_H))
        self._rail_cache = rail_region.copy()
        self._rail_active_key = tab_id
        return True  # dirty

    def _render_stripe(self, draw, image):
        """Render status stripe, using cache when possible."""
        fp = _stripe_fingerprint(self.state)
        if self._stripe_fp == fp and self._stripe_cache is not None:
            image.paste(self._stripe_cache, (0, 0))
            return False
        self.stripe.draw(draw, image)
        stripe_region = image.crop((0, 0, theme.SCREEN_W, theme.STRIPE_H))
        self._stripe_cache = stripe_region.copy()
        self._stripe_fp = fp
        return True

    def _render_frame(self):
        """Full render — used for force_render (touch, screen switch, modal)."""
        if self._canvas is None:
            self._canvas = Image.new("RGBA", (theme.SCREEN_W, theme.SCREEN_H), theme.BG)
        image = self._canvas
        draw = ImageDraw.Draw(image)
        draw.rectangle([0, 0, theme.SCREEN_W - 1, theme.SCREEN_H - 1], fill=theme.BG)

        self.nav.update_context(self.state.state)

        cur_state = self.state.state
        if (cur_state == "printing" and self._prev_printer_state != "printing"
                and self.active_key in ("files", "main_menu")):
            self.switch_screen("dashboard")
        self._prev_printer_state = cur_state

        if self.moonraker.features and self.moonraker.features != self._features:
            first_time = not self._features
            self._features = dict(self.moonraker.features)
            if first_time:
                self._rebuild_feature_screens()

        self._render_stripe(draw, image)

        if self.active_screen:
            self.active_screen.update(self.state)
            self.active_screen.render(draw, image)

        self._render_rail(draw, image)

        if self.modal_stack:
            modal = self.modal_stack[-1]
            if hasattr(modal, "draw"):
                modal.draw(draw, image)

        # Update fingerprints
        self._content_fp = _state_fingerprint(self.state)
        self._prev_active_key = self.active_key

        return image

    def _render_incremental(self):
        """Incremental render — only redraw zones that changed. Returns None if nothing changed."""
        if self._canvas is None:
            return self._render_frame()

        # Check if content needs redraw
        new_fp = _state_fingerprint(self.state)
        screen_switched = self.active_key != self._prev_active_key
        content_dirty = (new_fp != self._content_fp) or screen_switched

        # Check stripe
        new_stripe_fp = _stripe_fingerprint(self.state)
        stripe_dirty = new_stripe_fp != self._stripe_fp

        # Check rail
        self.nav.update_context(self.state.state)
        rail_tab_id = (self.active_key, id(self.nav.tab_defs))
        rail_dirty = rail_tab_id != self._rail_active_key

        # Nothing changed — skip render entirely
        if not content_dirty and not stripe_dirty and not rail_dirty:
            return None

        image = self._canvas
        draw = ImageDraw.Draw(image)

        # Auto-switch
        cur_state = self.state.state
        if (cur_state == "printing" and self._prev_printer_state != "printing"
                and self.active_key in ("files", "main_menu")):
            self.switch_screen("dashboard")
            content_dirty = True
            rail_dirty = True
        self._prev_printer_state = cur_state

        # Feature sync
        if self.moonraker.features and self.moonraker.features != self._features:
            first_time = not self._features
            self._features = dict(self.moonraker.features)
            if first_time:
                self._rebuild_feature_screens()
                content_dirty = True

        dirty_regions = []

        if stripe_dirty:
            # Clear stripe area
            draw.rectangle([0, 0, theme.SCREEN_W - 1, theme.STRIPE_H - 1], fill=theme.BG)
            self._render_stripe(draw, image)
            dirty_regions.append((0, 0, theme.SCREEN_W, theme.STRIPE_H))

        if content_dirty:
            # Clear content area
            draw.rectangle([theme.RAIL_W, theme.STRIPE_H,
                           theme.SCREEN_W - 1, theme.SCREEN_H - 1], fill=theme.BG)
            if self.active_screen:
                self.active_screen.update(self.state)
                self.active_screen.render(draw, image)
            self._content_fp = new_fp
            self._prev_active_key = self.active_key
            dirty_regions.append((theme.RAIL_W, theme.STRIPE_H,
                                 theme.CONTENT_W, theme.CONTENT_H))

        if rail_dirty:
            # Clear rail area
            draw.rectangle([0, theme.STRIPE_H,
                           theme.RAIL_W - 1, theme.SCREEN_H - 1], fill=theme.BG)
            self._render_rail(draw, image)
            dirty_regions.append((0, theme.STRIPE_H, theme.RAIL_W,
                                 theme.SCREEN_H - theme.STRIPE_H))

        return dirty_regions if dirty_regions else None

    async def render_loop(self):
        interval = 1.0
        while True:
            now = time.monotonic()
            if self._force_render:
                # Full render + full blit (touch events, screen switches, modals)
                try:
                    image = self._render_frame()
                    self.fb.blit(image)
                    self._last_render = now
                    self._force_render = False
                except Exception as e:
                    log.error("Render error: %s", e, exc_info=True)
                await asyncio.sleep(0.05)
            elif self.state.last_update > self._last_render:
                # Incremental render — only changed regions
                try:
                    result = self._render_incremental()
                    if result is not None:
                        # Blit only dirty regions
                        for rx, ry, rw, rh in result:
                            region = self._canvas.crop((rx, ry, rx + rw, ry + rh))
                            self.fb.blit_region(region, rx, ry)
                    self._last_render = now
                except Exception as e:
                    log.error("Render error: %s", e, exc_info=True)
                await asyncio.sleep(interval)
            else:
                await asyncio.sleep(interval)

    async def touch_loop(self):
        while True:
            try:
                if self.touch is None:
                    self.touch = TouchHandler(
                        self.config.touch_device,
                        self.config.screen_width,
                        self.config.screen_height,
                    )
                    self.touch.open()
                    log.info("Touch device opened: %s", self.config.touch_device)
                await self.touch.read_events(self._on_touch)
            except FileNotFoundError:
                log.warning("Touch device not found, retrying in 5s...")
            except Exception as e:
                log.error("Touch error: %s", e)
            self.touch = None
            await asyncio.sleep(5)

    async def run(self):
        try:
            self.fb = Framebuffer(self.config.fb_device)
            log.info("Framebuffer: %dx%d %dbpp stride=%d",
                     self.fb.width, self.fb.height, self.fb.bpp, self.fb.stride)
        except Exception as e:
            log.error("Failed to open framebuffer: %s", e)
            sys.exit(1)

        self._init_screens()
        self._force_render = True

        try:
            image = self._render_frame()
            self.fb.blit(image)
            self._force_render = False
            log.info("Initial frame rendered")
        except Exception as e:
            log.error("Initial render failed: %s", e)

        log.info("Starting QlipperSqreen (Moonraker: %s:%d, mode: %s)",
                 self.config.moonraker_host, self.config.moonraker_port,
                 self.config.klipper_mode)

        try:
            await asyncio.gather(
                self.moonraker.connect_loop(self.config.reconnect_interval),
                self.touch_loop(),
                self.render_loop(),
            )
        except KeyboardInterrupt:
            pass
        finally:
            if self.fb:
                self.fb.clear()
                self.fb.close()
            if self.touch:
                self.touch.close()


def main():
    config_path = sys.argv[1] if len(sys.argv) > 1 else "/etc/fbscreen.conf"
    config = Config.load(config_path)
    app = App(config)
    asyncio.run(app.run())


if __name__ == "__main__":
    main()

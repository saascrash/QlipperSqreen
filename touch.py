import asyncio
import logging
import evdev
from evdev import ecodes

log = logging.getLogger("touch")


class TouchHandler:
    def __init__(self, device_path="/dev/input/event0", screen_w=480, screen_h=272):
        self.device_path = device_path
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.device = None
        self._touch_x = 0
        self._touch_y = 0
        self._raw_x = 0
        self._raw_y = 0
        self._touching = False
        self._pending_down = False  # Fire "down" on next SYN after coords are ready

    def open(self):
        self.device = evdev.InputDevice(self.device_path)
        # Grab exclusive access so OEM client can't steal events
        self.device.grab()
        # Get touch coordinate ranges
        abs_x = self.device.absinfo(ecodes.ABS_MT_POSITION_X)
        abs_y = self.device.absinfo(ecodes.ABS_MT_POSITION_Y)
        if abs_x is None:
            abs_x = self.device.absinfo(ecodes.ABS_X)
        if abs_y is None:
            abs_y = self.device.absinfo(ecodes.ABS_Y)
        self.x_min = abs_x.min
        self.x_max = abs_x.max
        self.y_min = abs_y.min
        self.y_max = abs_y.max
        # Goodix panels often report inflated absinfo ranges.
        if self.x_max > self.screen_w * 1.2:
            self._phys_x = self.screen_w
        else:
            self._phys_x = self.x_max - self.x_min
        if self.y_max > self.screen_h * 1.2:
            self._phys_y = self.screen_h
        else:
            self._phys_y = self.y_max - self.y_min
        log.info("Touch range: X %d-%d, Y %d-%d, phys=%dx%d → %dx%d screen",
                 self.x_min, self.x_max, self.y_min, self.y_max,
                 self._phys_x, self._phys_y,
                 self.screen_w, self.screen_h)

    def _map_x(self, raw):
        return max(0, min(self.screen_w - 1, int(raw * self.screen_w / self._phys_x)))

    def _map_y(self, raw):
        return max(0, min(self.screen_h - 1, int(raw * self.screen_h / self._phys_y)))

    async def read_events(self, callback):
        """Read touch events and call callback(event_type, x, y).
        event_type: 'down', 'up'

        Goodix panels send events in this order per SYN frame:
          ABS_MT_TRACKING_ID (down/up) → X → Y → BTN_TOUCH → SYN_REPORT
        We defer "down"/"up" until SYN_REPORT so coordinates are current.
        """
        if self.device is None:
            self.open()

        pending_up = False

        try:
            async for event in self.device.async_read_loop():
                if event.type == ecodes.EV_ABS:
                    if event.code in (ecodes.ABS_MT_POSITION_X, ecodes.ABS_X):
                        self._raw_x = event.value
                        self._touch_x = self._map_x(event.value)
                    elif event.code in (ecodes.ABS_MT_POSITION_Y, ecodes.ABS_Y):
                        self._raw_y = event.value
                        self._touch_y = self._map_y(event.value)
                    elif event.code == ecodes.ABS_MT_TRACKING_ID:
                        if event.value >= 0:
                            self._pending_down = True
                            pending_up = False
                        elif event.value == -1:
                            pending_up = True
                            self._pending_down = False

                elif event.type == ecodes.EV_KEY:
                    if event.code == ecodes.BTN_TOUCH:
                        if not self._touching and not self._pending_down and event.value == 1:
                            self._pending_down = True
                            pending_up = False
                        elif self._touching and not pending_up and event.value == 0:
                            pending_up = True
                            self._pending_down = False

                elif event.type == ecodes.EV_SYN and event.code == ecodes.SYN_REPORT:
                    if self._pending_down and not self._touching:
                        self._touching = True
                        self._pending_down = False
                        await callback("down", self._touch_x, self._touch_y)
                    elif pending_up and self._touching:
                        self._touching = False
                        pending_up = False
                        await callback("up", self._touch_x, self._touch_y)

        except (OSError, IOError):
            pass  # Device disconnected

    def close(self):
        if self.device:
            try:
                self.device.ungrab()
            except (OSError, IOError):
                pass
            self.device.close()

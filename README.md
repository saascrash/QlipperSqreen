# QlipperSqreen

A framebuffer touchscreen dashboard for Qidi 3D printers running Klipper + Moonraker. Replaces the OEM display client with a full-featured printer control UI rendered directly to `/dev/fb0`.

Built for the **480x272 resistive/capacitive touchscreen** on Qidi Q2 (and similar) AP boards.

<!-- Add a screenshot: capture the framebuffer with `cat /dev/fb0 > /tmp/fb.raw` then convert -->
<!-- ![Dashboard](docs/screenshot-dashboard.png) -->

## Design

QlipperSqreen uses a **vertical nav rail + status stripe** layout optimized for small screens:

```
+--+---[Status Stripe 16px]--------+
|  |                               |
|44|     436 x 256 content         |
|px|                               |
|  |  19 full-featured screens     |
|N |  with 3D beveled controls     |
|A |                               |
|V |  Windows Mobile 6.1 style     |
|  |                               |
+--+-------------------------------+
```

- **Nav Rail** (44px left) — 5 icon buttons, context-sensitive (idle vs printing mode)
- **Status Stripe** (16px top) — Blue gradient title bar with connection status, printer state, temps
- **Content Area** (436x256) — 21% more space than a traditional header+footer layout
- **Gestures** — Swipe from left edge to go back

The visual theme draws from **Windows Mobile 6.1**: blue gradient title bars, silver-gray 3D beveled buttons with white highlight/gray shadow, sunken input fields, and segmented blue progress bars.

## Features

### Screens (19 total)

| Screen | Description |
|--------|-------------|
| **Dashboard** | Temps with sparkline graph, print progress, speed/flow/fan/PA, position, homed axes, mesh profile, velocity/accel limits, input shaper, Z-offset, filament used |
| **Temperature** | 3-column readouts with full-width graph, preset buttons per heater, preheat profiles (PLA/PETG/ABS) |
| **Movement** | 48px D-pad for XY, Z column, HOME ALL/X/Y/Z buttons, motors off, step sizes (0.1-100mm), homed axes indicator, movement disabled when unhomed |
| **File Browser** | Paginated file list from `/gcodes`, tap to print with confirmation modal |
| **Print Control** | Pause/resume/cancel, speed/flow +/- adjustment |
| **Fine Tune** | Z offset (+/-0.01/0.05), speed %, flow %, fan slider, pressure advance — all live during print |
| **Extrude** | Manual extrude/retract, configurable amounts (5-100mm) and speeds (1-25mm/s), load/unload filament |
| **Fan Control** | Part cooling presets (0/25/50/75/100%), all fan objects auto-discovered, chamber heater control |
| **Console** | Full QWERTY + digits + symbols keyboard, G-code command history, auto-scrolling output |
| **Macros** | Auto-discovered Klipper macros as a button grid |
| **Bed Mesh** | Heat-mapped visualization of probed mesh data with min/max/range |
| **Bed Level** | Screw tilt adjustment with live CW/CCW results |
| **System** | Restart Klipper/firmware, reboot/shutdown host, emergency stop with confirmation |
| **Settings** | Current config display, version info |
| **Limits** | Velocity, acceleration, square corner velocity spinners |
| **Input Shaper** | Frequency spinners and type selection per axis |
| **Retraction** | Firmware retraction length, speed, extra length, unretract speed |
| **Exclude Objects** | Skip objects during multi-part prints |
| **Main Menu** | 4x3 icon grid with pagination for all screens |

### Smart Behaviors

- **Feature detection** — Screens auto-show/hide based on Klipper config (bed mesh, input shaper, firmware retraction, exclude objects, chamber heater, filament sensor, etc.)
- **Context-sensitive nav** — Rail tabs switch between idle (Dash/Temps/Move/Files/Menu) and printing (Dash/Tune/Console/Files/Menu) modes
- **Auto-switch** — Dashboard appears automatically when a print starts
- **Safe homing** — HOME ALL sends `G28 X Y` then `G28 Z` (XY first, Z second)
- **Movement safety** — XY/Z jog buttons disabled when relevant axes aren't homed
- **Preheat profiles** — Configurable in `/etc/fbscreen.conf`
- **Boot splash** — Windows Mobile styled splash replaces OEM logo on startup

## Requirements

- Qidi Q2 AP board (or similar ARM board with `/dev/fb0` framebuffer)
- Python 3.9+
- Pillow >= 10.0
- python3-evdev
- websockets
- Klipper + Moonraker (stock Qidi or mainline)

## Installation

### Quick Install (on the AP board)

```bash
git clone https://github.com/TODO/QlipperSqreen /tmp/QlipperSqreen
cd /tmp/QlipperSqreen
bash install.sh
```

The installer will:
1. Ask your Klipper mode (stock Qidi or mainline)
2. Ask your setup (AP-only or RPi+AP)
3. Detect framebuffer and touch device
4. Install Python dependencies
5. Disable the OEM display client
6. Install and start the systemd service

### Remote Deploy (from dev machine)

```bash
bash deploy.sh mks@<ap-board-ip>
```

Default: `mks@192.168.50.135` with password `makerbase`.

## Configuration

Config file: `/etc/fbscreen.conf`

```ini
[moonraker]
host = 192.168.50.203
port = 7125

[display]
fb_device = /dev/fb0
touch_device = /dev/input/event0
max_fps = 10

[printer]
name = QIDI Q2
klipper_mode = mainline

[preheat PLA]
extruder = 200
bed = 60

[preheat PETG]
extruder = 235
bed = 80

[preheat ABS]
extruder = 240
bed = 100
chamber = 50
```

## Uninstall

```bash
bash uninstall.sh
```

Stops all services, removes files, and re-enables the Qidi OEM display client. Reboot to restore stock UI.

## Service Commands

```bash
sudo systemctl status fbscreen      # Check status
sudo journalctl -u fbscreen -f      # Follow logs
sudo systemctl restart fbscreen     # Restart
sudo nano /etc/fbscreen.conf        # Edit config
```

## Architecture

```
fbscreen.py          Main app: async event loop, render pipeline, gesture detection
moonraker.py         WebSocket JSON-RPC client, feature detection, state subscriptions
framebuffer.py       Direct /dev/fb0 mmap with DRM plane switching (FBIOPAN_DISPLAY)
touch.py             Goodix-compatible evdev handler with SYN_REPORT deferred callbacks
state.py             Centralized PrinterState dataclass (~40 fields, ring buffers)
config.py            INI config parser with defaults
icons.py             Pillow-primitive vector icons (no image files)
splash_render.py     Boot splash generator (raw BGRA output)

ui/
  theme.py           Colors, fonts, layout constants (WinMo 6.1 palette)
  draw_helpers.py    3D beveled cards, sunken fields, title bars, progress bars
  screen.py          Base Screen class with widget lifecycle
  nav.py             NavRail (left sidebar) + StatusStripe (top title bar)
  widget.py          Base Widget with hit-testing
  button.py          3D beveled button with pressed state
  label.py           Text label with alignment
  progress_bar.py    Segmented blue progress bar
  slider.py          Track + knob with sunken track
  toggle.py          On/Off switch
  numeric_spinner.py [-] value [+] with sunken display
  scroll_list.py     Touch-scrollable list with 3D scrollbar
  mini_graph.py      Line chart with grid lines
  circular_progress.py  Ring progress indicator
  modal.py           Dialog overlay with blue title bar
  keyboard.py        Full QWERTY + digits + symbols, numeric keypad

screens/             19 screen classes (dashboard, temperature, move, etc.)
```

## Performance

- **~5% CPU** idle on ARM Cortex-A53 (dirty-region rendering, see below)
- **~31 MB RAM** (Python + Pillow image buffers)
- Single async event loop (no threads)

### Dirty Region Rendering

QlipperSqreen uses a three-zone dirty region system to minimize CPU usage:

1. **State fingerprinting** — Each render cycle computes a fingerprint tuple from key state fields (temps rounded to whole degrees, progress to 2 decimals, duration bucketed to 5-second intervals). If the fingerprint hasn't changed since the last render, the frame is skipped entirely.

2. **Zone-based caching** — The screen is split into three independently cached zones:
   - **Status stripe** (16px top) — Cached as a PIL image, only redrawn when connection state, printer state, or temperatures change by ≥1°
   - **Nav rail** (44px left) — Cached as a PIL image, only redrawn when the active tab or tab set changes
   - **Content area** (436x256) — Only redrawn when the state fingerprint changes or the active screen switches

3. **Partial framebuffer blit** — When only one zone is dirty, only that rectangle is written to `/dev/fb0` via `blit_region()` (row-by-row mmap writes), avoiding the cost of blitting all 480x272x4 = 522 KB per frame.

Touch events bypass fingerprinting and trigger an immediate full render + full blit for responsive feedback.

**Result**: Idle CPU dropped from ~12% (full redraw every 100ms) to ~5% (skip most frames, partial blit when needed).

## License

This work is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

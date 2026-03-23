# QlipperSqreen

### A KlipperScreen alternative for tiny framebuffer displays

---

**QlipperSqreen** is a full-featured 3D printer dashboard that runs directly on small framebuffer displays (480x272 and similar) found on Qidi Q2 and other budget printer boards. It replaces the OEM touchscreen client with a proper Klipper + Moonraker control interface.

No X11. No Wayland. No KDE/GTK. Just Python, Pillow, and `/dev/fb0`.

---

## Why QlipperSqreen?

KlipperScreen requires X11/Wayland and a GPU-capable display — impossible on the tiny AP boards in budget printers like the Qidi Q2. These boards have a raw framebuffer (`/dev/fb0`) and a Goodix touch panel, nothing more.

QlipperSqreen fills this gap:

| | KlipperScreen | QlipperSqreen |
|---|---|---|
| Display | HDMI/DSI + X11 | `/dev/fb0` framebuffer |
| Resolution | 800x480+ | 480x272 (or any) |
| GPU required | Yes | No |
| RAM usage | ~150 MB | ~30 MB |
| CPU usage | ~15-25% | ~10% |
| Touch | libinput | Raw evdev |
| Dependencies | GTK, Cairo, X11 | Pillow, evdev |
| Screens | 15+ | 19 |

---

## What It Looks Like

The UI uses a **Windows Mobile 6.1** inspired theme: blue gradient title bars, silver 3D-beveled buttons, sunken input fields, and segmented progress bars. It's retro, distinctive, and highly readable on small displays.

### Layout

```
+--+--[Blue Title Bar]-------------+
|  |                               |
|  | Dashboard with temps, graph,  |
|B | print progress, position,     |
|L | limits, shaper info, Z-offset |
|U |                               |
|E | All 19 screens accessible     |
|  | via icon rail or menu grid    |
|  |                               |
+--+-------------------------------+
```

The vertical nav rail on the left maximizes the scarce vertical space (272px), giving **21% more content area** than a traditional top-header + bottom-navbar layout.

---

## Screens

### Dashboard
The information-dense home screen shows everything at a glance:
- Extruder, bed, chamber temperatures with color-coded status
- Temperature sparkline graph (last 2 minutes)
- Print file, progress bar, elapsed time, ETA
- Layer count, Z height
- Speed, flow, fan, pressure advance
- XYZ position with homed axes status
- Active bed mesh profile
- Velocity/acceleration limits
- Input shaper frequencies
- Z-offset, filament used

### Temperature
Three-column heater readouts with a full-width temperature graph. Preset buttons per heater and configurable preheat profiles.

### Movement
48px D-pad for XY jogging, Z column, home buttons (ALL/X/Y/Z), motors off. Movement buttons are **disabled when axes aren't homed** — green position text indicates homed axes. HOME ALL safely homes XY first, then Z.

### File Browser
Paginated file list sorted by date. Tap a file to see a print confirmation dialog.

### Console
Full keyboard with **QWERTY + digit row + symbol toggle** (SYM button switches to `!@#$%^&*()` etc.). Auto-scrolling output, command repeat.

### And 14 more...
Fine Tune, Extrude, Fan Control, Macros, Bed Mesh, Bed Level, System, Settings, Limits, Input Shaper, Retraction, Exclude Objects, Print Control, Main Menu.

---

## Smart Features

- **Feature auto-detection**: Screens appear/hide based on your Klipper config. No bed mesh module? No mesh screen. No firmware retraction? No retraction screen.
- **Context-sensitive navigation**: Nav rail tabs change between idle and printing modes.
- **Auto-switch to dashboard**: When a print starts, the screen jumps to the dashboard automatically.
- **Safe homing**: HOME ALL does `G28 X Y` then `G28 Z` separately — XY first to avoid Z crashes.
- **Movement safety**: Jog buttons disabled until the relevant axes are homed.
- **Goodix touch compatibility**: Handles the quirky event ordering (tracking ID before coordinates) with deferred SYN_REPORT callbacks.
- **Boot splash**: Custom splash screen replaces the OEM logo immediately on boot.

---

## Installation

### On the printer's AP board:

```bash
git clone https://github.com/TODO/QlipperSqreen /tmp/QlipperSqreen
cd /tmp/QlipperSqreen
bash install.sh
```

The interactive installer handles everything: dependency installation, OEM client disabling, service setup, and configuration.

### From a dev machine:

```bash
bash deploy.sh mks@192.168.50.135
```

---

## Configuration

Edit `/etc/fbscreen.conf`:

```ini
[moonraker]
host = 192.168.50.203
port = 7125

[preheat PLA]
extruder = 200
bed = 60

[preheat ABS]
extruder = 240
bed = 100
chamber = 50
```

---

## Technical Details

- **Rendering**: PIL/Pillow draws to an RGBA canvas, blitted to `/dev/fb0` via mmap
- **Touch**: Raw evdev with Goodix quirk handling, gesture detection (swipe-back)
- **Networking**: Async WebSocket to Moonraker (JSON-RPC 2.0), auto-reconnect
- **No external assets**: All icons drawn with Pillow primitives, no image files needed
- **Single file deployment**: rsync the directory, restart the service

### Dirty Region Rendering

Most framebuffer UIs redraw the entire screen every frame. QlipperSqreen is smarter:

| Technique | How it works | Impact |
|-----------|-------------|--------|
| **State fingerprinting** | Hash key state fields (temps rounded to whole degrees, duration bucketed to 5s). Skip frame entirely if nothing changed. | Eliminates ~70% of idle renders |
| **Zone caching** | Screen split into 3 zones (stripe / rail / content). Each cached as a PIL image, only redrawn when its inputs change. | Cuts per-frame PIL draw calls by 2/3 |
| **Partial blit** | Only dirty zones are written to `/dev/fb0` via row-by-row mmap. A stripe-only update writes 7.7 KB instead of 522 KB. | Reduces memory bandwidth |

**Result**: ~5% CPU idle on ARM Cortex-A53 (down from ~12% with naive full-frame rendering). Touch events still get immediate full renders for responsive feedback.

---

## Compatibility

Tested on:
- **Qidi Q2** (RK3328 AP board, 480x272 IPS, Goodix capacitive touch)

Should work on any Linux board with:
- `/dev/fb0` framebuffer (any resolution)
- evdev touch input
- Python 3.9+ with Pillow
- Network access to Moonraker

---

## Contributing

Issues and PRs welcome. The codebase is straightforward Python with no build step — edit, rsync, restart.

## License

This work is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

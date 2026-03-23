"""Industrial-refined icons drawn with Pillow primitives.
Each function draws an icon centered at (cx, cy) within a bounding box of `size` pixels.
Style: outline + fill dual-layer, 2px stroke weight, detail elements for richness.
"""

import math


def draw_home(draw, cx, cy, size, color):
    s = size // 2
    # Roof outline triangle
    draw.polygon([(cx, cy - s), (cx - s, cy - 1), (cx + s, cy - 1)], outline=color)
    draw.line([(cx, cy - s), (cx - s, cy - 1)], fill=color, width=2)
    draw.line([(cx, cy - s), (cx + s, cy - 1)], fill=color, width=2)
    # House body outline
    b = s * 2 // 3
    draw.rectangle([cx - b, cy - 1, cx + b, cy + s], outline=color, width=2)
    # Door (filled)
    dw = b // 3
    draw.rectangle([cx - dw, cy + s // 3, cx + dw, cy + s - 1], fill=color)


def draw_thermometer(draw, cx, cy, size, color):
    s = size // 2
    w = max(2, size // 6)
    # Stem outline
    draw.rectangle([cx - w, cy - s, cx + w, cy + s // 4], outline=color, width=2)
    # Mercury fill (inner)
    draw.rectangle([cx - w + 2, cy - s // 3, cx + w - 2, cy + s // 4], fill=color)
    # Bulb outline
    r = w + 3
    draw.ellipse([cx - r, cy + s // 4 - r, cx + r, cy + s // 4 + r], outline=color, width=2)
    # Bulb fill
    draw.ellipse([cx - r + 2, cy + s // 4 - r + 2, cx + r - 2, cy + s // 4 + r - 2], fill=color)
    # Tick marks on left side
    for dy in [-s + 3, -s // 2, -s // 6]:
        draw.line([(cx - w - 3, cy + dy), (cx - w, cy + dy)], fill=color, width=1)


def draw_move(draw, cx, cy, size, color):
    s = size // 2
    a = size // 4
    # Cross outline
    draw.rectangle([cx - 2, cy - s, cx + 2, cy + s], outline=color, width=1)
    draw.rectangle([cx - s, cy - 2, cx + s, cy + 2], outline=color, width=1)
    # Filled arrowheads
    for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
        tx, ty = cx + dx * s, cy + dy * s
        draw.polygon([
            (tx, ty),
            (tx - dy * a, ty + dx * a),
            (tx + dy * a, ty - dx * a),
        ], fill=color)
    # Center dot
    draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=color)


def draw_extrude(draw, cx, cy, size, color):
    s = size // 2
    # Nozzle trapezoid outline
    nozzle = [
        (cx - s // 2, cy - s),
        (cx + s // 2, cy - s),
        (cx + 3, cy + s // 4),
        (cx - 3, cy + s // 4),
    ]
    draw.polygon(nozzle, outline=color)
    draw.line([nozzle[0], nozzle[1]], fill=color, width=2)
    draw.line([nozzle[1], nozzle[2]], fill=color, width=2)
    draw.line([nozzle[3], nozzle[0]], fill=color, width=2)
    # Inner detail lines
    for dy in [-s + s // 4, -s // 4]:
        lx = s // 2 - abs(dy + s // 3) // 2
        draw.line([(cx - lx + 2, cy + dy), (cx + lx - 2, cy + dy)], fill=color, width=1)
    # Filament drop
    draw.ellipse([cx - 3, cy + s // 3, cx + 3, cy + s], fill=color)


def draw_file(draw, cx, cy, size, color):
    s = size // 2
    w = s * 2 // 3
    f = w // 2
    # Page outline
    page = [
        (cx - w, cy - s),
        (cx + w - f, cy - s),
        (cx + w, cy - s + f),
        (cx + w, cy + s),
        (cx - w, cy + s),
    ]
    draw.polygon(page, outline=color)
    draw.line([page[0], page[1]], fill=color, width=2)
    draw.line([page[2], page[3]], fill=color, width=2)
    draw.line([page[3], page[4]], fill=color, width=2)
    draw.line([page[4], page[0]], fill=color, width=2)
    # Corner fold
    draw.line([(cx + w - f, cy - s), (cx + w - f, cy - s + f)], fill=color, width=1)
    draw.line([(cx + w - f, cy - s + f), (cx + w, cy - s + f)], fill=color, width=1)
    # Text lines
    for dy in [0, s // 3, 2 * s // 3]:
        lw = w - 4 if dy == 0 else w - 2
        draw.line([(cx - w + 4, cy - s // 3 + dy), (cx - w + 4 + lw, cy - s // 3 + dy)],
                  fill=color, width=1)


def draw_tune(draw, cx, cy, size, color):
    s = size // 2
    # Three slider tracks with outlined knobs
    knob_positions = [-s // 3, s // 3, 0]
    for i, (dy, kx) in enumerate(zip([-s + 3, 0, s - 3], knob_positions)):
        # Track line
        draw.line([(cx - s, cy + dy), (cx + s, cy + dy)], fill=color, width=1)
        # Knob outline (square)
        draw.rectangle([cx + kx - 4, cy + dy - 4, cx + kx + 4, cy + dy + 4],
                        outline=color, width=2)
        # Knob center dot
        draw.rectangle([cx + kx - 1, cy + dy - 1, cx + kx + 1, cy + dy + 1], fill=color)


def draw_console(draw, cx, cy, size, color):
    s = size // 2
    # Terminal box outline
    draw.rectangle([cx - s, cy - s, cx + s, cy + s], outline=color, width=2)
    # Top bar line
    draw.line([(cx - s, cy - s + 5), (cx + s, cy - s + 5)], fill=color, width=1)
    # Prompt ">_"
    f = cy - s + 8
    draw.line([(cx - s + 4, f + 2), (cx - s + 8, f + 5)], fill=color, width=2)
    draw.line([(cx - s + 4, f + 8), (cx - s + 8, f + 5)], fill=color, width=2)
    # Cursor line
    draw.line([(cx - s + 11, f + 8), (cx - s + 17, f + 8)], fill=color, width=1)


def draw_menu(draw, cx, cy, size, color):
    s = size // 2
    # Three bars with rounded ends (thick lines)
    for dy in [-s + 3, 0, s - 3]:
        draw.line([(cx - s + 2, cy + dy), (cx + s - 2, cy + dy)], fill=color, width=3)
        # End caps
        draw.ellipse([cx - s + 1, cy + dy - 1, cx - s + 3, cy + dy + 1], fill=color)
        draw.ellipse([cx + s - 3, cy + dy - 1, cx + s - 1, cy + dy + 1], fill=color)


def draw_gear(draw, cx, cy, size, color):
    s = size // 2
    r = s * 2 // 3
    # Outer circle outline
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=2)
    # Inner circle outline
    inner = r // 2
    draw.ellipse([cx - inner, cy - inner, cx + inner, cy + inner], outline=color, width=2)
    # 6 tooth stubs at regular angles
    for angle in range(0, 360, 60):
        rad = math.radians(angle)
        ix = cx + int(r * math.cos(rad))
        iy = cy + int(r * math.sin(rad))
        ox = cx + int((r + 3) * math.cos(rad))
        oy = cy + int((r + 3) * math.sin(rad))
        draw.line([(ix, iy), (ox, oy)], fill=color, width=3)


def draw_fan(draw, cx, cy, size, color):
    s = size // 2
    # Three blade arcs
    for start_angle in [30, 150, 270]:
        draw.arc([cx - s, cy - s, cx + s, cy + s], start_angle, start_angle + 60,
                 fill=color, width=3)
    # Center hub
    r = 4
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=2)
    draw.ellipse([cx - 1, cy - 1, cx + 1, cy + 1], fill=color)


def draw_mesh(draw, cx, cy, size, color):
    s = size // 2
    # Outer border (thicker)
    draw.rectangle([cx - s, cy - s, cx + s, cy + s], outline=color, width=2)
    # Inner grid (thinner)
    for i in range(1, 3):
        t = -s + i * (2 * s // 3)
        draw.line([(cx - s + 1, cy + t), (cx + s - 1, cy + t)], fill=color, width=1)
        draw.line([(cx + t, cy - s + 1), (cx + t, cy + s - 1)], fill=color, width=1)
    # Corner dots
    for dx in [-s + 1, s - 1]:
        for dy in [-s + 1, s - 1]:
            draw.ellipse([cx + dx - 1, cy + dy - 1, cx + dx + 1, cy + dy + 1], fill=color)


def draw_system(draw, cx, cy, size, color):
    s = size // 2
    # Outer circle outline
    draw.arc([cx - s, cy - s, cx + s, cy + s], 0, 360, fill=color, width=1)
    # Power arc (gap at top)
    draw.arc([cx - s + 2, cy - s + 2, cx + s - 2, cy + s - 2], 220, 320,
             fill=color, width=2)
    # Vertical line
    draw.line([(cx, cy - s + 1), (cx, cy)], fill=color, width=2)


def draw_level(draw, cx, cy, size, color):
    s = size // 2
    # Bed plate (thick outline)
    draw.rectangle([cx - s, cy + 1, cx + s, cy + 5], outline=color, width=2)
    # Support legs
    for dx in [-s + 4, s - 4]:
        draw.rectangle([cx + dx - 1, cy - s // 2, cx + dx + 1, cy + 1], fill=color)
    # Screw circles at corners
    for dx in [-s + 4, s - 4]:
        draw.ellipse([cx + dx - 3, cy - s // 2 - 3, cx + dx + 3, cy - s // 2 + 3],
                     outline=color, width=1)
    # Arrow indicators (up arrows above screws)
    for dx in [-s + 4, s - 4]:
        draw.polygon([
            (cx + dx, cy - s + 2),
            (cx + dx - 3, cy - s + 6),
            (cx + dx + 3, cy - s + 6),
        ], fill=color)


def draw_limits(draw, cx, cy, size, color):
    s = size // 2
    # Speedometer arc
    draw.arc([cx - s, cy - s, cx + s, cy + s], 200, 340, fill=color, width=2)
    # Tick marks at 3 positions
    for angle in [210, 270, 330]:
        rad = math.radians(angle)
        ix = cx + int((s - 4) * math.cos(rad))
        iy = cy + int((s - 4) * math.sin(rad))
        ox = cx + int(s * math.cos(rad))
        oy = cy + int(s * math.sin(rad))
        draw.line([(ix, iy), (ox, oy)], fill=color, width=1)
    # Needle
    needle_angle = math.radians(300)
    nx = cx + int((s - 6) * math.cos(needle_angle))
    ny = cy + int((s - 6) * math.sin(needle_angle))
    draw.line([(cx, cy), (nx, ny)], fill=color, width=2)
    # Pivot dot
    draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=color)


def draw_shaper(draw, cx, cy, size, color):
    s = size // 2
    # Horizontal axis line
    draw.line([(cx - s, cy), (cx + s, cy)], fill=color, width=1)
    # Sine wave (2px)
    pts = []
    for i in range(0, 2 * s + 1, 2):
        x = cx - s + i
        y = cy + int(s * 0.6 * math.sin(i * math.pi * 2 / (2 * s)))
        pts.append((x, y))
    if len(pts) > 1:
        draw.line(pts, fill=color, width=2)


def draw_retract(draw, cx, cy, size, color):
    s = size // 2
    a = size // 4
    # Arrow head (outline style)
    arrow = [(cx, cy - s), (cx - a, cy), (cx + a, cy)]
    draw.polygon(arrow, outline=color)
    draw.line([arrow[0], arrow[1]], fill=color, width=2)
    draw.line([arrow[0], arrow[2]], fill=color, width=2)
    # Shaft (outline rect)
    draw.rectangle([cx - 2, cy, cx + 2, cy + s], outline=color, width=1)
    draw.rectangle([cx - 1, cy + 1, cx + 1, cy + s - 1], fill=color)


def draw_back(draw, cx, cy, size, color):
    s = size // 2
    a = size // 3
    # Arrow head
    draw.polygon([(cx - s, cy), (cx - s + a, cy - a), (cx - s + a, cy + a)], fill=color)
    # Shaft
    draw.line([(cx - s + a, cy), (cx + s // 2, cy)], fill=color, width=3)


def draw_more(draw, cx, cy, size, color):
    s = size // 4
    # Three outlined squares (industrial look)
    for dx in [-s, 0, s]:
        r = 3
        draw.rectangle([cx + dx - r, cy - r, cx + dx + r, cy + r], outline=color, width=1)
        draw.rectangle([cx + dx - 1, cy - 1, cx + dx + 1, cy + 1], fill=color)


# Icon lookup by name
ICONS = {
    "home": draw_home,
    "thermometer": draw_thermometer,
    "move": draw_move,
    "extrude": draw_extrude,
    "file": draw_file,
    "tune": draw_tune,
    "console": draw_console,
    "menu": draw_menu,
    "gear": draw_gear,
    "fan": draw_fan,
    "mesh": draw_mesh,
    "system": draw_system,
    "level": draw_level,
    "limits": draw_limits,
    "shaper": draw_shaper,
    "retract": draw_retract,
    "back": draw_back,
    "more": draw_more,
}

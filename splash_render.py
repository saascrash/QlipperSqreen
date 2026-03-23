#!/usr/bin/env python3
"""Generate a raw BGRA splash image — Windows Mobile 6.1 style."""

import sys
from PIL import Image, ImageDraw, ImageFont

WIDTH = 480
HEIGHT = 272

BG = (240, 240, 236, 255)
TITLE_BG = (0, 48, 140, 255)
TITLE_BG_LIGHT = (24, 108, 206, 255)
TEXT = (0, 0, 0, 255)
TEXT_DIM = (96, 96, 96, 255)
BLUE = (0, 102, 204, 255)
PANEL = (212, 208, 200, 255)
EDGE_LIGHT = (255, 255, 255, 255)
EDGE_DARK = (128, 128, 128, 255)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def lerp(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def render_splash():
    image = Image.new("RGBA", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)

    cx, cy = WIDTH // 2, HEIGHT // 2

    # 3D raised panel
    pw, ph = 280, 100
    px, py = cx - pw // 2, cy - ph // 2
    draw.rectangle([px, py, px + pw - 1, py + ph - 1], fill=PANEL)
    draw.line([(px, py), (px + pw - 2, py)], fill=EDGE_LIGHT)
    draw.line([(px, py), (px, py + ph - 2)], fill=EDGE_LIGHT)
    draw.line([(px + pw - 1, py), (px + pw - 1, py + ph - 1)], fill=EDGE_DARK)
    draw.line([(px, py + ph - 1), (px + pw - 1, py + ph - 1)], fill=EDGE_DARK)

    # Blue title bar gradient
    bar_h = 20
    steps = 8
    strip_w = pw // steps
    for i in range(steps):
        t = i / max(1, steps - 1)
        color = lerp(TITLE_BG, TITLE_BG_LIGHT, t)
        sx = px + 2 + i * strip_w
        sw = strip_w if i < steps - 1 else (px + pw - 2 - sx)
        draw.rectangle([sx, py + 2, sx + sw - 1, py + 2 + bar_h - 1], fill=color)

    # Title text
    try:
        title_font = ImageFont.truetype(FONT_BOLD_PATH, 12)
    except Exception:
        title_font = ImageFont.load_default()
    draw.text((px + 6, py + 5), "QIDI Q2", fill=(255, 255, 255, 255), font=title_font)

    # Main text
    try:
        main_font = ImageFont.truetype(FONT_BOLD_PATH, 22)
    except Exception:
        main_font = ImageFont.load_default()
    title = "Starting..."
    bb = main_font.getbbox(title)
    tw = bb[2] - bb[0]
    draw.text((cx - tw // 2, cy - 6), title, fill=TEXT, font=main_font)

    # Progress bar
    bar_x = px + 20
    bar_y = py + ph - 28
    bar_w = pw - 40
    bar_h2 = 14
    # Sunken track
    draw.rectangle([bar_x, bar_y, bar_x + bar_w - 1, bar_y + bar_h2 - 1], fill=(200, 197, 190, 255))
    draw.line([(bar_x, bar_y), (bar_x + bar_w - 2, bar_y)], fill=EDGE_DARK)
    draw.line([(bar_x, bar_y), (bar_x, bar_y + bar_h2 - 2)], fill=EDGE_DARK)
    draw.line([(bar_x + bar_w - 1, bar_y), (bar_x + bar_w - 1, bar_y + bar_h2 - 1)], fill=EDGE_LIGHT)
    draw.line([(bar_x, bar_y + bar_h2 - 1), (bar_x + bar_w - 1, bar_y + bar_h2 - 1)], fill=EDGE_LIGHT)
    # Blue segments
    seg_w = 6
    gap = 2
    fill_pct = 0.6
    end_x = bar_x + 2 + int((bar_w - 4) * fill_pct)
    sx = bar_x + 2
    while sx + seg_w <= end_x:
        draw.rectangle([sx, bar_y + 2, sx + seg_w - 1, bar_y + bar_h2 - 3], fill=BLUE)
        sx += seg_w + gap

    return image


def main():
    output = sys.argv[1] if len(sys.argv) > 1 else "splash.bgra"
    image = render_splash()
    data = image.tobytes("raw", "BGRA")
    expected = WIDTH * HEIGHT * 4
    assert len(data) == expected, f"Expected {expected} bytes, got {len(data)}"
    with open(output, "wb") as f:
        f.write(data)
    print(f"Splash image written to {output} ({len(data)} bytes)")


if __name__ == "__main__":
    main()

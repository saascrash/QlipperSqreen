"""Windows Mobile 6.1 style drawing primitives.

3D beveled controls, blue title bars, classic Windows look.
All functions use Pillow 8.1 compatible draw calls only.
"""

from ui import theme


def lerp_color(c1, c2, t):
    """Linear interpolation between two RGBA tuples."""
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def draw_card(draw, x, y, w, h, fill=None, border=False, border_color=None, raised=True):
    """Windows-style 3D beveled rectangle."""
    fill = fill or theme.PANEL
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=fill)
    if raised:
        # Classic Windows 3D bevel: white top/left, gray bottom/right
        draw.line([(x, y), (x + w - 2, y)], fill=theme.EDGE_LIGHT)
        draw.line([(x, y), (x, y + h - 2)], fill=theme.EDGE_LIGHT)
        draw.line([(x + w - 1, y), (x + w - 1, y + h - 1)], fill=theme.EDGE_DARK)
        draw.line([(x, y + h - 1), (x + w - 1, y + h - 1)], fill=theme.EDGE_DARK)
    elif border:
        draw.rectangle([x, y, x + w - 1, y + h - 1],
                        outline=border_color or theme.EDGE_DARK)


def draw_sunken(draw, x, y, w, h, fill=None):
    """Sunken/inset area — reversed 3D bevel."""
    fill = fill or theme.BG_DIM
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=fill)
    draw.line([(x, y), (x + w - 2, y)], fill=theme.EDGE_DARK)
    draw.line([(x, y), (x, y + h - 2)], fill=theme.EDGE_DARK)
    draw.line([(x + w - 1, y), (x + w - 1, y + h - 1)], fill=theme.EDGE_LIGHT)
    draw.line([(x, y + h - 1), (x + w - 1, y + h - 1)], fill=theme.EDGE_LIGHT)


def draw_rule(draw, x, y, w, color=None):
    """Classic Windows etched separator — dark line + light line below."""
    draw.line([(x, y), (x + w - 1, y)], fill=color or theme.EDGE_DARK)
    draw.line([(x, y + 1), (x + w - 1, y + 1)], fill=theme.EDGE_LIGHT)


def draw_title_bar(draw, x, y, w, h):
    """Windows Mobile blue gradient title bar."""
    steps = 8
    strip_w = max(1, w // steps)
    for i in range(steps):
        t = i / max(1, steps - 1)
        color = lerp_color(theme.TITLE_BG, theme.TITLE_BG_LIGHT, t)
        sx = x + i * strip_w
        sw = strip_w if i < steps - 1 else (x + w - sx)
        draw.rectangle([sx, y, sx + sw - 1, y + h - 1], fill=color)


def draw_bar(draw, x, y, w, h, progress, fg=None, bg=None, show_text=True):
    """Windows-style progress bar with segmented blue fill."""
    fg = fg or theme.PROGRESS_FG
    bg = bg or theme.PROGRESS_BG

    # Sunken track
    draw_sunken(draw, x, y, w, h, fill=bg)

    # Segmented fill (classic WinMo style — 2px segments with 1px gaps)
    fill_w = int((w - 4) * min(1.0, max(0.0, progress)))
    seg_w = 6
    gap = 2
    px = x + 2
    end = x + 2 + fill_w
    while px + seg_w <= end:
        draw.rectangle([px, y + 2, px + seg_w - 1, y + h - 3], fill=fg)
        px += seg_w + gap
    # Partial last segment
    if px < end:
        draw.rectangle([px, y + 2, end - 1, y + h - 3], fill=fg)

    if show_text and h >= 12:
        pct = f"{progress * 100:.0f}%"
        f = theme.font(theme.FONT_XS, bold=True)
        tw, th = theme.textsize_cached(draw, pct, theme.FONT_XS, True)
        tx = x + (w - tw) // 2
        ty = y + (h - th) // 2
        draw.text((tx, ty), pct, fill=theme.TEXT, font=f)


def draw_scanlines(draw, x, y, w, h):
    """No scanlines for Windows Mobile look."""
    pass


def draw_text_centered(draw, x, y, w, h, text, font, color, font_size=None, bold=False):
    """Center text in rectangle."""
    if font_size is not None:
        tw, th = theme.textsize_cached(draw, text, font_size, bold)
    else:
        bb = font.getbbox(text)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x + (w - tw) // 2
    ty = y + (h - th) // 2
    draw.text((tx, ty), text, fill=color, font=font)


# === Backward compatibility wrappers ===

def draw_chamfered_rect(draw, x, y, w, h, chamfer, fill, outline=None, outline_width=1):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=fill, outline=outline,
                    width=outline_width)


def draw_panel(draw, x, y, w, h, fill=None, highlight=True, inset=False):
    if inset:
        draw_sunken(draw, x, y, w, h, fill=fill)
    else:
        draw_card(draw, x, y, w, h, fill=fill, raised=highlight)


def draw_panel_chamfered(draw, x, y, w, h, chamfer, fill=None, highlight=True, inset=False):
    draw_panel(draw, x, y, w, h, fill=fill, highlight=highlight, inset=inset)


def draw_separator(draw, x, y, w, color=None):
    draw_rule(draw, x, y, w, color=color)


def draw_progress(draw, x, y, w, h, progress, fg=None, bg=None, chamfer=2):
    draw_bar(draw, x, y, w, h, progress, fg=fg, bg=bg, show_text=False)


def draw_gradient_h(draw, x, y, w, h, color_top, color_bottom, steps=4):
    """Horizontal gradient."""
    strip_h = max(1, h // steps)
    for i in range(steps):
        t = i / max(1, steps - 1)
        color = lerp_color(color_top, color_bottom, t)
        sy = y + i * strip_h
        sh = strip_h if i < steps - 1 else (y + h - sy)
        draw.rectangle([x, sy, x + w - 1, sy + sh - 1], fill=color)

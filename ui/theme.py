import os
from PIL import ImageFont

# === Windows Mobile 6.1 Palette ===

# Backgrounds - classic Windows silver/white
BG = (240, 240, 236, 255)            # Window background (light gray)
BG_DIM = (224, 223, 218, 255)        # Sunken/inset areas
PANEL = (236, 233, 225, 255)         # Button face / toolbar
PANEL_LIGHT = (250, 249, 245, 255)   # Elevated / hover
RAIL_BG = (70, 130, 200, 255)        # Nav rail — WinMo blue sidebar

# Primary: Windows blue
AMBER = (0, 102, 204, 255)           # Primary accent (WinMo blue)
AMBER_DIM = (100, 150, 200, 255)     # Inactive/dim blue
AMBER_BRIGHT = (0, 80, 180, 255)     # Active/pressed blue
AMBER_GLOW = (0, 102, 204, 40)       # Subtle blue glow

# Functional colors
HEAT_COLD = (100, 150, 200, 255)     # Cold — steel blue
HEAT_HEATING = (240, 160, 0, 255)    # Heating — orange
HEAT_AT_TARGET = (0, 160, 0, 255)    # At target — Windows green
HEAT_OVER = (220, 0, 0, 255)         # Over/error — red

STATE_READY = (0, 160, 0, 255)       # Green
STATE_PRINTING = (0, 102, 204, 255)  # Blue
STATE_PAUSED = (240, 160, 0, 255)    # Orange
STATE_ERROR = (220, 0, 0, 255)       # Red
STATE_OFFLINE = (128, 128, 128, 255) # Gray

# Text hierarchy
TEXT = (0, 0, 0, 255)                # Primary text (black)
TEXT_DIM = (96, 96, 96, 255)         # Secondary/labels (dark gray)
TEXT_DISABLED = (160, 160, 160, 255) # Disabled (light gray)
TEXT_MUTED = (160, 160, 160, 255)
TEXT_VALUE = (0, 51, 153, 255)       # Data values (dark blue)

# Backward compat aliases
ACCENT = AMBER
ACCENT_DIM = AMBER_DIM
ACCENT_BRIGHT = AMBER_BRIGHT
SECONDARY = (0, 128, 128, 255)      # Teal
SUCCESS = HEAT_AT_TARGET
WARNING = HEAT_HEATING
DANGER = HEAT_OVER
BG_DARK = BG_DIM

# Buttons — classic 3D Windows controls
BUTTON = (212, 208, 200, 255)        # Button face
BUTTON_PRESSED = (192, 188, 180, 255)
BUTTON_DISABLED = (212, 208, 200, 255)

# Progress
PROGRESS_BG = (200, 197, 190, 255)
PROGRESS_FG = (0, 102, 204, 255)     # Blue progress fill

# Navigation — WinMo blue gradient
NAV_BG = (0, 48, 140, 255)           # Dark blue
NAV_ACTIVE = (255, 255, 255, 255)    # White active icon

# Menu
MENU_CELL = (236, 233, 225, 255)
MENU_CELL_HOVER = (180, 210, 240, 255)  # Light blue hover

# 3D edge highlights — classic Windows bevel
EDGE_LIGHT = (255, 255, 255, 255)    # Top/left highlight (white)
EDGE_DARK = (128, 128, 128, 255)     # Bottom/right shadow (gray)
SEPARATOR = (128, 128, 128, 120)

# Title bar colors
TITLE_BG = (0, 48, 140, 255)         # Title bar dark blue
TITLE_BG_LIGHT = (24, 108, 206, 255) # Title bar gradient end
TITLE_TEXT = (255, 255, 255, 255)     # White text on title bar

# Scanline — disabled for WinMo look
SCANLINE = (0, 0, 0, 0)              # Transparent (no scanlines)

# Font paths — sans-serif for Windows look
_SANS_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_SANS_BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

FONT_PATH = _SANS_PATH
FONT_BOLD_PATH = _SANS_BOLD_PATH

# Pre-loaded fonts
_font_cache = {}
_textsize_cache = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        path = FONT_BOLD_PATH if bold else FONT_PATH
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def textsize_cached(draw, text, size, bold=False):
    """Cached text measurement using font.getbbox (Pillow 10+).
    draw param kept for API compatibility but is unused."""
    key = (text, size, bold)
    if key not in _textsize_cache:
        f = font(size, bold)
        bb = f.getbbox(text)
        _textsize_cache[key] = (bb[2] - bb[0], bb[3] - bb[1])
        if len(_textsize_cache) > 500:
            keys = list(_textsize_cache.keys())
            for k in keys[:250]:
                del _textsize_cache[k]
    return _textsize_cache[key]


# Standard sizes
FONT_MICRO = 8
FONT_XS = 10
FONT_SM = 12
FONT_MD = 15
FONT_LG = 20
FONT_XL = 24

# Layout — vertical rail + status stripe
SCREEN_W = 480
SCREEN_H = 272
STRIPE_H = 16
RAIL_W = 44
CONTENT_X = RAIL_W
CONTENT_Y = STRIPE_H
CONTENT_W = SCREEN_W - RAIL_W   # 436
CONTENT_H = SCREEN_H - STRIPE_H  # 256

# Legacy compat
NAV_HEIGHT = 0
HEADER_HEIGHT = STRIPE_H

"""Shared formatting utilities for FBScreen UI."""

from ui import theme


def fmt_time(seconds):
    """Format seconds as HH:MM:SS. Returns '--:--:--' for non-positive input."""
    if seconds <= 0:
        return "--:--:--"
    s = int(seconds)
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def fmt_temp(current, target):
    """Format temperature as 'cur/tgt' when target>0, else 'cur'."""
    current = current or 0
    target = target or 0
    if target > 0:
        return f"{current:.0f}/{target:.0f}"
    return f"{current:.0f}"


def temp_color(current, target):
    """Return CRT-appropriate color for a temperature reading."""
    if target > 0 and abs(current - target) > 3:
        return theme.HEAT_HEATING
    if target > 0:
        return theme.HEAT_AT_TARGET
    if current > 40:
        return theme.AMBER
    return theme.HEAT_COLD

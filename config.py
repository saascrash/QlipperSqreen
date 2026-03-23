from dataclasses import dataclass, field
import configparser
import os


@dataclass
class Config:
    moonraker_host: str = "192.168.50.203"
    moonraker_port: int = 7125
    fb_device: str = "/dev/fb0"
    touch_device: str = "/dev/input/event0"
    screen_width: int = 480
    screen_height: int = 272
    max_fps: int = 10
    reconnect_interval: float = 5.0
    printer_name: str = "QIDI Q2"
    klipper_mode: str = "mainline"  # "stock" or "mainline"

    extruder_presets: list = field(
        default_factory=lambda: [190, 200, 210, 220, 230, 240]
    )
    bed_presets: list = field(
        default_factory=lambda: [50, 55, 60, 65, 70, 80]
    )
    chamber_presets: list = field(
        default_factory=lambda: [40, 50, 60]
    )

    # Preheat profiles: list of {"name": str, "extruder": int, "bed": int, "chamber": int}
    preheat_profiles: list = field(default_factory=list)

    # Macro buttons
    macro_buttons: list = field(default_factory=list)

    # Extrude
    extrude_amounts: list = field(
        default_factory=lambda: [5, 10, 25, 50, 100]
    )
    extrude_speeds: list = field(
        default_factory=lambda: [1, 2, 5, 10, 25]
    )

    # Move
    move_steps: list = field(
        default_factory=lambda: [0.1, 1, 10, 50, 100]
    )
    xy_speed: int = 3000
    z_speed: int = 600

    @classmethod
    def load(cls, path="/etc/fbscreen.conf"):
        cfg = cls()
        if not os.path.exists(path):
            return cfg
        cp = configparser.ConfigParser()
        cp.read(path)

        if "moonraker" in cp:
            cfg.moonraker_host = cp["moonraker"].get("host", cfg.moonraker_host)
            cfg.moonraker_port = cp["moonraker"].getint("port", cfg.moonraker_port)

        if "display" in cp:
            cfg.fb_device = cp["display"].get("fb_device", cfg.fb_device)
            cfg.touch_device = cp["display"].get("touch_device", cfg.touch_device)
            cfg.max_fps = cp["display"].getint("max_fps", cfg.max_fps)

        if "printer" in cp:
            cfg.printer_name = cp["printer"].get("name", cfg.printer_name)
            cfg.klipper_mode = cp["printer"].get("klipper_mode", cfg.klipper_mode)

        if "macros" in cp:
            raw = cp["macros"].get("buttons", "")
            cfg.macro_buttons = [s.strip() for s in raw.split(",") if s.strip()]

        if "extrude" in cp:
            raw = cp["extrude"].get("amounts", "")
            if raw:
                cfg.extrude_amounts = [float(s.strip()) for s in raw.split(",")]
            raw = cp["extrude"].get("speeds", "")
            if raw:
                cfg.extrude_speeds = [float(s.strip()) for s in raw.split(",")]

        if "move" in cp:
            raw = cp["move"].get("steps", "")
            if raw:
                cfg.move_steps = [float(s.strip()) for s in raw.split(",")]
            cfg.xy_speed = cp["move"].getint("xy_speed", cfg.xy_speed)
            cfg.z_speed = cp["move"].getint("z_speed", cfg.z_speed)

        # Parse preheat sections
        for section in cp.sections():
            if section.lower().startswith("preheat "):
                name = section[8:].strip()
                profile = {
                    "name": name,
                    "extruder": cp[section].getint("extruder", 0),
                    "bed": cp[section].getint("bed", 0),
                    "chamber": cp[section].getint("chamber", 0),
                }
                cfg.preheat_profiles.append(profile)

        # Default preheat profiles if none configured
        if not cfg.preheat_profiles:
            cfg.preheat_profiles = [
                {"name": "PLA", "extruder": 200, "bed": 60, "chamber": 0},
                {"name": "PETG", "extruder": 235, "bed": 80, "chamber": 0},
                {"name": "ABS", "extruder": 240, "bed": 100, "chamber": 50},
            ]

        return cfg

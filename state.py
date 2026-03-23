from dataclasses import dataclass, field
from collections import deque
import time


@dataclass
class PrinterState:
    # Connection
    connected: bool = False
    state: str = "disconnected"  # ready, printing, paused, error, disconnected, standby

    # Temperatures
    extruder_temp: float = 0.0
    extruder_target: float = 0.0
    extruder_power: float = 0.0
    bed_temp: float = 0.0
    bed_target: float = 0.0
    bed_power: float = 0.0
    chamber_temp: float = 0.0
    chamber_target: float = 0.0

    # Temperature history (ring buffers, ~2 min at 1 sample/sec)
    temp_history_ext: deque = field(default_factory=lambda: deque(maxlen=120))
    temp_history_bed: deque = field(default_factory=lambda: deque(maxlen=120))
    temp_history_chamber: deque = field(default_factory=lambda: deque(maxlen=120))

    # Print info
    filename: str = ""
    progress: float = 0.0
    print_duration: float = 0.0
    total_duration: float = 0.0
    current_layer: int = 0
    total_layers: int = 0
    filament_used: float = 0.0

    # Position
    position: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
    homed_axes: str = ""
    z_offset: float = 0.0

    # Speed / flow
    speed_factor: float = 1.0
    extrude_factor: float = 1.0

    # Fans — dynamic dict keyed by object name
    fan_speed: float = 0.0           # legacy: part cooling
    heater_fan_speed: float = 0.0    # legacy: hotend fan
    fan_speeds: dict = field(default_factory=dict)  # all fans: {"cooling_fan": 0.5, ...}

    # Pressure advance
    pressure_advance: float = 0.0

    # Bed mesh
    mesh_profile: str = ""
    mesh_matrix: list = field(default_factory=list)
    mesh_min: list = field(default_factory=lambda: [0.0, 0.0])
    mesh_max: list = field(default_factory=lambda: [0.0, 0.0])

    # Firmware retraction
    retract_length: float = 0.0
    retract_speed: float = 0.0
    unretract_extra: float = 0.0
    unretract_speed: float = 0.0

    # Input shaper
    shaper_freq_x: float = 0.0
    shaper_freq_y: float = 0.0
    shaper_type_x: str = ""
    shaper_type_y: str = ""

    # Exclude objects
    print_objects: list = field(default_factory=list)
    excluded_objects: list = field(default_factory=list)
    current_object: str = ""

    # Toolhead limits
    max_velocity: float = 0.0
    max_accel: float = 0.0
    square_corner_velocity: float = 0.0

    # Filament sensor
    filament_detected: bool = True

    # Console output
    console_output: deque = field(default_factory=lambda: deque(maxlen=200))

    # System info (fetched once)
    klipper_version: str = ""

    # Meta
    message: str = ""
    last_update: float = 0.0

    def touch(self):
        self.last_update = time.monotonic()

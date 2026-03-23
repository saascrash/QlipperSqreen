import asyncio
import json
import logging
import time
import websockets

from state import PrinterState

log = logging.getLogger("moonraker")

SUBSCRIBE_OBJECTS = {
    "extruder": ["temperature", "target", "power", "pressure_advance"],
    "heater_bed": ["temperature", "target", "power"],
    "print_stats": ["state", "filename", "total_duration", "print_duration",
                    "filament_used", "info"],
    "display_status": ["progress", "message"],
    "toolhead": ["position", "homed_axes", "max_velocity", "max_accel",
                 "square_corner_velocity"],
    "gcode_move": ["speed_factor", "extrude_factor", "homing_origin"],
    "virtual_sdcard": ["progress", "file_position", "file_path"],
}

OPTIONAL_OBJECTS = {
    "fan": ["speed"],
    "heater_fan hotend_fan": ["speed"],
    "temperature_sensor chamber": ["temperature"],
    "heater_generic chamber": ["temperature", "target", "power"],
    "bed_mesh": ["profile_name", "probed_matrix", "mesh_matrix", "profiles",
                 "mesh_min", "mesh_max"],
    "firmware_retraction": ["retract_length", "retract_speed",
                           "unretract_extra_length", "unretract_speed"],
    "input_shaper": ["shaper_freq_x", "shaper_freq_y",
                     "shaper_type_x", "shaper_type_y"],
    "exclude_object": ["objects", "excluded_objects", "current_object"],
    "idle_timeout": ["state", "printing_time"],
    "filament_switch_sensor fila": ["filament_detected", "enabled"],
}


class MoonrakerClient:
    def __init__(self, host: str, port: int, state: PrinterState):
        self.url = f"ws://{host}:{port}/websocket"
        self.state = state
        self.ws = None
        self._id = 0
        self._pending = {}
        self.features = {}
        self._available_objects = set()
        self._gcode_response_cb = None

    def _next_id(self):
        self._id += 1
        return self._id

    async def _send(self, method, params=None):
        if self.ws is None:
            return None
        msg_id = self._next_id()
        msg = {"jsonrpc": "2.0", "method": method, "id": msg_id}
        if params:
            msg["params"] = params
        await self.ws.send(json.dumps(msg))
        return msg_id

    async def request(self, method, params=None, timeout=10.0):
        """Send request and wait for response (only works during listen())."""
        msg_id = await self._send(method, params)
        if msg_id is None:
            return None
        future = asyncio.get_running_loop().create_future()
        self._pending[msg_id] = future
        try:
            return await asyncio.wait_for(future, timeout)
        except asyncio.TimeoutError:
            self._pending.pop(msg_id, None)
            log.warning("Request timeout: %s", method)
            return None

    def _apply_status(self, status):
        def _f(v, default=0.0):
            return v if v is not None else default

        if "extruder" in status:
            e = status["extruder"]
            if "temperature" in e:
                self.state.extruder_temp = _f(e["temperature"])
            if "target" in e:
                self.state.extruder_target = _f(e["target"])
            if "power" in e:
                self.state.extruder_power = _f(e["power"])
            if "pressure_advance" in e:
                self.state.pressure_advance = _f(e["pressure_advance"])

        if "heater_bed" in status:
            b = status["heater_bed"]
            if "temperature" in b:
                self.state.bed_temp = _f(b["temperature"])
            if "target" in b:
                self.state.bed_target = _f(b["target"])
            if "power" in b:
                self.state.bed_power = _f(b["power"])

        if "temperature_sensor chamber" in status:
            c = status["temperature_sensor chamber"]
            if "temperature" in c:
                self.state.chamber_temp = _f(c["temperature"])

        if "heater_generic chamber" in status:
            c = status["heater_generic chamber"]
            if "temperature" in c:
                self.state.chamber_temp = _f(c["temperature"])
            if "target" in c:
                self.state.chamber_target = _f(c["target"])

        if "print_stats" in status:
            ps = status["print_stats"]
            if "state" in ps:
                self.state.state = ps["state"]
            if "filename" in ps:
                self.state.filename = ps["filename"] or ""
            if "print_duration" in ps:
                self.state.print_duration = _f(ps["print_duration"])
            if "total_duration" in ps:
                self.state.total_duration = _f(ps["total_duration"])
            if "filament_used" in ps:
                self.state.filament_used = _f(ps["filament_used"])
            if "info" in ps and ps["info"]:
                info = ps["info"]
                if "current_layer" in info:
                    self.state.current_layer = info["current_layer"] or 0
                if "total_layer" in info:
                    self.state.total_layers = info["total_layer"] or 0

        if "display_status" in status:
            ds = status["display_status"]
            if "progress" in ds:
                self.state.progress = _f(ds["progress"])
            if "message" in ds:
                self.state.message = ds.get("message") or ""

        if "virtual_sdcard" in status:
            vs = status["virtual_sdcard"]
            if "progress" in vs:
                self.state.progress = _f(vs["progress"])

        if "toolhead" in status:
            th = status["toolhead"]
            if "position" in th:
                self.state.position = list(th["position"][:3])
            if "homed_axes" in th:
                self.state.homed_axes = th["homed_axes"]
            if "max_velocity" in th:
                self.state.max_velocity = _f(th["max_velocity"])
            if "max_accel" in th:
                self.state.max_accel = _f(th["max_accel"])
            if "square_corner_velocity" in th:
                self.state.square_corner_velocity = _f(th["square_corner_velocity"])

        if "gcode_move" in status:
            gm = status["gcode_move"]
            if "speed_factor" in gm:
                self.state.speed_factor = _f(gm["speed_factor"])
            if "extrude_factor" in gm:
                self.state.extrude_factor = _f(gm["extrude_factor"])
            if "homing_origin" in gm and gm["homing_origin"]:
                ho = gm["homing_origin"]
                if len(ho) > 2:
                    self.state.z_offset = _f(ho[2])

        if "fan" in status:
            f = status["fan"]
            if "speed" in f:
                self.state.fan_speed = _f(f["speed"])
                self.state.fan_speeds["fan"] = self.state.fan_speed

        if "heater_fan hotend_fan" in status:
            hf = status["heater_fan hotend_fan"]
            if "speed" in hf:
                self.state.heater_fan_speed = _f(hf["speed"])
                self.state.fan_speeds["heater_fan hotend_fan"] = self.state.heater_fan_speed

        # Handle all fan_generic, controller_fan, heater_fan objects
        for key in list(status.keys()):
            if key.startswith(("fan_generic ", "controller_fan ", "heater_fan ")):
                obj = status[key]
                if "speed" in obj:
                    spd = _f(obj["speed"])
                    self.state.fan_speeds[key] = spd
                    # Map cooling_fan to legacy fan_speed for dashboard
                    if "cooling_fan" in key:
                        self.state.fan_speed = spd

        if "bed_mesh" in status:
            bm = status["bed_mesh"]
            if "profile_name" in bm:
                self.state.mesh_profile = bm["profile_name"] or ""
            if "mesh_matrix" in bm and bm["mesh_matrix"]:
                self.state.mesh_matrix = bm["mesh_matrix"]
            elif "probed_matrix" in bm and bm["probed_matrix"]:
                self.state.mesh_matrix = bm["probed_matrix"]
            if "mesh_min" in bm and bm["mesh_min"]:
                self.state.mesh_min = list(bm["mesh_min"])
            if "mesh_max" in bm and bm["mesh_max"]:
                self.state.mesh_max = list(bm["mesh_max"])

        if "firmware_retraction" in status:
            fr = status["firmware_retraction"]
            if "retract_length" in fr:
                self.state.retract_length = _f(fr["retract_length"])
            if "retract_speed" in fr:
                self.state.retract_speed = _f(fr["retract_speed"])
            if "unretract_extra_length" in fr:
                self.state.unretract_extra = _f(fr["unretract_extra_length"])
            if "unretract_speed" in fr:
                self.state.unretract_speed = _f(fr["unretract_speed"])

        if "input_shaper" in status:
            ish = status["input_shaper"]
            if "shaper_freq_x" in ish:
                self.state.shaper_freq_x = _f(ish["shaper_freq_x"])
            if "shaper_freq_y" in ish:
                self.state.shaper_freq_y = _f(ish["shaper_freq_y"])
            if "shaper_type_x" in ish:
                self.state.shaper_type_x = ish["shaper_type_x"] or ""
            if "shaper_type_y" in ish:
                self.state.shaper_type_y = ish["shaper_type_y"] or ""

        if "exclude_object" in status:
            eo = status["exclude_object"]
            if "objects" in eo:
                self.state.print_objects = eo["objects"] or []
            if "excluded_objects" in eo:
                self.state.excluded_objects = eo["excluded_objects"] or []
            if "current_object" in eo:
                self.state.current_object = eo["current_object"] or ""

        for key in status:
            if key.startswith("filament_switch_sensor"):
                fs = status[key]
                if "filament_detected" in fs:
                    self.state.filament_detected = fs["filament_detected"]

        # Record temp history only when temperatures were actually updated
        if "extruder" in status:
            self.state.temp_history_ext.append(self.state.extruder_temp)
        if "heater_bed" in status:
            self.state.temp_history_bed.append(self.state.bed_temp)
        if "heater_generic chamber" in status or "temperature_sensor chamber" in status:
            self.state.temp_history_chamber.append(self.state.chamber_temp)

        self.state.touch()

    async def _handle_message(self, data):
        msg = json.loads(data)
        if "method" in msg:
            method = msg["method"]
            if method == "notify_status_update":
                params = msg.get("params", [])
                if params:
                    self._apply_status(params[0])
            elif method == "notify_klippy_disconnected":
                self.state.state = "error"
                self.state.message = "Klipper disconnected"
                self.state.touch()
            elif method == "notify_klippy_ready":
                self.state.state = "ready"
                self.state.message = ""
                self.state.touch()
            elif method == "notify_gcode_response":
                params = msg.get("params", [])
                if params and self._gcode_response_cb:
                    self._gcode_response_cb(params[0])
                if params:
                    self.state.console_output.append(params[0])
                    self.state.touch()
        elif "id" in msg:
            msg_id = msg["id"]
            if msg_id in self._pending:
                future = self._pending.pop(msg_id)
                if not future.done():
                    if "result" in msg:
                        future.set_result(msg["result"])
                    elif "error" in msg:
                        future.set_result(None)
            # Initial subscribe response
            if "result" in msg and isinstance(msg["result"], dict):
                if "status" in msg["result"]:
                    self._apply_status(msg["result"]["status"])

    async def _read_response(self, msg_id, timeout=10.0):
        """Read messages until we get the response for msg_id."""
        import time
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                raw = await asyncio.wait_for(self.ws.recv(), timeout=max(0.1, deadline - time.monotonic()))
                msg = json.loads(raw)
                # Process notifications while waiting
                if "method" in msg:
                    await self._handle_message(raw)
                elif "id" in msg and msg["id"] == msg_id:
                    # Also apply status if present
                    if "result" in msg and isinstance(msg["result"], dict):
                        if "status" in msg["result"]:
                            self._apply_status(msg["result"]["status"])
                    return msg.get("result")
                else:
                    # Some other response, handle normally
                    await self._handle_message(raw)
            except asyncio.TimeoutError:
                break
        log.warning("Response timeout for id %s", msg_id)
        return None

    async def connect(self):
        try:
            self.ws = await websockets.connect(self.url, ping_interval=10)
            self.state.connected = True
            log.info("Connected to Moonraker")

            # Identify
            await self._send("server.connection.identify", {
                "client_name": "fbscreen",
                "version": "2.0.0",
                "type": "display",
                "url": "",
            })

            # Feature detection — use inline response reading since listen() isn't running yet
            detect_id = await self._send("printer.objects.list")
            if detect_id:
                result = await self._read_response(detect_id, timeout=5.0)
                if result:
                    objects = result.get("objects", [])
                    self._available_objects = set(objects)
                    self.features = {
                        "bed_mesh": "bed_mesh" in self._available_objects,
                        "firmware_retraction": "firmware_retraction" in self._available_objects,
                        "input_shaper": "input_shaper" in self._available_objects,
                        "exclude_object": "exclude_object" in self._available_objects,
                        "fan": "fan" in self._available_objects,
                        "chamber_heater": "heater_generic chamber" in self._available_objects,
                        "chamber_sensor": "temperature_sensor chamber" in self._available_objects,
                        "filament_sensor": any("filament_switch_sensor" in o for o in self._available_objects),
                        "screws_tilt_adjust": "screws_tilt_adjust" in self._available_objects,
                    }
                    # Discover all fan-like objects
                    self._fan_objects = [o for o in self._available_objects
                                         if o.startswith("fan_generic ") or
                                            o.startswith("controller_fan ") or
                                            o.startswith("heater_fan ") or
                                            o == "fan"]
                    log.info("Fan objects: %s", self._fan_objects)
                    macros = [o for o in self._available_objects if o.startswith("gcode_macro ")]
                    macro_names = {o.split(" ", 1)[1].upper() for o in macros}
                    self.features["load_filament"] = "LOAD_FILAMENT" in macro_names or "M604" in macro_names
                    self.features["has_m603_m604"] = "M603" in macro_names or "M604" in macro_names
                    log.info("Features detected: %s", self.features)
                else:
                    log.warning("Could not query printer objects")

            # Subscribe — only to objects that exist
            objects = dict(SUBSCRIBE_OBJECTS)
            for key, attrs in OPTIONAL_OBJECTS.items():
                if key in self._available_objects:
                    objects[key] = attrs
            # Subscribe to all discovered fan objects
            for fan_obj in getattr(self, '_fan_objects', []):
                if fan_obj not in objects:
                    objects[fan_obj] = ["speed"]
            await self._send("printer.objects.subscribe", {"objects": objects})

            # Get recent gcode responses for console
            await self._send("server.gcode_store", {"count": 50})

            return True
        except Exception as e:
            log.error("Connect failed: %s", e)
            self.state.connected = False
            self.state.state = "disconnected"
            self.state.message = str(e)
            self.state.touch()
            return False

    async def listen(self):
        try:
            async for message in self.ws:
                await self._handle_message(message)
        except websockets.ConnectionClosed:
            log.warning("Connection closed")
        except Exception as e:
            log.error("Listen error: %s", e)
        finally:
            self.state.connected = False
            self.state.state = "disconnected"
            self.state.touch()

    async def connect_loop(self, reconnect_interval=5.0):
        while True:
            if await self.connect():
                await self.listen()
            log.info("Reconnecting in %.0fs...", reconnect_interval)
            await asyncio.sleep(reconnect_interval)

    # --- High-level commands ---

    async def send_gcode(self, gcode: str):
        await self._send("printer.gcode.script", {"script": gcode})

    async def set_temp(self, heater: str, target: float):
        if heater == "chamber":
            await self.send_gcode(f"SET_HEATER_TEMPERATURE HEATER=chamber TARGET={target}")
        else:
            await self.send_gcode(f"SET_HEATER_TEMPERATURE HEATER={heater} TARGET={target}")

    async def home(self, axes="XYZ"):
        if axes == "XYZ":
            # Home XY first, then Z separately (safer for most printers)
            await self.send_gcode("G28 X Y")
            await self.send_gcode("G28 Z")
        else:
            axes_str = " ".join(axes)
            await self.send_gcode(f"G28 {axes_str}")

    async def move(self, axis: str, distance: float, speed: int = 3000):
        await self.send_gcode(f"G91\nG1 {axis}{distance} F{speed}\nG90")

    async def set_fan_speed(self, speed_pct: float, fan_name: str = None):
        """Set fan speed. fan_name is the Klipper object name (e.g. 'fan_generic cooling_fan')."""
        if fan_name and fan_name.startswith("fan_generic "):
            name = fan_name.split(" ", 1)[1]
            spd = max(0.0, min(1.0, speed_pct / 100.0))
            await self.send_gcode(f"SET_FAN_SPEED FAN={name} SPEED={spd:.2f}")
        else:
            # Standard part cooling fan (M106/M107)
            s = max(0, min(255, int(speed_pct / 100.0 * 255)))
            await self.send_gcode(f"M106 S{s}")

    async def fan_off(self, fan_name: str = None):
        if fan_name and fan_name.startswith("fan_generic "):
            name = fan_name.split(" ", 1)[1]
            await self.send_gcode(f"SET_FAN_SPEED FAN={name} SPEED=0")
        else:
            await self.send_gcode("M107")

    async def set_z_offset(self, offset: float):
        await self.send_gcode(f"SET_GCODE_OFFSET Z_ADJUST={offset} MOVE=1")

    async def pause_print(self):
        await self._send("printer.print.pause")

    async def resume_print(self):
        await self._send("printer.print.resume")

    async def cancel_print(self):
        await self._send("printer.print.cancel")

    async def emergency_stop(self):
        await self._send("printer.emergency_stop")

    async def restart_klipper(self):
        await self._send("printer.restart")

    async def restart_firmware(self):
        await self._send("printer.firmware_restart")

    async def reboot(self):
        await self._send("machine.reboot")

    async def shutdown(self):
        await self._send("machine.shutdown")

    async def list_files(self, root="gcodes"):
        return await self.request("server.files.list", {"root": root})

    async def file_metadata(self, filename):
        return await self.request("server.files.metadata", {"filename": filename})

    async def start_print(self, filename):
        return await self.request("printer.print.start", {"filename": filename})

    async def set_velocity_limit(self, **kwargs):
        parts = []
        if "velocity" in kwargs:
            parts.append(f"VELOCITY={kwargs['velocity']}")
        if "accel" in kwargs:
            parts.append(f"ACCEL={kwargs['accel']}")
        if "square_corner_velocity" in kwargs:
            parts.append(f"SQUARE_CORNER_VELOCITY={kwargs['square_corner_velocity']}")
        if parts:
            await self.send_gcode(f"SET_VELOCITY_LIMIT {' '.join(parts)}")

    async def set_pressure_advance(self, advance: float):
        await self.send_gcode(f"SET_PRESSURE_ADVANCE ADVANCE={advance:.4f}")

    async def set_retraction(self, **kwargs):
        parts = []
        if "length" in kwargs:
            parts.append(f"RETRACT_LENGTH={kwargs['length']}")
        if "speed" in kwargs:
            parts.append(f"RETRACT_SPEED={kwargs['speed']}")
        if "unretract_extra" in kwargs:
            parts.append(f"UNRETRACT_EXTRA_LENGTH={kwargs['unretract_extra']}")
        if "unretract_speed" in kwargs:
            parts.append(f"UNRETRACT_SPEED={kwargs['unretract_speed']}")
        if parts:
            await self.send_gcode(f"SET_RETRACTION {' '.join(parts)}")

    async def set_input_shaper(self, **kwargs):
        parts = []
        if "freq_x" in kwargs:
            parts.append(f"SHAPER_FREQ_X={kwargs['freq_x']}")
        if "freq_y" in kwargs:
            parts.append(f"SHAPER_FREQ_Y={kwargs['freq_y']}")
        if "type_x" in kwargs:
            parts.append(f"SHAPER_TYPE_X={kwargs['type_x']}")
        if "type_y" in kwargs:
            parts.append(f"SHAPER_TYPE_Y={kwargs['type_y']}")
        if parts:
            await self.send_gcode(f"SET_INPUT_SHAPER {' '.join(parts)}")

    async def exclude_object(self, name):
        await self.send_gcode(f"EXCLUDE_OBJECT NAME={name}")

    async def load_filament(self):
        if self.features.get("has_m603_m604"):
            await self.send_gcode("M604")
        else:
            await self.send_gcode("LOAD_FILAMENT")

    async def unload_filament(self):
        if self.features.get("has_m603_m604"):
            await self.send_gcode("M603")
        else:
            await self.send_gcode("UNLOAD_FILAMENT")

#!/bin/bash
# FBScreen Installer for Qidi Q2 AP Board
# Installs the framebuffer printer dashboard and optionally configures
# camera streaming and Moonraker connectivity.

set -euo pipefail

echo "========================================"
echo "  QlipperSqreen Installer for Qidi Q2"
echo "========================================"
echo ""

# --- Detect Klipper mode ---
echo "What Klipper firmware are you running?"
echo ""
echo "  1) Stock Qidi firmware (original QIDI Klipper + Moonraker)"
echo "  2) Mainline Klipper (upstream Klipper + Moonraker)"
echo ""
read -rp "Select [1/2]: " KLIPPER_MODE

if [[ "$KLIPPER_MODE" == "1" ]]; then
    KLIPPER_MODE_STR="stock"
    echo ""
    echo "Mode: Stock Qidi firmware"
elif [[ "$KLIPPER_MODE" == "2" ]]; then
    KLIPPER_MODE_STR="mainline"
    echo ""
    echo "Mode: Mainline Klipper"
else
    echo "Invalid selection. Exiting."
    exit 1
fi

# --- Detect setup mode ---
echo ""
echo "How is your printer set up?"
echo ""
echo "  1) AP board only (Klipper + Moonraker run on this AP board)"
echo "  2) RPi + AP board (Klipper + Moonraker on RPi, AP board for screen + camera)"
echo ""
read -rp "Select [1/2]: " SETUP_MODE

if [[ "$SETUP_MODE" != "1" && "$SETUP_MODE" != "2" ]]; then
    echo "Invalid selection. Exiting."
    exit 1
fi

# --- Get Moonraker IP ---
if [[ "$SETUP_MODE" == "1" ]]; then
    MOONRAKER_HOST="127.0.0.1"
    echo ""
    echo "Moonraker host set to localhost (127.0.0.1)"
else
    echo ""
    echo "Enter the IP address of the RPi running Klipper/Moonraker."
    echo "You can find it with: hostname -I (on the RPi)"
    echo ""
    read -rp "RPi IP address: " MOONRAKER_HOST

    if [[ -z "$MOONRAKER_HOST" ]]; then
        echo "No IP entered. Exiting."
        exit 1
    fi

    # Validate IP format
    if ! echo "$MOONRAKER_HOST" | grep -qE '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$'; then
        echo "Invalid IP address format. Exiting."
        exit 1
    fi
fi

read -rp "Moonraker port [7125]: " MOONRAKER_PORT
MOONRAKER_PORT="${MOONRAKER_PORT:-7125}"

read -rp "Printer name [QIDI Q2]: " PRINTER_NAME
PRINTER_NAME="${PRINTER_NAME:-QIDI Q2}"

# --- Detect framebuffer ---
FB_DEVICE="/dev/fb0"
if [ ! -e "$FB_DEVICE" ]; then
    echo "Warning: $FB_DEVICE not found. FBScreen may not display anything."
fi

# --- Detect touch device ---
TOUCH_DEVICE="/dev/input/event0"
if [ -e "$TOUCH_DEVICE" ]; then
    TOUCH_NAME=$(cat /sys/class/input/event0/device/name 2>/dev/null || echo "unknown")
    echo "Touch device: $TOUCH_NAME ($TOUCH_DEVICE)"
else
    echo "Warning: No touch device found at $TOUCH_DEVICE"
    # Try to find one
    for ev in /dev/input/event*; do
        name=$(cat "/sys/class/input/$(basename "$ev")/device/name" 2>/dev/null || true)
        if echo "$name" | grep -qi "touch\|goodix\|ft5"; then
            TOUCH_DEVICE="$ev"
            echo "Found touch device: $name ($ev)"
            break
        fi
    done
fi

echo ""
echo "========================================"
echo "  Configuration Summary"
echo "========================================"
echo "  Setup:      $([ "$SETUP_MODE" = "1" ] && echo "AP board only" || echo "RPi + AP board")"
echo "  Moonraker:  $MOONRAKER_HOST:$MOONRAKER_PORT"
echo "  Printer:    $PRINTER_NAME"
echo "  Display:    $FB_DEVICE"
echo "  Touch:      $TOUCH_DEVICE"
echo "========================================"
echo ""
read -rp "Proceed with installation? [Y/n] " CONFIRM
if [[ "$CONFIRM" =~ ^[Nn]$ ]]; then
    echo "Aborted."
    exit 0
fi

# --- Install dependencies ---
echo ""
echo "=== Installing dependencies ==="

sudo apt-get update -qq
sudo apt-get install -y -qq python3-pil python3-evdev python3-websockets 2>/dev/null || true

# Fallback to pip if apt packages not available
for mod in websockets evdev PIL; do
    if ! python3 -c "import $mod" 2>/dev/null; then
        pkg=$(echo "$mod" | sed 's/PIL/Pillow/')
        echo "Installing $pkg via pip..."
        sudo pip3 install --break-system-packages "$pkg" 2>/dev/null || \
        pip3 install --break-system-packages "$pkg" 2>/dev/null || \
        sudo pip3 install "$pkg" 2>/dev/null || \
        pip3 install "$pkg" || \
        echo "ERROR: Failed to install $pkg"
    fi
done

# Verify
echo "Checking dependencies..."
python3 -c "import PIL; print('  Pillow:', PIL.__version__)"
python3 -c "import evdev; print('  evdev: ok')"
python3 -c "import websockets; print('  websockets:', websockets.__version__)"

# --- Disable OEM display client ---
echo ""
echo "=== Disabling OEM display client ==="

# Qidi's native UI client (QD_*/bin/client) grabs both the touchscreen
# and framebuffer, preventing FBScreen from using them.
# Service name: makerbase-client.service
for svc in makerbase-client makerbase-client.service; do
    if systemctl list-unit-files 2>/dev/null | grep -q "$svc"; then
        echo "Found $svc (Qidi OEM UI)"
        sudo systemctl disable --now "$svc" 2>/dev/null || true
        echo "Disabled $svc"
    fi
done

# Kill the client binary if still running (handles QD_Q2, QD_Q1, etc.)
if pgrep -f "QD_.*/bin/client" > /dev/null 2>&1; then
    sudo pkill -f "QD_.*/bin/client" 2>/dev/null || true
    sleep 1
    echo "Killed OEM client process"
fi

# Disable QIDILink cloud client (not needed, wastes resources)
if systemctl is-enabled QIDILink-client 2>/dev/null | grep -q enabled; then
    sudo systemctl disable --now QIDILink-client 2>/dev/null || true
    echo "Disabled QIDILink cloud client"
fi

# --- Install FBScreen ---
echo ""
echo "=== Installing FBScreen ==="

INSTALL_DIR="/opt/fbscreen"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

sudo mkdir -p "$INSTALL_DIR"
sudo cp "$SCRIPT_DIR"/fbscreen.py "$INSTALL_DIR/"
sudo cp "$SCRIPT_DIR"/config.py "$INSTALL_DIR/"
sudo cp "$SCRIPT_DIR"/framebuffer.py "$INSTALL_DIR/"
sudo cp "$SCRIPT_DIR"/touch.py "$INSTALL_DIR/"
sudo cp "$SCRIPT_DIR"/moonraker.py "$INSTALL_DIR/"
sudo cp "$SCRIPT_DIR"/state.py "$INSTALL_DIR/"
sudo cp "$SCRIPT_DIR"/icons.py "$INSTALL_DIR/"
sudo cp -r "$SCRIPT_DIR"/ui "$INSTALL_DIR/"
sudo cp -r "$SCRIPT_DIR"/screens "$INSTALL_DIR/"

echo "Files installed to $INSTALL_DIR"

# --- Write config ---
echo ""
echo "=== Writing configuration ==="

sudo tee /etc/fbscreen.conf > /dev/null << EOF
[moonraker]
host = $MOONRAKER_HOST
port = $MOONRAKER_PORT

[display]
fb_device = $FB_DEVICE
touch_device = $TOUCH_DEVICE
max_fps = 10

[printer]
name = $PRINTER_NAME
klipper_mode = $KLIPPER_MODE_STR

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

[preheat TPU]
extruder = 220
bed = 50
EOF

echo "Config written to /etc/fbscreen.conf"

# --- Install systemd service ---
echo ""
echo "=== Installing service ==="

sudo cp "$SCRIPT_DIR"/fbscreen.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable fbscreen
echo "Service installed and enabled"

# --- RPi + AP board: configure camera and disable Klipper ---
if [[ "$SETUP_MODE" == "2" ]]; then
    echo ""
    echo "=== RPi + AP board setup ==="

    # Disable Klipper on AP board (RPi runs it)
    if systemctl is-enabled klipper 2>/dev/null | grep -q enabled; then
        echo "Disabling Klipper on AP board (RPi is the host)..."
        sudo systemctl disable --now klipper 2>/dev/null || true
    fi

    # Disable Qidi cloud client
    if systemctl is-enabled QIDILink-client 2>/dev/null | grep -q enabled; then
        echo "Disabling QIDILink cloud client..."
        sudo systemctl disable --now QIDILink-client 2>/dev/null || true
    fi

    # Disable KlipperScreen if present
    if systemctl is-enabled KlipperScreen 2>/dev/null | grep -q enabled; then
        echo "Disabling KlipperScreen (replaced by FBScreen)..."
        sudo systemctl disable --now KlipperScreen 2>/dev/null || true
    fi

    # Configure camera streaming
    echo ""
    read -rp "Configure camera streaming to RPi? [Y/n] " SETUP_CAMERA
    if [[ ! "$SETUP_CAMERA" =~ ^[Nn]$ ]]; then
        CROWSNEST_CONF=""
        for candidate in \
            "$HOME/printer_data/config/crowsnest.conf" \
            "$HOME/crowsnest/crowsnest.conf" \
            "/home/mks/printer_data/config/crowsnest.conf"; do
            if [ -f "$candidate" ]; then
                CROWSNEST_CONF="$candidate"
                break
            fi
        done

        if [ -n "$CROWSNEST_CONF" ]; then
            echo "Found crowsnest config: $CROWSNEST_CONF"
            # Check if already configured
            if grep -q 'custom_flags.*--host 0.0.0.0' "$CROWSNEST_CONF" 2>/dev/null; then
                echo "Camera already configured for network access."
            elif grep -q '^#custom_flags:' "$CROWSNEST_CONF"; then
                sed -i 's/^#custom_flags:.*/custom_flags: --host 0.0.0.0/' "$CROWSNEST_CONF"
                echo "Enabled camera network access (custom_flags: --host 0.0.0.0)"
            elif grep -q 'custom_flags:' "$CROWSNEST_CONF"; then
                # Append --host flag
                sed -i 's/custom_flags:.*/& --host 0.0.0.0/' "$CROWSNEST_CONF"
                echo "Added --host 0.0.0.0 to existing custom_flags"
            else
                # Add after port line
                sed -i '/^port:/a custom_flags: --host 0.0.0.0' "$CROWSNEST_CONF"
                echo "Added custom_flags: --host 0.0.0.0"
            fi
            sudo systemctl restart crowsnest 2>/dev/null || true

            AP_IP=$(hostname -I | awk '{print $1}')
            echo ""
            echo "Camera should now be accessible at:"
            echo "  Stream:   http://$AP_IP:8080/?action=stream"
            echo "  Snapshot: http://$AP_IP:8080/?action=snapshot"
            echo ""
            echo "Add this to moonraker.conf on the RPi:"
            echo ""
            echo "  [webcam camera1]"
            echo "  stream_url: http://$AP_IP:8080/?action=stream"
            echo "  snapshot_url: http://$AP_IP:8080/?action=snapshot"
        else
            echo "No crowsnest config found. Camera setup skipped."
            echo "You can manually configure camera streaming later."
        fi
    fi

    # Stop Moonraker on AP if running (RPi has it)
    if systemctl is-active moonraker 2>/dev/null | grep -q active; then
        echo ""
        read -rp "Moonraker is running on AP board. Disable it? (RPi should be running it) [Y/n] " STOP_MOON
        if [[ ! "$STOP_MOON" =~ ^[Nn]$ ]]; then
            sudo systemctl disable --now moonraker 2>/dev/null || true
            echo "Moonraker disabled on AP board."
        fi
    fi
fi

# --- Start FBScreen ---
echo ""
echo "=== Starting FBScreen ==="
sudo systemctl start fbscreen
sleep 2

if systemctl is-active fbscreen 2>/dev/null | grep -q active; then
    echo "FBScreen is running!"
    echo ""
    echo "Check the screen — you should see the dashboard."
    echo ""
    echo "Commands:"
    echo "  sudo systemctl status fbscreen    # Check status"
    echo "  sudo journalctl -u fbscreen -f    # Follow logs"
    echo "  sudo systemctl restart fbscreen   # Restart"
    echo "  sudo nano /etc/fbscreen.conf      # Edit config"
else
    echo "FBScreen failed to start. Check logs:"
    echo "  sudo journalctl -u fbscreen -n 30"
fi

echo ""
echo "========================================"
echo "  Installation complete"
echo "========================================"

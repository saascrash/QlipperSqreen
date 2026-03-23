#!/bin/bash
# Deploy QlipperSqreen to the Qidi Q2 AP board
set -euo pipefail

REMOTE="${1:-mks@192.168.50.135}"
REMOTE_DIR="/opt/fbscreen"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "Deploying QlipperSqreen to $REMOTE:$REMOTE_DIR ..."

# Sync files
sshpass -p 'makerbase' rsync -avz \
    --exclude='__pycache__' --exclude='.git' --exclude='*.pyc' \
    "$SCRIPT_DIR/" "$REMOTE:$REMOTE_DIR/"

# Install dependencies and service
sshpass -p 'makerbase' ssh "$REMOTE" "
    echo 'makerbase' | sudo -S apt-get install -y -qq python3-pil python3-evdev python3-websockets 2>/dev/null || true
    for pkg in websockets evdev Pillow; do
        python3 -c \"import \${pkg/Pillow/PIL}\" 2>/dev/null || \
        echo 'makerbase' | sudo -S pip3 install --break-system-packages \$pkg 2>/dev/null || \
        pip3 install --break-system-packages \$pkg 2>/dev/null || \
        pip3 install \$pkg 2>/dev/null || \
        echo \"Warning: failed to install \$pkg\"
    done
    echo 'makerbase' | sudo -S cp $REMOTE_DIR/fbscreen.service /etc/systemd/system/
    if [ ! -f /etc/fbscreen.conf ]; then
        echo 'makerbase' | sudo -S tee /etc/fbscreen.conf > /dev/null << 'EOF'
[moonraker]
host = 192.168.50.203
port = 7125

[display]
fb_device = /dev/fb0
touch_device = /dev/input/event0
max_fps = 10

[printer]
name = QIDI Q2
klipper_mode = mainline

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
EOF
    fi
    echo 'makerbase' | sudo -S systemctl daemon-reload
    echo 'makerbase' | sudo -S systemctl enable fbscreen
    echo 'makerbase' | sudo -S systemctl restart fbscreen
    sleep 2
    echo 'makerbase' | sudo -S systemctl status fbscreen --no-pager
"

echo "Done."

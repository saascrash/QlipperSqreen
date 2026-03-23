#!/bin/bash
# QlipperSqreen Uninstaller for Qidi Q2 AP Board
# Removes QlipperSqreen and restores the OEM display client.

set -euo pipefail

echo "========================================"
echo "  QlipperSqreen Uninstaller"
echo "========================================"
echo ""
echo "This will:"
echo "  - Stop and remove all QlipperSqreen services"
echo "  - Remove /opt/fbscreen/ and /etc/fbscreen.conf"
echo "  - Re-enable the Qidi OEM display client"
echo "  - Re-enable Klipper, Moonraker, and QIDILink (if present)"
echo "  - Revert crowsnest camera binding to localhost"
echo ""
read -rp "Proceed with uninstallation? [y/N] " CONFIRM
if [[ ! "$CONFIRM" =~ ^[Yy]$ ]]; then
    echo "Aborted."
    exit 0
fi

# --- Stop and remove all services ---
echo ""
echo "=== Removing QlipperSqreen services ==="

for svc in fbscreen fbscreen-clear fbscreen-splash; do
    if systemctl is-active "$svc" 2>/dev/null | grep -q active; then
        sudo systemctl stop "$svc"
        echo "Stopped $svc"
    fi
    if systemctl is-enabled "$svc" 2>/dev/null | grep -q enabled; then
        sudo systemctl disable "$svc" 2>/dev/null || true
        echo "Disabled $svc"
    fi
    if [ -f "/etc/systemd/system/${svc}.service" ]; then
        sudo rm "/etc/systemd/system/${svc}.service"
        echo "Removed ${svc}.service"
    fi
done
sudo systemctl daemon-reload

if [ -d /opt/fbscreen ]; then
    sudo rm -rf /opt/fbscreen
    echo "Removed /opt/fbscreen/"
fi

if [ -f /etc/fbscreen.conf ]; then
    sudo rm /etc/fbscreen.conf
    echo "Removed /etc/fbscreen.conf"
fi

# --- Re-enable OEM display client ---
echo ""
echo "=== Restoring OEM services ==="

for svc in makerbase-client; do
    if systemctl list-unit-files 2>/dev/null | grep -q "$svc"; then
        sudo systemctl enable "$svc" 2>/dev/null || true
        echo "Re-enabled $svc"
    fi
done

# --- Re-enable Klipper and Moonraker ---
for svc in klipper moonraker; do
    if systemctl list-unit-files 2>/dev/null | grep -q "$svc"; then
        if ! systemctl is-enabled "$svc" 2>/dev/null | grep -q enabled; then
            sudo systemctl enable "$svc" 2>/dev/null || true
            echo "Re-enabled $svc"
        else
            echo "$svc already enabled"
        fi
    fi
done

# --- Re-enable QIDILink ---
if systemctl list-unit-files 2>/dev/null | grep -q QIDILink-client; then
    sudo systemctl enable QIDILink-client 2>/dev/null || true
    echo "Re-enabled QIDILink-client"
fi

# --- Re-enable KlipperScreen if present ---
if systemctl list-unit-files 2>/dev/null | grep -q KlipperScreen; then
    sudo systemctl enable KlipperScreen 2>/dev/null || true
    echo "Re-enabled KlipperScreen"
fi

# --- Revert crowsnest camera binding ---
echo ""
echo "=== Reverting camera config ==="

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
    if grep -q 'custom_flags:.*--host 0.0.0.0' "$CROWSNEST_CONF" 2>/dev/null; then
        sed -i 's/custom_flags:.*--host 0.0.0.0/#custom_flags:/' "$CROWSNEST_CONF"
        echo "Reverted crowsnest to localhost-only streaming"
        sudo systemctl restart crowsnest 2>/dev/null || true
    else
        echo "Crowsnest config unchanged"
    fi
else
    echo "No crowsnest config found, skipping"
fi

# --- Restart OEM services ---
echo ""
echo "=== Starting OEM services ==="

for svc in makerbase-client klipper moonraker QIDILink-client; do
    if systemctl is-enabled "$svc" 2>/dev/null | grep -q enabled; then
        sudo systemctl start "$svc" 2>/dev/null || true
        echo "Started $svc"
    fi
done

echo ""
echo "========================================"
echo "  Uninstallation complete"
echo "========================================"
echo ""
echo "The Qidi OEM display should reappear after a reboot."
echo "Reboot now with: sudo reboot"

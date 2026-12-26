#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
part=/dev/disk/by-id/usb-Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0-part3
[[ -b "$part" && "$(lsblk -ndo LABEL "$part")" == RESCUE-PERSIST ]]
root=$(findmnt -rn -S "$(readlink -f "$part")" -o TARGET)
dir=$root/rw/home/user
[[ "$(realpath "$dir")" == "$dir" && -O "$dir" && -f "$dir/.profile" && ! -L "$dir/.profile" ]]
cp -n "$dir/.profile" "$dir/.profile.pre-rescue"
install -m 600 src/rescue_os/menu.py "$dir/.rescue-menu.py"
if ! grep -q '^# Codex Rescue OS - tty1' "$dir/.profile"; then
    printf '\n' >> "$dir/.profile"
    cat scripts/menu-login.sh >> "$dir/.profile"
fi
bash -n "$dir/.profile"
cmp src/rescue_os/menu.py "$dir/.rescue-menu.py"
sync -f "$dir"

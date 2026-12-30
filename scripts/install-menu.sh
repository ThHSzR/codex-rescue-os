#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
part=/dev/disk/by-id/usb-Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0-part3
[[ -b "$part" && "$(lsblk -ndo LABEL "$part")" == RESCUE-PERSIST ]]
root=$(findmnt -rn -S "$(readlink -f "$part")" -o TARGET)
dir=$root/rw/home/user
[[ "$(realpath "$dir")" == "$dir" && -O "$dir" && -f "$dir/.profile" && ! -L "$dir/.profile" ]]
[[ ! -L "$dir/.rescue" && ! -L "$dir/.rescue/bin" ]]
mkdir -p "$dir/.rescue/bin"
binary=$(command -v codex)
hash=046cfe6da4cb02263537141873d63f8a7b457062aabc4a47d99a08c37ccec51b
target="$dir/.rescue/bin/codex"
if ! printf '%s  %s\n' "$hash" "$target" | sha256sum -c --status -; then
    printf '%s  %s\n' "$hash" "$binary" | sha256sum -c -
    install -m 700 "$binary" "$target.new"
    printf '%s  %s\n' "$hash" "$target.new" | sha256sum -c -
    mv "$target.new" "$target"
fi
install -m 600 src/rescue_os/console_ui.py "$dir/.rescue/console_ui.py"
install -m 600 src/rescue_os/bootlab.py "$dir/.rescue/bootlab.py"
install -m 600 src/rescue_os/bootfiles.py "$dir/.rescue/bootfiles.py"
install -m 600 src/rescue_os/partition.py "$dir/.rescue/partition.py"
install -m 600 src/rescue_os/workshop.py "$dir/.rescue/workshop.py"
install -m 600 src/rescue_os/nextboot.py "$dir/.rescue/nextboot.py"
install -m 600 src/rescue_os/recovery.py "$dir/.rescue/recovery.py"
install -m 600 src/rescue_os/offline.py "$dir/.rescue/offline.py"
install -m 600 src/rescue_os/remote.py "$dir/.rescue/remote.py"
install -m 600 src/rescue_os/bench.py "$dir/.rescue/bench.py"
install -m 600 src/rescue_os/planner.py "$dir/.rescue/planner.py"
install -m 600 src/rescue_os/repair.py "$dir/.rescue/repair.py"
install -m 600 src/rescue_os/investigation.py "$dir/.rescue/investigation.py"
install -m 600 src/rescue_os/orchestrator.py "$dir/.rescue/orchestrator.py"
cp -n "$dir/.profile" "$dir/.profile.pre-rescue"
install -m 600 src/rescue_os/menu.py "$dir/.rescue-menu.py"
# Recognize the installed launcher independently of its original title.
if ! grep -Fq 'rescue-menu() { /usr/bin/python3 "$HOME/.rescue-menu.py"; }' "$dir/.profile"; then
    printf '\n' >> "$dir/.profile"
    cat scripts/menu-login.sh >> "$dir/.profile"
fi
if [[ ! -e "$dir/.hushlogin" && ! -L "$dir/.hushlogin" ]]; then
    (umask 077; set -C; : > "$dir/.hushlogin")
fi
bash -n "$dir/.profile"
cmp src/rescue_os/menu.py "$dir/.rescue-menu.py"
sync -f "$dir"

# Codex Rescue OS - tty1
if [ "$(tty 2>/dev/null)" = /dev/tty1 ] && [ "$(id -u)" != 0 ] && [ -z "${SSH_CONNECTION:-}" ]; then
    rescue-menu() { /usr/bin/python3 "$HOME/.rescue-menu.py"; }
    rescue-menu
fi

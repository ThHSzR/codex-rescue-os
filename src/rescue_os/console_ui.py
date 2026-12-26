"""Interface de tty e seleção local do mapa de teclado do Live."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

LAYOUTS = {
    "br": ("PT-BR / ABNT2", "abnt2", "br", ""),
    "us": ("US / ANSI", "pc105", "us", ""),
    "intl": ("US / Internacional", "pc105", "us", "intl"),
    "pt": ("Português / Portugal", "pc105", "pt", ""),
}
PREF = Path.home() / ".config/rescue-os/keyboard"
active = None


def preferred():
    try:
        key = PREF.read_text(encoding="ascii").strip()
        return key if key in LAYOUTS else "br"
    except (OSError, UnicodeError):
        return "br"


def keymap(key):
    _, model, layout, variant = LAYOUTS[key]
    args = ["/usr/bin/ckbcomp", "-model", model, "-layout", layout, "-backspace", "del"]
    if variant:
        args.extend(["-variant", variant])
    return subprocess.run(args, check=True, capture_output=True, timeout=20, cwd="/").stdout


def apply(key, save=False):
    global active
    try:
        if (not sys.stdin.isatty() or os.ttyname(0) != "/dev/tty1"
                or not Path("/run/live/medium").is_mount()
                or "boot=live" not in Path("/proc/cmdline").read_text().split()):
            return False
        data = keymap(key)
        if not data:
            return False
        subprocess.run(["/usr/bin/sudo", "-n", "/usr/bin/loadkeys", "-u", "-C",
                        "/dev/tty1", "-"], input=data, check=True, timeout=15,
                       capture_output=True, cwd="/")
        active = key
    except (OSError, subprocess.SubprocessError, KeyError):
        return False
    if save:
        try:
            PREF.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            tmp = PREF.with_suffix(".new")
            with tmp.open("x", encoding="ascii") as f:
                f.write(key + "\n")
            tmp.replace(PREF)
        except OSError:
            print("Teclado aplicado apenas nesta sessão. Preferência não salva.")
    return True


def paint(text, color=36):
    if not sys.stdout.isatty() or "NO_COLOR" in os.environ or os.getenv("TERM") == "dumb":
        return text
    return f"\033[1;{color}m{text}\033[0m"


def badge():
    if active:
        return paint(LAYOUTS[active][0], 32)
    return paint("Teclado não confirmado", 33)


def header(title):
    if sys.stdout.isatty() and os.getenv("TERM") != "dumb":
        print("\033[2J\033[H", end="")
    if shutil.get_terminal_size().columns >= 66:
        bot = ("      .--.      ", "   .--'--'--.   ", "  [|  o  o  |]  ",
               "   |   ++   |   ", "   '--------'   ")
        logo = ("  ####   ####   ####   #####  #   #",
                " #      #    #  #   #  #       # # ",
                " #      #    #  #   #  ####     #  ",
                " #      #    #  #   #  #       # # ",
                "  ####   ####   ####   #####  #   #")
        pulse = ("", "       /|", "   /| / |  /", "--- |/  | /---", "        |/")
        for i, row in enumerate(bot):
            print(" " + paint(row, 33 if i == 2 else 36) + paint(logo[i], 37) + paint(pulse[i], 32))
    print("  " + paint("RESCUE OS", 36) + paint("  //  ", 33) + paint(title, 37) + "    " + badge())
    print(paint("  " + "-" * min(65, max(1, shutil.get_terminal_size().columns - 3)), 36))


def keyboard():
    header("Teclado")
    print(paint("     ______________________________________\n"
                "    / [_][_][_][_][_][_][_][_][_][_][_][_] /\n"
                "   / [_][_][_][_][_][_][_][_][_][_][_][_] /\n"
                "  /___[__]_[_______________]_[__]_[__]___/ ", 36))
    keys = list(LAYOUTS)
    for i, key in enumerate(keys, 1):
        print("  " + paint(f"[{i}]", 33), LAYOUTS[key][0], "<" if key == active else "")
    choice = input("  [0] Voltar   Escolha > ").strip()
    if choice not in ("1", "2", "3", "4"):
        return
    if apply(keys[int(choice)-1], save=True):
        print("  Mapa aplicado aos consoles Linux.", badge())
        input("  Teste aqui (sem registro)  ç  ã  /  ?  |  > ")
    else:
        input("  Falha ao aplicar. Use o console local do Live. Enter para voltar ")

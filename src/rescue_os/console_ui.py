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


def paint(text, color=31):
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
    width = shutil.get_terminal_size().columns
    if width >= 66:
        phoenix = (r"  \__          __/  ",
                   r"   \##-._/^^>.-#/   ",
                   r"    \###/  /###/    ",
                   r"      \##\/##/      ",
                   r"        /_/\_       ")
        logo = ("#      ###  #####  ###  ####  #   #  ####",
                "#     #   #    #  #   # #   # #   # #    ",
                "#     #####   #   ##### ####  #   #  ### ",
                "#     #   #  #    #   # #  #  #   #     #",
                "##### #   # ##### #   # #   #  ###  #### ")
        for i, row in enumerate(phoenix):
            mark = paint(row[:8], 31) + paint(row[8:12], 33) + paint(row[12:], 31)
            print(mark + paint(logo[i].replace("#", "█"), 37 if i < 4 else 33))
    print("  " + paint("LAZARUS OS", 33) + paint("  //  ", 33) + paint(title, 37) + ("    " if width >= 66 else "\n  ") + badge())
    print(paint("  " + "-" * min(65, max(1, shutil.get_terminal_size().columns - 3)), 31))


def keyboard():
    header("Teclado")
    print(paint("     ______________________________________\n"
                "    / [_][_][_][_][_][_][_][_][_][_][_][_] /\n"
                "   / [_][_][_][_][_][_][_][_][_][_][_][_] /\n"
                "  /___[__]_[_______________]_[__]_[__]___/ ", 31))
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


# Static public URL only. qrencode -l M -m 4, version 3, no runtime dependency.
DEVICE_URL = "https://auth.openai.com/codex/device"
_QR = (
    "0000000000000000000000000000000000000",
    "0000000000000000000000000000000000000",
    "0000000000000000000000000000000000000",
    "0000000000000000000000000000000000000",
    "0000111111101001110101111011111110000",
    "0000100000101000010011100010000010000",
    "0000101110100110100000101010111010000",
    "0000101110101011101101110010111010000",
    "0000101110100011001110010010111010000",
    "0000100000100010010001111010000010000",
    "0000111111101010101010101011111110000",
    "0000000000001001100101111000000000000",
    "0000101101110011110011110010010110000",
    "0000001010000100011010111110100010000",
    "0000100001111000110010001111001100000",
    "0000010000010000100010101000100010000",
    "0000000100101101101001010000011000000",
    "0000100100001100001110011010001110000",
    "0000110001101110110011111100001110000",
    "0000101101010110101010000011100100000",
    "0000101001110010001010111100110100000",
    "0000000100001101001100001101011100000",
    "0000100011101100111110001101101000000",
    "0000000101001001011011001000001000000",
    "0000010101110011011011111111111000000",
    "0000000000001110100010101000111110000",
    "0000111111101000101001111010110100000",
    "0000100000101000011000101000110010000",
    "0000101110100111000101001111101000000",
    "0000101110101010100110100100110010000",
    "0000101110101101000000001001001010000",
    "0000100000100001110010101001110100000",
    "0000111111101011000100011101000100000",
    "0000000000000000000000000000000000000",
    "0000000000000000000000000000000000000",
    "0000000000000000000000000000000000000",
    "0000000000000000000000000000000000000",
)


def qr_lines():
    # One 8x16 console cell represents two square modules, black on white.
    rows = _QR + ("0" * len(_QR),)
    for top, bottom in zip(rows[::2], rows[1::2]):
        yield "".join(" ▄▀█"[int(a)*2 + int(b)] for a, b in zip(top, bottom))


def qr_background():
    # Two 8x16 cells make a square. Do not rely on console half-block glyphs.
    for row in _QR:
        previous = None
        line = []
        for bit in row:
            if bit != previous:
                line.append("\033[40m" if bit == "1" else "\033[47m")
                previous = bit
            line.append("  ")
        yield "".join(line) + "\033[0m"


def login_qr(preview=False):
    width, height = shutil.get_terminal_size()
    visible = (sys.stdout.isatty() and os.getenv("TERM") != "dumb"
               and "NO_COLOR" not in os.environ and width >= 42 and height >= 23)
    large = width >= 77 and height >= 42
    if visible:
        print("\033[2J\033[H" + paint("  LAZARUS OS   //   Login", 31))
        if large:
            for row in qr_background():
                print("  " + row)
        else:
            for row in qr_lines():
                print("  \033[30;47m" + row + "\033[0m")
    print("  " + DEVICE_URL)
    if preview:
        print("  Escaneie e digite /login no Live.")
    elif visible:
        input("  Escaneie e pressione Enter para gerar o código > ")
        print("\033[2J\033[H", end="", flush=True)
    else:
        print("  Digite o código no site oficial.")

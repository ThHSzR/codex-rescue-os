"""Console local do Lazarus OS."""
import json
import sys
sys.path.insert(0, "/usr/lib/rescue-os")

import platform
import shutil
import subprocess
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".rescue"))

if __package__:
    from . import bench
    from . import console_ui as ui
else:
    import bench
    import console_ui as ui

LOG = Path.home() / ".local/state/rescue-os/audit.jsonl"


def assistant():
    try:
        from orchestrator import chat
        chat()
    except (ImportError, OSError) as exc:
        print("Chat indisponível:", exc)
        input("Enter para abrir ferramentas ")


def secure_status(folder=Path("/sys/firmware/efi/efivars")):
    guid = "-8be4df61-93ca-11d2-aa0d-00e098032b8c"
    try:
        flags = tuple((folder / (key + guid)).read_bytes()[4:]
                      for key in ("SecureBoot", "SetupMode"))
    except OSError:
        return "indeterminado"
    if flags == (bytes([1]), bytes([0])):
        return "ativo"
    return "inativo" if flags in ((bytes(1), bytes(1)), (bytes(1), bytes([1]))) else "indeterminado"


def menu():
    while True:
        mode = "UEFI" if Path("/sys/firmware/efi").exists() else "BIOS"
        persist = any(Path("/run/live/persistence").glob("*/persistence.conf"))
        ui.header("Ferramentas")
        print(f"  Debian Live   {platform.machine()}   {mode}   Kernel {platform.release()}")
        state = secure_status() if mode == "UEFI" else "não aplicável"
        print("  Persistência", "detectada" if persist else "não confirmada",
              "  |  Secure Boot", ui.paint(state, 32 if state == "ativo" else 33), "\n")
        for left, right in (("1 Diagnóstico local", "2 Discos e partições"),
                            ("3 Rede e rotas", "4 Validar auditoria"),
                            ("5 Conversar com Codex", "6 Teclado"),
                            ("0 Abrir terminal", "7 Bancada técnica")):
            print("  " + ui.paint("[" + left[0] + "]", 33) + f" {left[2:]:26}" +
                  (ui.paint("[" + right[0] + "]", 33) + " " + right[2:] if right else ""))
        print()
        choice = input("  Escolha > ").strip()
        if choice == "0":
            print("Para voltar ao menu, digite rescue-menu")
            return
        try:
            if choice == "7":
                bench.panel()
                continue
            if choice == "6":
                ui.keyboard()
                continue
            if choice == "5":
                assistant()
                continue
            if choice == "1":
                result = subprocess.run(["rescue-os", "diagnose"], stdout=subprocess.PIPE,
                                        text=True, check=True, timeout=40)
                for line in result.stdout.splitlines():
                    item = json.loads(line)
                    print(f"  {item['check']:18} {item['status']:8} {item['detail']}")
                print("  Espaço livre na raiz: %.2f GiB" % (shutil.disk_usage('/').free / 2**30))
                print("  Registro:", LOG)
            elif choice == "2":
                subprocess.run(["lsblk", "-o", "NAME,SIZE,TYPE,FSTYPE,RO,MOUNTPOINTS"], check=True)
            elif choice == "3":
                for args in (["ip", "-br", "addr"], ["ip", "route"]):
                    subprocess.run(args, check=True)
            elif choice == "4":
                if LOG.is_file():
                    subprocess.run(["rescue-os", "audit", str(LOG)], check=True)
                else:
                    print("Execute o diagnóstico para criar o primeiro registro.")
            else:
                continue
        except (OSError, subprocess.SubprocessError, ValueError, KeyError) as error:
            print("Não foi possível concluir:", error)
        input("\n  Enter para voltar ")


if __name__ == "__main__":
    try:
        ui.apply(ui.preferred())
        assistant()
        menu()
    except (KeyboardInterrupt, EOFError):
        print()

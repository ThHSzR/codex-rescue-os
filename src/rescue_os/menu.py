"""Console local do Codex Rescue OS."""
import json
import sys
sys.path.insert(0, "/usr/lib/rescue-os")

import platform
import shutil
import subprocess
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".rescue"))

LOG = Path.home() / ".local/state/rescue-os/audit.jsonl"


def assistant():
    try:
        from orchestrator import chat
        chat()
    except (ImportError, OSError) as exc:
        print("Chat indisponível:", exc)
        input("Enter para abrir ferramentas ")


def menu():
    while True:
        mode = "UEFI" if Path("/sys/firmware/efi").exists() else "BIOS"
        persist = any(Path("/run/live/persistence").glob("*/persistence.conf"))
        print("\033[2J\033[H\033[1;36m  CODEX RESCUE OS   /   V1\033[0m")
        print("  " + "─" * 55)
        print(f"  Debian Live   {platform.machine()}   {mode}   Kernel {platform.release()}")
        print("  Persistência", "detectada" if persist else "não confirmada")
        print("\n  [1] Diagnóstico local       [2] Discos e partições")
        print("  [3] Rede e rotas            [4] Validar auditoria")
        print("  [5] Conversar com Codex     [0] Abrir terminal\n")
        choice = input("  Escolha > ").strip()
        if choice == "0":
            print("Para voltar ao menu, digite rescue-menu")
            return
        try:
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
        assistant()
        menu()
    except (KeyboardInterrupt, EOFError):
        print()

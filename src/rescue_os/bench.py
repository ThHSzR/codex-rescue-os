"""Read-only, bounded probes shared by the technician and planner."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import unicodedata

from rescue_os.core import append_audit

TOOLS_PATH="/usr/sbin:/usr/bin:/sbin:/bin:"+str(Path.home()/".rescue/toolkit/bin")

if __package__:
    from . import workshop, nextboot, recovery, remote, offline as foreign
else:
    import workshop
    import nextboot
    import recovery
    import offline as foreign
    import remote

LOG = Path.home()/".local/state/rescue-os/audit.jsonl"
TOOLS = {
    "firmware": "efibootmgr mokutil fwupdmgr dmidecode",
    "bootloaders": "grub-script-check grub-install bootctl update-initramfs",
    "hardware": "lscpu lspci lsusb sensors upower lsmod",
    "particoes": "lsblk sfdisk parted sgdisk gdisk gparted",
    "saude": "smartctl nvme badblocks",
    "volumes": "pvs vgs lvs mdadm cryptsetup dislocker",
    "arquivos": "e2fsck xfs_repair btrfs fsck.fat fsck.exfat ntfsfix",
    "resgate": "ddrescue ddrescuelog testdisk photorec rsync partclone.ext4",
    "rede": "ip ethtool iw dig tracepath openssl ssh scp tcpdump",
    "offline": "journalctl systemctl chroot clamscan sha256sum",
}
CATALOG = {
    "triagem": "indicadores SHA-256 offline na cópia, sem execução",
    "volumes": "LVM, RAID, LUKS, BitLocker, discos ausentes e dependências ativas",
    "redelocal": "DHCP, rotas padrão, DNS e vizinhos em falha, sem tráfego ativo",
    "sistema": "Windows e Linux offline, BCD, registro, hibernação, EFI, kernels e fstab",
    "fabricante": "DMI e parâmetros de firmware expostos pelo driver do fabricante",
    "imagens": "verificação offline de cópias FAT, exFAT, Btrfs, XFS, NTFS e ext",
    "smart": "saúde SMART, temperatura e erros NVMe de até quatro discos",
    "placa": "PCI, USB, vídeo, bateria e drivers",
    "uefi": "Secure Boot, BootOrder, BootNext e quantidade de entradas",
    "mapa": "discos, tabelas, volumes, partições e sistemas de arquivos",
    "energia": "sensores de temperatura e carga das baterias",
    "raid": "estado de arranjos Linux visíveis",
    "interfaces": "Wi-Fi, VLAN, links e erros das interfaces",
    "instalado": "Linux e Windows offline, presença de GRUB, BCD, ESP e fstab",
    "servicos": "serviços com falha e eventos críticos do Live",
    "ferramentas": "binários detectados por categoria, sem execução",
}
GUID = "-8be4df61-93ca-11d2-aa0d-00e098032b8c"


def number(path):
    try:
        return int(path.read_text().strip())
    except (OSError, ValueError):
        return None


def efi(root=Path("/sys/firmware/efi/efivars")):
    if not root.is_dir():
        return {"indisponivel": "efivarfs ausente ou inacessível"}
    def read(name, size):
        try:
            raw = (root/(name+GUID)).read_bytes()[4:]
            if len(raw) == size:
                return int.from_bytes(raw, "little")
        except OSError:
            pass
    flags = [read("SecureBoot", 1), read("SetupMode", 1)]
    ids = {int(p.name[4:8], 16) for p in root.glob("Boot????"+GUID)
           if re.fullmatch("[0-9a-fA-F]{4}", p.name[4:8])}
    try:
        data = (root/("BootOrder"+GUID)).read_bytes()[4:]
        if not data or len(data)%2:
            raise ValueError
        order = [int.from_bytes(data[i:i+2], "little") for i in range(0,len(data),2)]
    except (OSError, ValueError):
        order = None
    return {"SecureBoot": flags[0], "SetupMode": flags[1], "BootNext": read("BootNext",2),
            "BootCurrent": read("BootCurrent",2), "BootOrder": order, "entradas": len(ids),
            "referencias_ausentes": None if order is None else len(set(order)-ids)}


def offline(root=Path("/mnt/rescue-target")):
    if root.resolve()!=root or not root.is_mount():
        return {"indisponivel":"monte o alvo autorizado em /mnt/rescue-target"}
    result = {}
    for name in ("etc/fstab","etc/os-release","boot/grub/grub.cfg","boot/loader/entries",
                 "boot/efi/EFI","EFI/BOOT/BOOTX64.EFI","EFI/Microsoft/Boot/BCD",
                 "Windows/System32/config/SYSTEM","Boot/BCD","var/log/journal"):
        path=root/name
        try:
            for item in reversed([path,*path.parents]):
                if item.is_symlink():
                    raise ValueError
            path.stat()
            result[name]=True
        except FileNotFoundError:
            result[name]=False
        except (OSError,ValueError):
            result[name]=None
    return result


def command(*argv):
    return subprocess.run(argv, capture_output=True, text=True, check=True,
                          timeout=6, env={"PATH":TOOLS_PATH,"LC_ALL":"C"}).stdout


def volumes(rows,sysroot=Path("/sys/class/block")):
    signatures=("LVM2_member","linux_raid_member","crypto_LUKS","BitLocker")
    result={sig:sum(r.get("fstype")==sig for r in rows) for sig in signatures}
    layers=[]
    for dev in sorted(sysroot.iterdir()):
        if not re.fullmatch(r"(md|dm-)\d+",dev.name):
            continue
        if (dev/"md").is_dir():
            degraded=number(dev/"md/degraded")
            expected=number(dev/"md/raid_disks")
            layers.append({"tipo":"md","previstos":expected,"degradado":degraded,
                           "membros_falhos":sum("faulty" in p.read_text().strip().split(",")
                            for p in (dev/"md").glob("dev-*/state"))})
        elif (dev/"dm/uuid").is_file():
            family=(dev/"dm/uuid").read_text().split("-",1)[0]
            layers.append({"tipo":family if family in ("LVM","CRYPT") else "dm",
                           "suspenso":number(dev/"dm/suspended")})
        else:
            continue
        layers[-1]["dependencias"]=len(list((dev/"slaves").iterdir()))
        layers[-1]["somente_leitura"]=number(dev/"ro")
        if len(layers)>=64:
            break
    result["camadas"]=layers
    return result


def collect(name):
    if name=="triagem":
        return workshop.triage()
    if name=="volumes":
        rows=json.loads(command("lsblk","-Jl","-o","TYPE,FSTYPE"))["blockdevices"]
        return volumes(rows)
    if name=="redelocal":
        routes=json.loads(command("ip","-j","route","show","table","main"))
        addresses=json.loads(command("ip","-j","address","show"))
        neighbors=json.loads(command("ip","-j","neigh","show"))
        return {"rotas_padrao_ipv4":sum(r.get("dst")=="default" for r in routes),
                "rotas_dhcp":sum(r.get("protocol")=="dhcp" for r in routes),
                "enderecos_globais":sum(a.get("scope")=="global" for r in addresses
                                        for a in r.get("addr_info",[])),
                "vizinhos_falhos":sum("FAILED" in r.get("state",[]) for r in neighbors),
                "dns_configurados":sum(s.strip().startswith("nameserver ")
                    for s in Path("/etc/resolv.conf").read_text().splitlines())}
    if name=="sistema":
        return foreign.inspect()
    if name=="imagens":
        return workshop.scan()
    if name=="fabricante":
        vendor=Path("/sys/class/dmi/id/sys_vendor")
        raw=vendor.read_text().lower() if vendor.is_file() else ""
        family=next((k for k in ("dell","lenovo","asus","hewlett","hp","acer","apple","samsung","intel","gigabyte","msi","qemu") if k in raw),"outro")
        attrs=list(Path("/sys/class/firmware-attributes").glob("*/attributes/*/current_value"))
        return {"familia":family,"atributos_visiveis":len(attrs),
                "com_opcoes":sum((p.parent/"possible_values").is_file() for p in attrs),
                "capsulas_expostas":len(list(Path("/sys/firmware/efi/esrt/entries").glob("entry*")))}

    if name=="smart":
        return recovery.health()
    if name == "uefi":
        data=efi()
        if "indisponivel" not in data:
            data["selecao_local"]=nextboot.live() and Path("/usr/bin/efibootmgr").is_file()
        return data
    if name == "instalado":
        return offline()
    if name == "ferramentas":
        return {k:{x:bool(shutil.which(x,path=TOOLS_PATH))
                   for x in v.split()} for k,v in TOOLS.items()}
    if name == "energia":
        temps=[n/1000 for p in Path("/sys/class/thermal").glob("thermal_zone*/temp")
               if (n:=number(p)) is not None and -40000<=n<=150000]
        return {"zonas_C":temps or None, "baterias_pct":[number(p) for p in
                Path("/sys/class/power_supply").glob("BAT*/capacity")] or None}
    if name == "placa":
        pci=list(Path("/sys/bus/pci/devices").glob("*"))
        return {"cpus_logicas":os.cpu_count(), "pci":len(pci),
                "pci_com_driver":sum((p/"driver").is_symlink() for p in pci),
                "gpu":len(list(Path("/sys/class/drm").glob("card[0-9]"))),
                "usb":len(list(Path("/sys/bus/usb/devices").glob("*/idVendor"))),
                "baterias":len(list(Path("/sys/class/power_supply").glob("BAT*")))}
    if name == "mapa":
        rows=json.loads(command("lsblk","-bJlo","TYPE,SIZE,RO,PTTYPE,FSTYPE"))["blockdevices"]
        fields=set("disk part raid0 raid1 raid5 raid6 raid10 lvm crypt rom gpt dos ext2 ext3 ext4 xfs btrfs ntfs vfat exfat crypto_LUKS swap LVM2_member linux_raid_member iso9660".split())
        return {"volumes":[{k:v if isinstance(v,(int,bool)) or v in fields else None
                            for k,v in row.items() if k in ("type","size","ro","pttype","fstype")}
                           for row in rows if row["type"]!="loop"][:64]}
    if name == "interfaces":
        ports=list(Path("/sys/class/net").glob("*"))
        return {"interfaces":len(ports), "wifi":sum((p/"wireless").is_dir() for p in ports),
                "vlans":len(list(Path("/proc/net/vlan").glob("*")))-1 if Path("/proc/net/vlan/config").exists() else None,
                "portadoras":[number(p/"carrier") for p in ports],
                "erros_rx_tx":[[number(p/"statistics"/k) for k in ("rx_errors","tx_errors")] for p in ports]}
    if name == "raid":
        text=Path("/proc/mdstat").read_text()
        return {"ativos":len(re.findall(r"(?m)^md\S+\s+: active",text)),
                "degradados":len(re.findall(r"\[[U_]*_[U_]*\]",text)),
                "reconstrucao":bool(re.search("recovery|resync|reshape",text))}
    if name == "servicos":
        return {"unidades_com_falha":len(command("systemctl","--failed","--plain","--no-legend","--no-pager").splitlines()),
                "criticos_visiveis_ate_100":len(command("journalctl","-b","-p","crit","-n","100","-q","--no-pager").splitlines())}
    raise ValueError("Fora do catálogo")


def run(name):
    if name not in CATALOG:
        raise ValueError("Fora do catálogo")
    start=time.monotonic()
    try:
        data=collect(name)
    except (OSError,ValueError,KeyError,subprocess.SubprocessError):
        data={"indisponivel":"falha, permissão insuficiente ou timeout"}
    append_audit(LOG,str(os.getuid()),"bancada."+name,
                 "indisponivel" if "indisponivel" in data else "ok",
                 {"duracao_ms":round((time.monotonic()-start)*1000)})
    return data


def report():
    folder=LOG.parent/"relatorios"
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    data={key:run(key) for key in CATALOG}
    path=folder/(os.urandom(8).hex()+".json")
    with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w") as out:
        json.dump({"utc":time.strftime("%FT%TZ",time.gmtime()),"sondas":data},out,indent=2)
    return path


def panel():
    favorites=set()
    while True:
        print("\n  LAZARUS OS   //   BANCADA   •   sondas e ações locais")
        for key,label in CATALOG.items():
            print(" *" if key in favorites else "  ",f"{key:13}",label)
        print("  ?texto buscar   +nome favorito   * favoritos   exportar")
        print("  oficina   bootnext   resgate   perfis   ssh   0 voltar")
        key=input("  Bancada > ").strip().lower()
        if key in ("","0"):
            return
        if key.startswith("+") and key[1:] in CATALOG:
            favorites.symmetric_difference_update([key[1:]])
            continue
        if key=="ssh":
            summary={k:run(k) for k in ("placa","energia","volumes","redelocal")}
            def record(status):
                append_audit(LOG,str(os.getuid()),"bancada.ssh",status,{})
            try:
                remote.manual((json.dumps(summary,sort_keys=True)+"\n").encode(),record)
            except (OSError,ValueError,subprocess.SubprocessError):
                record("indisponivel")
                print("SSH indisponível. Confira a rede, o pacote e a chave pública.")
        elif key=="perfis":
            foreign.manual()
        elif key=="resgate":
            recovery.acquire()
        elif key=="bootnext":
            nextboot.manual()
        elif key=="oficina":
            workshop.manual()
        elif key=="exportar":
            print("Relatório local",report())
        elif key.startswith("?") or key=="*":
            def norm(s):
                return unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower()
            for k,v in CATALOG.items():
                if (k in favorites if key=="*" else norm(key[1:]) in norm(k+" "+v)):
                    print(k,v)
        elif key in CATALOG:
            print(json.dumps(run(key),ensure_ascii=False,indent=2))
        else:
            print("Sonda desconhecida.")
        input("  Enter para continuar ")

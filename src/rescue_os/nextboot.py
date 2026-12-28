"""One-shot boot selection. No entry creation, deletion or BootOrder edits."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import time

from rescue_os.core import append_audit

EFI=Path("/sys/firmware/efi/efivars")
GUID="-8be4df61-93ca-11d2-aa0d-00e098032b8c"
LOG=Path.home()/".local/state/rescue-os/audit.jsonl"


def require(ok):
    if not ok:
        raise ValueError("BootNext bloqueado. Confira Live, entradas ativas, alvo e checkpoint.")


def snapshot():
    def data(name):
        raw=(EFI/(name+GUID)).read_bytes()
        require(len(raw)>4)
        return raw[4:]
    order=data("BootOrder")
    require(len(order)%2==0)
    entries={}
    for i in range(0,len(order),2):
        key=f"{int.from_bytes(order[i:i+2],'little'):04X}"
        entry=data("Boot"+key)
        require(len(entry)>=8)
        if entry[0]&1:
            entries[key]=hashlib.sha256(entry).hexdigest()
    try:
        raw=data("BootNext")
        require(len(raw)==2)
        current=f"{int.from_bytes(raw,'little'):04X}"
        require(current in entries)
    except FileNotFoundError:
        current=None
    return {"order":order.hex(),"entries":entries,"next":current}


def live():
    return (os.geteuid()!=0 and Path("/run/live/medium").is_mount()
            and "boot=live" in Path("/proc/cmdline").read_text().split()
            and EFI.is_mount() and os.isatty(0) and os.ttyname(0)=="/dev/tty1")


def change(value):
    require(live())
    require(value is None or re.fullmatch("[0-9A-F]{4}",value))
    args=["-N"] if value is None else ["-n",value]
    subprocess.run(["/usr/bin/sudo","-n","/usr/bin/efibootmgr",*args],
                   check=True,capture_output=True,timeout=10,cwd="/",
                   env={"PATH":"/usr/sbin:/usr/bin:/sbin:/bin","LC_ALL":"C"})


def select(before,target,confirm=input,*,restore=False):
    require(live() and snapshot()==before and (target in before["entries"] or (restore and target is None)) and target!=before["next"])
    code=secrets.token_hex(4)
    start=time.monotonic()
    print("NVRAM da máquina em uso. Uma inicialização. BootOrder permanece igual.")
    print("BootNext",before["next"],"->",target,"• não reinicia automaticamente")
    if confirm(f"Digite {code} para autorizar ou Enter para cancelar > ")!=code or time.monotonic()-start>300:
        append_audit(LOG,str(os.getuid()),"BootNext","cancelado",{})
        return
    require(snapshot()==before)
    checkpoint=secrets.token_hex(8)
    LOG.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with os.fdopen(os.open(LOG.parent/(checkpoint+".boot"),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w") as out:
        json.dump({"before":before,"target":target},out)
        out.flush()
        os.fsync(out.fileno())
    print("Checkpoint",checkpoint)
    append_audit(LOG,str(os.getuid()),"BootNext","checkpoint",{"id":checkpoint})
    require(snapshot()==before)
    try:
        change(target)
        require(snapshot()==dict(before,next=target))
    except (ValueError,OSError,subprocess.SubprocessError):
        status="revisao_manual"
        try:
            observed=snapshot()
            if observed==dict(before,next=target):
                change(before["next"])
                require(snapshot()==before)
                status="revertido"
            elif observed==before:
                status="inalterado"
        finally:
            append_audit(LOG,str(os.getuid()),"BootNext",status,{"id":checkpoint})
        raise
    append_audit(LOG,str(os.getuid()),"BootNext","verificado",{"id":checkpoint})


def manual(expected=None):
    require(live())
    state=snapshot()
    if expected is not None:
        require(expected==state)
    subprocess.run(["/usr/bin/efibootmgr"],check=True,timeout=10)
    print("Ativas",*state["entries"])
    target=input("Entrada hexadecimal, voltar <checkpoint> ou Enter para sair > ").strip()
    if target.startswith("voltar "):
        token=target.split()[-1]
        require(re.fullmatch("[0-9a-f]{16}",token))
        file=LOG.parent/(token+".boot")
        require(file.is_file() and not file.is_symlink() and file.stat().st_size<65536)
        data=json.loads(file.read_text())
        require(state==dict(data["before"],next=data["target"]))
        return select(state,data["before"]["next"],restore=True)
    target=target.upper()
    if target:
        select(state,target)

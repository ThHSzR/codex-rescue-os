"""Restore a missing ESP only in a synthetic GPT fixture, then boot it."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

efi=runpy.run_path(str(Path(__file__).with_name("efi-lab.py")))
MIB=1024**2
ESP=64*MIB
CONTROL=68*MIB
TYPE="C12A7328-F81F-11D2-BA4B-00A0C93EC93B"


def run(*args,data=None):
    return subprocess.run(args,input=data,capture_output=True,timeout=40,check=True).stdout


def table(path):
    return json.loads(run("sfdisk","--json",path))["partitiontable"]


def require(ok):
    if not ok:
        raise ValueError("Unexpected fixture state")


def rebuild(root,expected):
    disk=root/"disk.img"
    backup=root/"esp.fat"
    original=table(disk)
    require(original==expected and len(original["partitions"])==1)
    require(original["partitions"][0]["start"]*512==CONTROL)
    require(backup.stat().st_size==ESP)
    run("fsck.fat","-n",backup)
    require(run("mtype","-i",backup,"::/EFI/BOOT/BOOTX64.EFI")==(root/"loader").read_bytes())
    with disk.open("rb") as f:
        f.seek(MIB)
        for _ in range(64):
            require(f.read(MIB)==bytes(MIB))
    stage=root/"stage.img"
    shutil.copyfile(disk,stage)
    run("sfdisk","--append","--wipe","never","--wipe-partitions","never",stage,
        data=f"start=2048,size={ESP//512},type={TYPE}\n".encode())
    with stage.open("r+b") as f,backup.open("rb") as source:
        f.seek(MIB)
        shutil.copyfileobj(source,f)
        f.flush()
        os.fsync(f.fileno())
    current=table(stage)
    parts=current["partitions"]
    require(current["id"]==original["id"] and len(parts)==2)
    require(parts[0]==dict(original["partitions"][0],node=str(stage)+"1"))
    require((parts[1]["start"],parts[1]["size"],parts[1]["type"].upper())==(2048,ESP//512,TYPE))
    with stage.open("rb") as new,disk.open("rb") as old,backup.open("rb") as source:
        new.seek(MIB)
        for _ in range(64):
            require(new.read(MIB)==source.read(MIB))
        old.seek(MIB+ESP)
        require(old.read(14*MIB)==new.read(14*MIB))
    run("sfdisk","--verify",stage)
    require(b"No problems found" in run("sgdisk","-v",stage))
    stage.replace(disk)


def lab(root):
    cfg=root/"grub.cfg"
    cfg.write_text("serial --unit=0 --speed=115200\nterminal_output serial\necho "+efi["MARKER"].decode()+"\nsleep 5\nhalt\n")
    run("grub-mkstandalone","-O","x86_64-efi","--locales=","--fonts=",
        "--modules=serial sleep halt","-o",root/"loader","boot/grub/grub.cfg="+str(cfg))
    backup=root/"esp.fat"
    run("mkfs.fat","-F","32","-C",backup,str(ESP//1024))
    run("mmd","-i",backup,"::/EFI","::/EFI/BOOT")
    run("mcopy","-i",backup,root/"loader","::/EFI/BOOT/BOOTX64.EFI")
    disk=root/"disk.img"
    with disk.open("xb") as stream:
        stream.truncate(80*MIB)
    run("sfdisk",disk,data=f"label: gpt\nstart={CONTROL//512},size=16384,type=L\n".encode())
    expected=table(disk)
    with disk.open("r+b") as f:
        f.seek(CONTROL)
        f.write(b"control data")
        f.seek(MIB)
        f.write(b"occupied")
    try:
        rebuild(root,expected)
    except ValueError:
        require(table(disk)==expected)
        with disk.open("r+b") as f:
            f.seek(MIB)
            require(f.read(8)==b"occupied")
            f.seek(MIB)
            f.write(bytes(8))
    else:
        raise ValueError("Accepted occupied space")
    checkpoint=root/"checkpoint"
    shutil.copyfile(disk,checkpoint)
    for phase,target in (("missing_esp","firmware"),("restored_esp","marker"),("rollback","firmware")):
        if phase=="restored_esp":
            rebuild(root,expected)
        elif phase=="rollback":
            checkpoint.replace(disk)
            require(table(disk)==expected)
        with disk.open("rb") as f:
            f.seek(CONTROL)
            require(f.read(12)==b"control data")
        result=efi["boot"](root,phase,raw=True)
        print(json.dumps(dict(phase=phase,result=result,control=True,occupied_rejected=True)),flush=True)
        require(result==target)


if __name__=="__main__":
    if not os.getuid() or len(sys.argv)!=1:
        raise SystemExit("Run without arguments as a normal user")
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as tmp:
        lab(Path(tmp))

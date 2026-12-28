"""Local-only acquisition using an operator-mounted destination. No raw writes."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import subprocess
import time

from rescue_os.core import append_audit

DEST=Path("/mnt/rescue-backup")
LOG=Path.home()/".local/state/rescue-os/audit.jsonl"


def guard(ok):
    if not ok:
        raise ValueError("Origem, espaço livre ou destino de backup incompatível")


def inventory():
    raw=subprocess.check_output(["lsblk","-Jbpo","NAME,TYPE,MAJ:MIN,SIZE,MOUNTPOINTS"],
                                text=True,timeout=8)
    return json.loads(raw)["blockdevices"]


def flatten(disk):
    yield disk
    for child in disk.get("children",[]):
        yield from flatten(child)


def sources():
    guard(DEST.resolve()==DEST and DEST.is_mount() and os.access(DEST,os.W_OK))
    st=DEST.stat()
    target=f"{os.major(st.st_dev)}:{os.minor(st.st_dev)}"
    disks=inventory()
    roots=[disk for disk in disks if any(d["maj:min"]==target for d in flatten(disk))]
    guard(len(roots)==1 and roots[0]["type"]=="disk")
    found=[]
    for disk in disks:
        if disk["type"]!="disk" or disk==roots[0]:
            continue
        if any(any(d["mountpoints"]) or d["type"] not in ("disk","part") for d in flatten(disk)):
            continue
        found.append((disk["name"],disk["maj:min"],disk["size"],target))
    return found


def open_source(name):
    try:
        return os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_EXCL)
    except PermissionError:
        from gi.repository import Gio, GLib
        guard(re.fullmatch(r"/dev/(sd[a-z]+|nvme[0-9]+n[0-9]+|mmcblk[0-9]+)",name))
        bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
        reply,fds=bus.call_with_unix_fd_list_sync(
            "org.freedesktop.UDisks2","/org/freedesktop/UDisks2/block_devices/"+Path(name).name,
            "org.freedesktop.UDisks2.Block","OpenForBackup",GLib.Variant("(a{sv})",({},)),
            None,Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,90000,None,None)
        return fds.get(reply.unpack()[0])


def acquire(confirm=input):
    guard(shutil.which("ddrescue") and shutil.which("ddrescuelog"))
    disks=sources()
    for i,(name,_,size,_) in enumerate(disks,1):
        print(i,name,size,"bytes")
    choice=input("Origem desmontada por número ou Enter para cancelar > ")
    if not choice:
        return
    guard(choice.isdecimal() and 1<=int(choice)<=len(disks))
    selected=disks[int(choice)-1]
    name,dev,size,target=selected
    guard(size>0 and shutil.disk_usage(DEST).free>size+64*1024**2)
    try:
        fd=open_source(name)
    except Exception as error:
        raise ValueError("Abertura somente leitura indisponível") from error
    try:
        st=os.fstat(fd)
        guard(stat.S_ISBLK(st.st_mode) and dev==f"{os.major(st.st_rdev)}:{os.minor(st.st_rdev)}")
        guard(os.lseek(fd,0,os.SEEK_END)==size)
        os.lseek(fd,0,os.SEEK_SET)
        token=secrets.token_hex(8)
        folder=DEST/token
        print("Cópia integral de",name,"para",folder,"• pode levar horas e conter dados pessoais.")
        code=secrets.token_hex(4)
        start=time.monotonic()
        if confirm(f"Autorize com {code} ou Enter para cancelar > ")!=code or time.monotonic()-start>300:
            return
        guard(selected in sources())
        folder.mkdir(mode=0o700)
        guard(folder.resolve()==folder and folder.stat().st_dev==DEST.stat().st_dev
              and folder.stat().st_uid==os.getuid() and folder.stat().st_mode&0o077==0)
        image=folder/"disk.img"
        log=folder/"map"
        append_audit(LOG,str(os.getuid()),"resgate","inicio",{"id":token})
        try:
            subprocess.run(["ddrescue","-n",f"/proc/self/fd/{fd}",str(image),str(log)],
                           pass_fds=(fd,),check=True)
            subprocess.run(["ddrescuelog","-D",str(log)],check=True,timeout=30)
            guard(image.is_file() and image.stat().st_size==size)
            with image.open("rb") as f:
                os.fsync(f.fileno())
                digest=hashlib.file_digest(f,"sha256").hexdigest()
            with (folder/"SHA256SUMS").open("x") as out:
                out.write(digest+"  disk.img\n")
        except (OSError,subprocess.SubprocessError,ValueError,KeyboardInterrupt):
            append_audit(LOG,str(os.getuid()),"resgate","incompleto",{"id":token})
            raise
        append_audit(LOG,str(os.getuid()),"resgate","mapa_completo",{"id":token})
        print("Mapa concluído. SHA-256 da imagem",digest)
    finally:
        os.close(fd)


def health():
    if not shutil.which("smartctl"):
        return {"indisponivel":"smartctl ausente"}
    results=[]
    for row in inventory():
        if row["type"]!="disk" or not re.fullmatch(r"/dev/(?:sd[a-z]+|nvme\d+n\d+)",row["name"]):
            continue
        result=subprocess.run(["smartctl","-n","standby","-j","-H","-A",row["name"]],
                              capture_output=True,text=True,timeout=8)
        try:
            data=json.loads(result.stdout)
        except ValueError:
            data={}
        results.append({"status":result.returncode,"saudavel":data.get("smart_status",{}).get("passed"),
                        "temperatura":data.get("temperature",{}).get("current"),
                        "erros_midia":data.get("nvme_smart_health_information_log",{}).get("media_errors")})
        if len(results)>=4:
            break
    if not any(d["saudavel"] is not None for d in results):
        return {"indisponivel":"sem estado SMART legível","resultados":results}
    return {"resultados":results}

"""Offline volume inspection and verified export. Never follows customer symlinks."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import time

from rescue_os.core import append_audit

ROOT=Path("/mnt/rescue-target")
DEST=Path("/mnt/rescue-backup")
LOG=Path.home()/".local/state/rescue-os/audit.jsonl"


def require(ok):
    if not ok:
        raise ValueError("Confira montagem, permissões, identidade, espaço e integridade dos dados")


def regular(root,rel):
    path=root/rel
    require(path.is_relative_to(root) and path.resolve()==path)
    st=path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_dev==root.stat().st_dev)
    return path


def probe(root):
    def status(name,magic=None):
        try:
            p=regular(root,name)
            if not p.stat().st_size:
                return "vazio"
            if magic:
                with p.open("rb") as f:
                    return "assinatura presente" if f.read(len(magic))==magic else "assinatura inesperada"
            return "presente"
        except FileNotFoundError:
            return "ausente"
        except (OSError,ValueError,RuntimeError):
            return "inconclusivo"
    data={name:status(name,magic) for name,magic in (
        ("Windows/System32/config/SYSTEM",b"regf"),("Windows/System32/config/SOFTWARE",b"regf"),
        ("Windows/System32/winload.efi",b"MZ"),("Windows/Boot/EFI/bootmgfw.efi",b"MZ"),
        ("EFI/Microsoft/Boot/bootmgfw.efi",b"MZ"),("EFI/Microsoft/Boot/BCD",b"regf"),
        ("Boot/BCD",b"regf"),("hiberfil.sys",None),("EFI/BOOT/BOOTX64.EFI",b"MZ"),
        ("boot/grub/grub.cfg",None),("etc/fstab",None),("var/lib/dpkg/status",None),
        ("etc/resolv.conf",None),("etc/hosts",None))}
    if data["etc/fstab"]=="presente":
        p=regular(root,"etc/fstab")
        with p.open("rb") as f:
            content=f.read(262145)
        if len(content)<=262144:
            rows=[s.partition(b"#")[0].split() for s in content.splitlines()]
            data["fstab_linhas_suspeitas"]=sum(bool(r) and not 4<=len(r)<=6 for r in rows)
            data["fstab_raizes"]=sum(len(r)>1 and r[1]==b"/" for r in rows)
    boot=root/"boot"
    if boot.is_dir() and boot.resolve()==boot and boot.stat().st_dev==root.stat().st_dev:
        kernels=[p.name[8:] for p in boot.glob("vmlinuz-*") if not p.is_symlink() and p.is_file()]
        data["kernels"]=len(kernels)
        data["sem_initrd_debian"]=sum(not (boot/("initrd.img-"+k)).is_file() for k in kernels)
    return data


def inspect():
    if not ROOT.is_mount() or ROOT.resolve()!=ROOT:
        return {"indisponivel":"monte o volume offline em /mnt/rescue-target"}
    return probe(ROOT)


def visit(root):
    device=root.stat().st_dev
    def walk(folder):
        for p in sorted(folder.iterdir()):
            st=p.lstat()
            if st.st_dev!=device or p.is_symlink() or p.is_mount():
                yield p,None
            elif stat.S_ISDIR(st.st_mode):
                yield from walk(p)
            elif stat.S_ISREG(st.st_mode):
                yield p,st
            else:
                yield p,None
    yield from walk(root)


def copy_verified(source,target,identity=None):
    require(source.resolve()==source and source.is_dir() and not target.exists())
    require(not target.resolve().is_relative_to(source))
    target.mkdir(mode=0o700)
    require(target.stat().st_mode&0o077==0)
    files=target/"dados"
    files.mkdir(mode=0o700)
    count=total=skipped=0
    with (target/"manifesto.jsonl").open("x",encoding="utf8") as manifest:
        for p,st in visit(source):
            if st is None:
                skipped+=1
                continue
            if identity:
                identity()
            rel=p.relative_to(source)
            require(p.resolve()==p)
            out=files/rel
            out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            require(out.resolve()==out and out.parent.stat().st_dev==target.stat().st_dev)
            require(shutil.disk_usage(target).free>st.st_size+1048576)
            digest=hashlib.sha256()
            with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as src:
                first=os.fstat(src.fileno())
                require(os.path.samestat(first,st) and stat.S_ISREG(first.st_mode))
                with out.open("xb") as dst:
                    while chunk:=src.read(1024*1024):
                        digest.update(chunk)
                        dst.write(chunk)
                    dst.flush()
                    os.fsync(dst.fileno())
                end=os.fstat(src.fileno())
                require(end.st_mtime_ns==st.st_mtime_ns and end.st_size==st.st_size==out.stat().st_size)
            with out.open("rb") as f:
                require(hashlib.file_digest(f,"sha256").digest()==digest.digest())
            manifest.write(json.dumps([str(rel),st.st_size,digest.hexdigest()])+"\n")
            count+=1
            total+=st.st_size
        manifest.flush()
        os.fsync(manifest.fileno())
    require(count>0)
    if identity:
        identity()
    result={"arquivos":count,"bytes":total,"ignorados":skipped}
    with (target/"resultado.json").open("x") as f:
        json.dump(result,f)
        f.flush()
        os.fsync(f.fileno())
    return result


def verify(folder):
    require(folder.resolve()==folder)
    result=json.loads(regular(folder,"resultado.json").read_text())
    seen=set()
    size=0
    with regular(folder,"manifesto.jsonl").open() as rows:
        for row in rows:
            name,n,digest=json.loads(row)
            require(name not in seen and not Path(name).is_absolute() and ".." not in Path(name).parts)
            seen.add(name)
            path=regular(folder/"dados",name)
            with path.open("rb") as f:
                require(path.stat().st_size==n and hashlib.file_digest(f,"sha256").hexdigest()==digest)
            size+=n
    require(len(seen)==result["arquivos"]>0 and size==result["bytes"])
    return result


def manual():
    require(DEST.is_mount() and DEST.resolve()==DEST)
    action=input("Copiar perfil ou verificar <ID> > ").strip()
    if action.startswith("verificar "):
        token=action.split()[-1]
        require(re.fullmatch("[a-f0-9]{16}",token))
        print(verify(DEST/token))
        return
    if action!="copiar":
        return
    require(ROOT.is_mount() and ROOT.resolve()==ROOT and os.statvfs(ROOT).f_flag&os.ST_RDONLY)
    devices=ROOT.stat().st_dev,DEST.stat().st_dev
    require(devices[0]!=devices[1])
    profiles=[]
    for location in ("Users","home"):
        folder=ROOT/location
        if folder.resolve()==folder and folder.is_dir() and folder.stat().st_dev==devices[0]:
            profiles.extend(p for p in folder.iterdir() if not p.is_symlink() and p.is_dir()
                            and p.stat().st_dev==devices[0] and not p.is_mount())
    for i,path in enumerate(profiles,1):
        print(i,ascii(str(path)))
    answer=input("Número do perfil ou Enter para sair > ")
    if not answer:
        return
    require(answer.isdecimal() and 1<=int(answer)<=len(profiles))
    source=profiles[int(answer)-1]
    ino=source.stat().st_ino
    def identity():
        require(ROOT.is_mount() and DEST.is_mount() and source.resolve()==source
                and source.stat().st_ino==ino and os.statvfs(ROOT).f_flag&os.ST_RDONLY
                and (source.stat().st_dev,DEST.stat().st_dev)==devices)
    token=secrets.token_hex(8)
    print(ascii(str(source)),"→",DEST/token)
    print("Dados pessoais sem criptografia. Use outro disco físico confiável. Links e montagens serão pulados.")
    code=secrets.token_hex(4)
    start=time.monotonic()
    if input(f"Digite {code} para copiar > ")!=code or time.monotonic()-start>=300:
        return
    identity()
    append_audit(LOG,str(os.getuid()),"perfil","inicio",{"id":token})
    try:
        result=copy_verified(source,DEST/token,identity)
    except BaseException:
        append_audit(LOG,str(os.getuid()),"perfil","incompleto",{"id":token})
        raise
    append_audit(LOG,str(os.getuid()),"perfil","verificado",{"id":token,**result})
    print(result)

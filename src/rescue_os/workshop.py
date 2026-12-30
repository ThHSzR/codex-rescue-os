"""Operator-staged repairs on private regular files. Never accepts a device path."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import tempfile
import time

from rescue_os.core import append_audit
if __package__:
    from . import partition, bootfiles
else:
    import partition, bootfiles

TOOLS_PATH="/usr/sbin:/usr/bin:/sbin:/bin:"+str(Path.home()/".rescue/toolkit/bin")


ROOT = Path.home()/".local/state/rescue-os/oficina"
LOG = ROOT.parent/"audit.jsonl"
TARGET = {"quarentena":"amostra.bin",**bootfiles.FILES,**dict.fromkeys(partition.ACTIONS,"disk.img"),"grub":"grub.cfg","gpt":"disk.img","ext":"volume.ext4","fat":"volume.fat","exfat":"volume.exfat"}
LIMIT = 256 * 1024**2


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def private():
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    st=ROOT.lstat()
    check(ROOT.resolve()==ROOT and st.st_uid==os.getuid() and not st.st_mode&0o077,
          "A oficina deve ser privada (0700) e sem links")


def read(name):
    path=ROOT/name
    st=path.lstat()
    check(path.parent==ROOT and path.resolve()==path and stat.S_ISREG(st.st_mode)
          and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022
          and 0<st.st_size<=LIMIT,"Use arquivo regular privado de até 256 MiB")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as stream:
        check(os.path.samestat(st,os.fstat(fd)),"Alvo substituído")
        data=stream.read(LIMIT+1)
        check(len(data)==st.st_size,"Tamanho alterado")
        return data


def sha(data):
    return hashlib.sha256(data).hexdigest()


def cmd(*args,stdin=None,allowed=(0,)):
    result=subprocess.run(args,input=stdin,capture_output=True,timeout=45,
                          env={"PATH":TOOLS_PATH,"LC_ALL":"C"})
    check(result.returncode in allowed, f"{args[0]} retornou {result.returncode}")
    return result.stdout


def geometry(path):
    table=json.loads(cmd("sfdisk","--json",str(path)))["partitiontable"]
    check(table["label"]=="gpt" and table["sectorsize"]==512,"Requer GPT de 512 bytes")
    parts=table["partitions"]
    check(len(parts)==1 and parts[0]["node"]==str(path)+"1","Requer partição única número 1")
    p=parts[0]
    check(p["size"]>0 and p["start"]>=table["firstlba"] and
          p["start"]+p["size"]<=table["lastlba"]+1,"Geometria inválida")
    return table,p


def indicators():
    path=ROOT/"indicadores.sha256"
    check(path.lstat().st_size<=1024*1024,"Lista excede 1 MiB")
    data=read(path.name)
    rows=data.splitlines()
    check(0<len(rows)<=16000 and all(re.fullmatch(rb"[a-fA-F0-9]{64}",row) for row in rows),
          "Use um SHA-256 hexadecimal por linha")
    return sha(data),{row.decode().lower() for row in rows}


def triage():
    private()
    _,known=indicators()
    sample=read("amostra.bin")
    return {"indicadores_unicos":len(known),"coincidencia_exata":sha(sample) in known,
            "escopo":"uma cópia. Ausência de correspondência não prova segurança"}


def inspect(action):
    private()
    check(action in TARGET,"Operação desconhecida")
    data=read(TARGET[action])
    stamp={"alvo":sha(data)}
    if action=="quarentena":
        stamp["lista"],known=indicators()
        check(stamp["alvo"] in known,"Amostra fora da lista de indicadores")
        check(not data.startswith(b"LAZARUS:QUARANTINE:"),"Cópia já isolada")
    if action in bootfiles.FILES:
        source=read(TARGET[action]+".good")
        check(source!=data,"Arquivos já são iguais")
        stamp.update(origem=sha(source),**bootfiles.validate(action,source))
    if action in partition.ACTIONS:
        stamp.update(partition.plan(action,ROOT/TARGET[action],data,read,cmd))
    if action=="grub":
        stamp["origem"]=sha(read("grub.cfg.good"))
    if action=="gpt":
        destination=int(read("setor.txt").decode("ascii").strip())
        table,p=geometry(ROOT/TARGET[action])
        check(destination%2048==0 and destination>=table["firstlba"]
              and destination+p["size"]<=table["lastlba"]+1
              and abs(destination-p["start"])>=p["size"],"Destino inválido ou sobreposto")
        check(not any(data[destination*512:(destination+p["size"])*512]),"Destino contém dados")
        stamp.update(setor=destination,anterior=p["start"],tamanho=p["size"])
    return stamp


CHECKS = {
    "fat": ("fsck.fat","-n"), "ext4": ("e2fsck","-fn"),
    "ntfs": ("ntfsfix","-n"), "exfat": ("fsck.exfat","-n"),
    "xfs": ("xfs_repair","-n","-f"), "btrfs": ("btrfs","check","--readonly")
}


def scan():
    private()
    results={}
    for fs,argv in CHECKS.items():
        name="volume."+fs
        try:
            data=read(name)
            with tempfile.TemporaryDirectory(dir=ROOT) as folder:
                path=Path(folder)/"volume"
                save(path,data)
                cmd(*argv,str(path))
                check(path.read_bytes()==data,"Verificador alterou a cópia temporária")
            results[fs]="verificador retornou zero"
        except FileNotFoundError:
            if (ROOT/name).exists():
                results[fs]="ferramenta ausente"
        except (OSError,ValueError,subprocess.SubprocessError):
            results[fs]="falha ou estado inconclusivo"
    return results or {"indisponivel":"nenhuma imagem na oficina"}


def offers():
    plans={}
    for action in TARGET:
        try:
            plans[action]=inspect(action)
        except (OSError,ValueError,KeyError,UnicodeError,subprocess.SubprocessError):
            continue
    return plans


def transform(action,path,stamp):
    if action=="quarentena":
        check(sha(path.read_bytes())==stamp["alvo"],"Cópia divergente")
        path.write_bytes(b"LAZARUS:QUARANTINE:"+stamp["alvo"].encode()+b"\n")
        return
    if action in bootfiles.FILES:
        source=read(TARGET[action]+".good")
        check(sha(source)==stamp["origem"],"Backup alterado")
        bootfiles.validate(action,source)
        path.write_bytes(source)
        bootfiles.external(action,path,cmd)
        check(path.read_bytes()==source,"Cópia divergente")
        return
    if action in partition.ACTIONS:
        return partition.apply(action,path,stamp,cmd)
    if action=="grub":
        source=read("grub.cfg.good")
        check(sha(source)==stamp["origem"] and b"menuentry" in source,"Backup inválido")
        path.write_bytes(source)
        cmd("grub-script-check",str(path))
    elif action in ("fat","exfat"):
        tool=CHECKS[action][0]
        cmd(tool,"-a" if action=="fat" else "-p",str(path),allowed=(0,1))
        cmd(tool,"-n",str(path))
        detected=cmd("blkid","-p","-o","value","-s","TYPE",str(path)).strip()
        check(detected==(b"vfat" if action=="fat" else b"exfat"),"Sistema de arquivos divergente")
    elif action=="ext":
        cmd("e2fsck","-fp",str(path),allowed=(0,1))
        cmd("e2fsck","-fn",str(path))
        cmd("dumpe2fs","-h",str(path))
    elif action=="gpt":
        before,p=geometry(path)
        data=path.read_bytes()
        start=stamp["anterior"]*512
        size=stamp["tamanho"]*512
        dest=stamp["setor"]*512
        check(p["start"]*512==start and p["size"]*512==size,"Geometria mudou")
        with path.open("r+b") as out:
            out.seek(dest)
            out.write(data[start:start+size])
            out.seek(start)
            out.write(bytes(size))
        cmd("sfdisk","--no-reread","--no-tell-kernel","--wipe","never","--wipe-partitions",
            "never","-N","1",str(path),stdin=f"start={stamp['setor']}, size={p['size']}\n".encode())
        after,q=geometry(path)
        check(after["id"]==before["id"] and q==dict(p,start=stamp["setor"]),"Metadados divergentes")
        check(b"No problems found" in cmd("sgdisk","-v",str(path)),"GPT inconsistente")
        check(path.read_bytes()[dest:dest+size]==data[start:start+size],"Conteúdo divergente")
    else:
        raise ValueError("Ação inválida")


def save(path,data):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def sync_folder():
    fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def validate_installed(path,expected):
    with path.open("rb") as stream:
        check(hashlib.file_digest(stream,"sha256").hexdigest()==sha(expected),
              "Hash final divergente")


def commit(action,stamp,confirm=input,undo=None):
    private()
    check(action in TARGET,"Operação desconhecida")
    name=TARGET[action]
    path=ROOT/name
    old=read(name)
    check(sha(old)==stamp["alvo"],"Alvo alterado")
    if undo is not None:
        check(re.fullmatch("[0-9a-f]{16}",undo),"Checkpoint inválido")
        meta=json.loads(read(undo+".json"))
        restored=read(undo+".bak")
        check(meta=={"acao":action,"antes":sha(restored),"depois":sha(old)},"Checkpoint divergente")
    else:
        check(inspect(action)==stamp,"Plano alterado")
    code=secrets.token_hex(4)
    started=time.monotonic()
    print("Somente arquivo de trabalho",path,"\n",stamp)
    print("Restaurar "+undo if undo else {"quarentena":"Isolar a cópia em checkpoint privado sem execução e substituir por recibo",**partition.ACTIONS,**dict.fromkeys(bootfiles.FILES,"Substituir cópia pelo backup .good revisado. Confira origem e compatibilidade."),"fat":"Corrigir FAT na cópia","exfat":"Corrigir exFAT na cópia","grub":"Substituir configuração pela cópia revisada",
          "gpt":"Mover partição e limpar os setores de origem na cópia",
          "ext":"Corrigir sistema ext na cópia com e2fsck -p"}[action])
    answer=confirm(f"Digite {code} para autorizar ou Enter para cancelar > ")
    if answer!=code or time.monotonic()-started>=300:
        append_audit(LOG,str(os.getuid()),"oficina."+action,"cancelado",{})
        return None
    check(read(name)==old and (undo is not None or inspect(action)==stamp),"Alvo ou plano alterado")
    token=secrets.token_hex(8)
    save(ROOT/(token+".bak"),old)
    check(read(token+".bak")==old,"Checkpoint não confere")
    append_audit(LOG,str(os.getuid()),"oficina."+action,"checkpoint",{"id":token})
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        copy=Path(folder)/"target.img"
        save(copy,restored if undo else old)
        installed=False
        try:
            if undo is None:
                transform(action,copy,stamp)
            new=copy.read_bytes()
            check(len(new)<=LIMIT and new,"Resultado inválido")
            save(ROOT/(token+".json"),json.dumps(dict(acao=action,antes=sha(old),depois=sha(new))).encode())
            with copy.open("rb") as f:
                os.fsync(f.fileno())
            sync_folder()
            check(read(name)==old,"Alvo alterado durante validação")
            os.replace(copy,path)
            installed=True
            sync_folder()
            validate_installed(path,new)
        except BaseException:
            status="falha"
            try:
                if installed:
                    status="revisao_manual"
                    check(read(name)==new,"Mudança concorrente. Preserve o checkpoint.")
                    check(read(token+".bak")==old,"Checkpoint divergente")
                    save(copy,old)
                    check(read(name)==new,"Alvo mudou antes do retorno")
                    os.replace(copy,path)
                    sync_folder()
                    check(read(name)==old,"Falha de restauração")
                    status="revertido"
            finally:
                append_audit(LOG,str(os.getuid()),"oficina."+action,status,{"id":token})
            raise
    append_audit(LOG,str(os.getuid()),"oficina."+action,"restaurado" if undo else "validado",{"id":token})
    print("Checkpoint",token)
    return token


def manual():
    private()
    print("Arquivos de trabalho em",ROOT)
    print("grub.cfg + grub.cfg.good | disk.img + setor.txt | volume.ext4, .fat, .exfat")
    print("Somente cópias. Nenhum disco físico será atualizado.")
    print("disk.img • novagpt ou novambr exigem imagem vazia. recuperargpt usa o espelho.")
    print("gpt e mbr usam setor.txt. ampliar usa tamanho.txt (tamanho final em setores).")
    print("quarentena • amostra.bin e indicadores.sha256. O retorno recupera os bytes, sem execução.")
    print("Backup revisado com sufixo .good",bootfiles.FILES)
    choice=input("Ação ("+", ".join(TARGET)+") ou voltar <ação> <checkpoint> > ").split()
    if len(choice)==1 and choice[0] in TARGET:
        commit(choice[0],inspect(choice[0]))
    elif len(choice)==3 and choice[0]=="voltar" and choice[1] in TARGET:
        commit(choice[1],{"alvo":sha(read(TARGET[choice[1]]))},undo=choice[2])

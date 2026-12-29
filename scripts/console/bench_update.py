"""Migrate the user console of a stage 24 Kingston. Run as the Live UID."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
BACKUP=ROOT/"work/bench25-backup"
OLD={
    'menu':'3fd380b10e098422091ec0eef3c785766adacb74cbc85d6f9b02854af9522dd6',
    'orchestrator':'0341976beae09d2db86ff2f83681694a9b57e14b4bd1fdf241ce19c7600cc5a9',
    'planner':'370dd7ca3c54bbf026331b9ef0e850dd28c5254b3a234b417cbba571d9520156',
}
MODULES=["partition","offline","workshop","nextboot","recovery","bench",*OLD]


def require(ok):
    if not ok:
        raise ValueError("Destino, versão ou montagem incompatível")


def check(path,root):
    require(path.resolve()==path and path.parent.stat().st_dev==root.stat().st_dev
            and path.parent.stat().st_uid==os.getuid())
    if not path.exists():
        require(not path.is_symlink())
        return None
    st=path.lstat()
    require(path.is_file() and st.st_nlink==1 and st.st_uid==os.getuid()
            and st.st_size<1048576 and st.st_dev==root.stat().st_dev)
    return path.read_bytes()


def replace(path,data):
    if data is None:
        path.unlink()
        return
    fd,name=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data)
            f.flush()
            os.fsync(fd)
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)


def main(mode):
    require(mode in ("install","verify","restore") and os.getuid()!=0)
    part=Path(next(x[5:] for x in (ROOT/"scripts/install-menu.sh").read_text().splitlines() if x.startswith("part=")))
    def query(*args):
        return subprocess.check_output(args,text=True).strip()
    disk=Path(str(part).removesuffix("-part3")).resolve(strict=True)
    require(part.is_block_device() and query("lsblk","-bdno","SIZE,RM,TRAN,MODEL",disk).split()==
            ["15483273216","1","usb","DataTraveler","2.0"])
    require(query("lsblk","-bdno","PKNAME,START,SIZE,FSTYPE,LABEL",part).split()==
            [disk.name,"3983360","13443792896","ext4","RESCUE-PERSIST"])
    root=Path(query("findmnt","-rn","-S",part.resolve(),"-o","TARGET"))
    require(root.is_mount() and root.stat().st_dev==part.stat().st_rdev)
    home=root/"rw/home/user"
    changes=[]
    for module in MODULES:
        path=home/(".rescue-menu.py" if module=="menu" else ".rescue/"+module+".py")
        current=check(path,root)
        new=(ROOT/"src/rescue_os"/(module+".py")).read_bytes()
        compile(new,module,"exec")
        old=current if mode=="install" else ((BACKUP/module).read_bytes() if module in OLD else None)
        require((old is None and module not in OLD) or
                (old is not None and hashlib.sha256(old).hexdigest()==OLD.get(module)))
        if mode!="install":
            require(current==new)
        changes.append((module,path,current,new if mode=="install" else old))
    if mode=="install":
        BACKUP.mkdir(mode=0o700)
        for module,_,old,_ in changes:
            if old is not None:
                replace(BACKUP/module,old)
                require((BACKUP/module).read_bytes()==old)
    if mode!="verify":
        done=[]
        try:
            for module,path,old,new in changes:
                require(check(path,root)==old)
                replace(path,new)
                done.append((path,old,new))
                require(check(path,root)==new)
        except BaseException:
            for path,old,new in reversed(done):
                if check(path,root)==new:
                    replace(path,old)
            raise
    print(mode,len(changes),"OK")


if __name__=="__main__":
    if sys.argv[1:2]==['--from-stage25']:
        BACKUP=ROOT/"work/bench26-backup"
        OLD={
            'bench': '09b9190e66c850c94b0e1cd427309b4a2a1644c6bd64d4955e987fc5326eb7c2',
            'workshop': 'fb0529844c35a2a42f49d58e3f406926134d95a2c5c4e02adfd0f2dca2c964ec',
            'planner': 'aa2c336038a44a90c95ae268283a5a262f15745999d07182110dc79eebc40921',
            'recovery': '48d934c557b3a95ce0b82f33c2cf818380cf7d2e9966a44df71e2f5ef8612159',
        }
        MODULES=["partition","offline",*OLD]
        del sys.argv[1]
    elif sys.argv[1:2]==['--from-stage26']:
        BACKUP=ROOT/"work/bench27-backup"
        OLD={
            'planner': 'bc59bd2e55d9973b56013f51269493b536c2e05bbf726dfc1b7b8dddf5f668f1',
            'workshop': 'd32954e1843128e0edb7b642bb14814ea7231dab6d4e8cbe37bf26da6b039f8e',
        }
        MODULES=["partition",*OLD]
        del sys.argv[1]
    elif sys.argv[1:2]==['--from-stage27']:
        BACKUP=ROOT/"work/bench28-backup"
        OLD={'bench': 'e1083bab015a86f311cc80d90a003a68f8f7c089c00319308bc5cf279c9d63e6', 'planner': 'e41f10befee1640aa1a1f6f8d7579a4283d986634372e4e3f48fcff8cb7351b0', 'workshop': '05bdfca087f98609d1a9e136dd5fe770c2e427249548d74f12201df319a8c370'}
        MODULES=["bootlab","bootfiles",*OLD]
        del sys.argv[1]
    require(len(sys.argv)==2)
    main(sys.argv[1])

"""Deploy the pinned, unprivileged toolkit on the stage 25+ persistence partition."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
PIN="97ce007cac56145dbae207dac436aa4f4f68f0f78394393b8fcfc2b4acded719"


def check(ok):
    if not ok:
        raise ValueError("Montagem, pacote ou destino incompatível")


def verify(folder):
    check(folder.resolve()==folder and folder.is_dir() and folder.stat().st_uid==os.getuid())
    manifest=folder/"manifest.json"
    check(not manifest.is_symlink() and hashlib.sha256(manifest.read_bytes()).hexdigest()==PIN)
    hashes=json.loads(manifest.read_text())
    entries=list(folder.rglob("*"))
    check(all(not p.is_symlink() and p.stat().st_dev==folder.stat().st_dev for p in entries))
    check({str(p.relative_to(folder)) for p in entries if not p.is_dir()}==set(hashes)|{"manifest.json"})
    for key,expected in hashes.items():
        p=folder/key
        check(p.is_file() and p.stat().st_nlink==1 and p.stat().st_uid==os.getuid())
        check(hashlib.sha256(p.read_bytes()).hexdigest()==expected)
        if key.startswith(("bin/","programs/")):
            check(p.stat().st_mode&0o7777==0o700)
    print("manifest OK",len(hashes))


def main(mode):
    check(os.getuid()!=0 and mode in {"install","verify","disable"})
    part=Path(next(s[5:] for s in (ROOT/"scripts/install-menu.sh").read_text().splitlines() if s.startswith("part=")))
    def query(*args):
        return subprocess.check_output(args,text=True).strip()
    disk=Path(str(part).removesuffix("-part3")).resolve(strict=True)
    check(part.is_block_device() and query("lsblk","-bdno","SIZE,RM,TRAN,MODEL",disk).split()==
          ["15483273216","1","usb","DataTraveler","2.0"])
    check(query("lsblk","-bdno","PKNAME,START,SIZE,FSTYPE,LABEL",part).split()==
          [disk.name,"3983360","13443792896","ext4","RESCUE-PERSIST"])
    root=Path(query("findmnt","-rn","-S",part.resolve(),"-o","TARGET"))
    check(root.is_mount() and root.stat().st_dev==part.stat().st_rdev)
    home=root/"rw/home/user/.rescue"
    check(home.resolve()==home and home.stat().st_dev==root.stat().st_dev and home.stat().st_uid==os.getuid())
    dest=home/"toolkit"
    if mode=="install":
        source=ROOT/"work/toolkit26"
        verify(source)
        check(not os.path.lexists(dest))
        with tempfile.TemporaryDirectory(dir=home) as tmp:
            tmp=Path(tmp)/"pack"
            shutil.copytree(source,tmp)
            verify(tmp)
            tmp.rename(dest)
    verify(dest)
    if mode=="disable":
        old=home/"toolkit.disabled"
        check(not os.path.lexists(old))
        dest.rename(old)


if __name__=="__main__":
    main(sys.argv[1])

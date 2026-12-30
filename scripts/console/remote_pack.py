"""Extract the pinned Debian SSH server into a flat, private user package."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
LOCK=Path(__file__).with_name("remote.lock.json")
FILES={"dropbear":"sbin/dropbear","dropbearkey":"bin/dropbearkey",
       **{lib:"lib/x86_64-linux-gnu/"+lib for lib in ("libtomcrypt.so.1","libtommath.so.1")},
       **{name+".copyright":f"share/doc/{name}/copyright" for name in json.loads(LOCK.read_text())}}


def build():
    if not os.getuid():
        raise SystemExit("Run without root")
    cache=ROOT/"work/remote29"
    cache.mkdir(parents=True,exist_ok=True)
    target=cache/"pack"
    if target.exists():
        raise SystemExit("Output exists")
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        tree=Path(tmp)/"tree"
        for name,item in json.loads(LOCK.read_text()).items():
            deb=cache/(name+".deb")
            if not deb.exists():
                subprocess.run(["curl","-fsSL","--proto","=https","--max-time","60",
                                "https://deb.debian.org/debian/"+item["Filename"],"-o",deb],check=True)
            if hashlib.sha256(deb.read_bytes()).hexdigest()!=item["SHA256"]:
                raise ValueError(name)
            subprocess.run(["dpkg-deb","-x",deb,tree],check=True)
        out=Path(tmp)/"out"
        out.mkdir(mode=0o700)
        for name,rel in FILES.items():
            source=(tree/"usr"/rel).resolve(strict=True)
            if not source.is_relative_to(tree):
                raise ValueError(name)
            shutil.copyfile(source,out/name)
            (out/name).chmod(0o700 if name in ("dropbear","dropbearkey") else 0o600)
        out.rename(target)


if __name__=="__main__":
    build()

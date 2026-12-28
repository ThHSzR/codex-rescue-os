"""Build an unprivileged amd64 tool pack from pinned Debian 13 packages."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

LOCK=Path(__file__).with_name("toolkit.lock.json")
TOOLS="""ddrescue ddrescuelog fsck.fat fsck.exfat sgdisk gdisk cgdisk parted
ntfsfix ntfsinfo ntfsls ntfscat ntfsundelete ntfsclone ntfsresize ntfs-3g.probe
grub-script-check testdisk photorec btrfs btrfs-image btrfs-find-root dump.exfat""".split()


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def launcher(name):
    return ('#!/bin/sh\nset -eu\nroot=$(CDPATH= cd -P -- "$(dirname -- "$0")/.." && pwd -P)\n'
                               'exec /usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2 --library-path "$root/lib" "$root/programs/'+name+'" "$@"\n')


def build(cache,output):
    cache.mkdir(exist_ok=True,parents=True)
    if output.exists():
        raise FileExistsError(output)
    packages=json.loads(LOCK.read_text())
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        tree=Path(tmp)/"tree"
        for name,meta in packages.items():
            pkg=cache/(name+".deb")
            if not pkg.exists():
                subprocess.run(["curl","-fsSL","--proto","=https","--max-time","90","--retry","2",
                                "https://deb.debian.org/debian/"+meta["Filename"],"-o",pkg],check=True)
            if digest(pkg)!=meta["SHA256"]:
                raise ValueError(name)
            subprocess.run(["dpkg-deb","-x",pkg,tree],check=True)
        stage=Path(tmp)/"toolkit"
        for name in ["bin","lib","programs","licenses"]:
            (stage/name).mkdir(parents=True,mode=0o700)
        for name in packages:
            shutil.copyfile(tree/"usr/share/doc"/name/"copyright",stage/"licenses"/name)
        lib=tree/"usr/lib/x86_64-linux-gnu"
        for file in lib.glob("*.so.*"):
            if file.is_symlink():
                shutil.copyfile(file,stage/"lib"/file.name)
        for name in TOOLS:
            source=next((tree/"usr"/folder/name for folder in ("bin","sbin") if (tree/"usr"/folder/name).is_file()))
            binary=stage/"programs"/name
            shutil.copyfile(source,binary)
            binary.chmod(0o700)
            wrapper=stage/"bin"/name
            wrapper.write_text(launcher(name))
            wrapper.chmod(0o700)
        shutil.copyfile(LOCK,stage/LOCK.name)
        hashes={str(p.relative_to(stage)):digest(p) for p in sorted(stage.rglob("*")) if p.is_file()}
        (stage/"manifest.json").write_text(json.dumps(hashes,sort_keys=True,indent=2)+"\n")
        stage.rename(output)
        print(len(TOOLS),"programs",digest(output/"manifest.json"))


if __name__=="__main__":
    build(Path(sys.argv[1]),Path(sys.argv[2]))

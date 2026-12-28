"""Derive the fixed-layout USB release from the Phoenix loading ISO."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

SOURCE = 'f3dc9a15307ed0b9d61b011f469cf15d905bccce7a90081581c3baf4bebe2370'
CONFIGS = [(986955,1811,'boot/grub/grub.cfg'), (64686,57,'isolinux/isolinux.cfg'),
           (986956,406,'isolinux/live.cfg')]
MANIFESTS = [(754874,78531,'md5'), (986902,107235,'sha256')]


def build():
    with open('outputs/lazarus-phoenix.iso','rb') as src, tempfile.TemporaryFile(dir='outputs') as out:
        if hashlib.file_digest(src,'sha256').hexdigest() != SOURCE:
            raise ValueError('Unexpected input ISO')
        src.seek(0)
        shutil.copyfileobj(src,out)
        for sector,size,name in CONFIGS:
            out.seek(sector*2048)
            old = out.read(size)
            new = old.replace(b'Codex Rescue OS', b'Lazarus OS')
            if name == 'boot/grub/grub.cfg':
                new = new[:new.index(b'# You can add')] + b'set default=0\nset timeout_style=hidden\nset timeout=0\n\n' + new[new.index(b'# Installer'):]
                subprocess.run(['grub-script-check'],input=new,check=True)
            elif name == 'isolinux/isolinux.cfg':
                new = b'default live-amd64\nprompt 0\ninclude live.cfg\n'
            if len(new)>=size:
                raise ValueError(name)
            new = new.rstrip(b'\n').ljust(size-1)+b'\n'
            out.seek(sector*2048)
            out.write(new)
            for pos,n,algo in MANIFESTS:
                out.seek(pos*2048)
                data = out.read(n)
                def line(blob):
                    return (hashlib.new(algo,blob).hexdigest()+'  ./'+name).encode()
                matches = [row for row in data.splitlines() if row.endswith(('  ./'+name).encode())]
                if len(matches) != 1 or len(matches[0]) != len(line(new)):
                    raise ValueError(name)
                out.seek(pos*2048)
                out.write(data.replace(matches[0],line(new)))
        out.seek(0)
        with Path('outputs/lazarus-direct.iso').open('xb') as target:
            shutil.copyfileobj(out,target)


if __name__ == '__main__':
    build()

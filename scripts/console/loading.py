"""Build a regular ISO copy for the exact V1 layout, keeping all extents fixed."""
import hashlib
from pathlib import Path
import os
import shutil
import tempfile
import subprocess
import sys

BASE = '1ec64e011196808fd7422403830125fdf3927e1b3c6e11210680937a69477621'
REGIONS = ((693228*2048, 114076087), (754874*2048, 78531), (986902*2048, 107235))
FRAME = 46071296
ART = r"""
rescue_stage() {
    [ "$rescue_ui" = yes ] || return 0
    {
        printf '\033[1;31m       [\033[1;33m%-30s\033[1;31m]  \033[1;37m%s\033[0m\n' "$1" "$2"
    } 2>/dev/null >/dev/tty1 || :
}
rescue_ui=no
case " $(cat /proc/cmdline) " in
    *" nosplash "*|*" debug "*|*" break"*) ;;
    *" boot=live "*" splash "*)
        if [ -c /dev/tty1 ]; then
            rescue_ui=yes
            {
                printf '\033[2J\033[H
\033[1;31m       \\__             __/
        \\##-._ \033[1;33m/^^>\033[1;31m _.-##/         \033[1;37mL A Z A R U S   O S
\033[1;31m         \\####\033[1;33m/  /\033[1;31m####/           \033[1;33m===================
\033[1;31m           \\##\033[1;33m\\/\033[1;31m##/             \033[1;37mRECOVERY  /  LIVE
\033[1;33m             / /\\
            /_/  \\_
\033[0m
'
            } 2>/dev/null >/dev/tty1 || :
            rescue_stage '=====>' 'Iniciando o ambiente Live'
        fi ;;
esac
"""


def patch_init(script):
    for anchor, addition in (
        ('mount -t devtmpfs -o nosuid,mode=0755 udev /dev', ART),
        ('run_scripts /scripts/init-top', "rescue_stage '=============>' 'Carregando drivers'"),
        ('run_scripts /scripts/init-premount', "rescue_stage '=====================>' 'Localizando a midia'"),
        ('mountroot', "rescue_stage '==============================' 'Sistema Live montado'"),
    ):
        key = '\n' + anchor + '\n'
        if script.count(key) != 1:
            raise ValueError(anchor)
        script = script.replace(key, key + addition + '\n')
    return script


def rebuild(old):
    # Only the pinned V1 archive has this newc header position.
    data = subprocess.check_output(['zstd','-dc'], input=old[FRAME:])
    pos = 136252
    start = pos + 116
    if data[pos:pos+6] != b'070701' or data[start-6:start] != b'init\0\0':
        raise ValueError('Unexpected init record')
    size = int(data[pos+54:pos+62],16)
    script = patch_init(data[start:start+size].decode()).encode()
    subprocess.run(['dash','-n'], input=script, check=True)
    updated = (data[:pos+54] + f'{len(script):08X}'.encode() + data[pos+62:start]
               + script + bytes(-len(script)%4) + data[start+size+(-size%4):])
    packed = subprocess.check_output(['zstd','--single-thread','-15','-c'],input=updated)
    if subprocess.check_output(['zstd','-dc'],input=packed) != updated:
        raise ValueError('Verification failed')
    return (old[:FRAME]+packed).ljust(len(old),b'\0')


def build(source, target):
    if os.path.lexists(target):
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        staging = Path(folder) / 'live.iso'
        _write_copy(source, staging)
        verify(source, staging)
        os.link(staging, target)


def verify(source, target):
    with source.open('rb') as a, target.open('rb') as b:
        end = 0
        for start, n in [*REGIONS, (target.stat().st_size, 0)]:
            while end < start:
                size = min(1024*1024, start-end)
                if a.read(size) != b.read(size):
                    raise ValueError('Unexpected ISO change')
                end += size
            a.seek(n, 1)
            buf = b.read(n)
            if start == REGIONS[0][0]:
                data = buf
            elif n:
                algo = hashlib.md5 if start == REGIONS[1][0] else hashlib.sha256
                if buf.count(algo(data).hexdigest().encode()+b'  ./live/initrd.img') != 2:
                    raise ValueError('Invalid initrd checksum')
            end += n
        if a.read(1) or b.read(1):
            raise ValueError('Unexpected image size')


def _write_copy(source, target):
    if not source.is_file():
        raise ValueError('Regular ISO required')
    with source.open('rb') as src:
        if hashlib.file_digest(src,'sha256').hexdigest() != BASE:
            raise ValueError('Unexpected base ISO')
        src.seek(0)
        with target.open('xb+') as dst:
            shutil.copyfileobj(src,dst,1024*1024)
            for index,(offset,length) in enumerate(REGIONS):
                dst.seek(offset)
                before = dst.read(length)
                if not index:
                    old = before
                    new = after = rebuild(before)
                else:
                    algo = (hashlib.md5,hashlib.sha256)[index-1]
                    needle = algo(old).hexdigest().encode()+b'  ./live/initrd.img'
                    if before.count(needle) != 2:
                        raise ValueError('Unexpected manifest')
                    after = before.replace(needle,algo(new).hexdigest().encode()+b'  ./live/initrd.img')
                if len(after) != length:
                    raise ValueError(f'Extent overflow {len(after)-length}')
                dst.seek(offset)
                dst.write(after)
                print(offset,length,hashlib.sha256(after).hexdigest(),flush=True)


if __name__ == '__main__':
    build(*map(Path,sys.argv[1:]))

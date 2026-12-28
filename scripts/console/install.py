"""Install or remove only the V1 console overlay on the identified Kingston."""
import os
from pathlib import Path
import subprocess
import sys

PART = Path('/dev/disk/by-id/usb-Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0-part3')
SYSTEM = Path('etc/systemd/system')
UNIT = 'rescue-welcome.service'
SPLASH = """[Unit]
Description=Lazarus OS console
DefaultDependencies=no
ConditionKernelCommandLine=boot=live
ConditionPathExists=/dev/tty1
After=systemd-remount-fs.service systemd-vconsole-setup.service
Before=sysinit.target live-config.service
Conflicts=shutdown.target
Before=shutdown.target

[Service]
Type=oneshot
StandardOutput=tty
StandardError=journal
TTYPath=/dev/tty1
ExecStart=/usr/bin/cat /etc/rescue-welcome.ansi
TimeoutStartSec=3
"""
# Keep the stock login/PAM session and restrict autologin to the existing Live account.
GETTY = """[Service]
ExecStart=
ExecStart=-/bin/sh -c 'if grep -Eqx "ExecStart=-/sbin/agetty --autologin user --noclear %%I .TERM" /run/systemd/generator/getty@tty1.service.d/live-config_autologin.conf; then exec /usr/bin/login -f user; else exec /sbin/agetty --noclear tty1; fi'
TTYVTDisallocate=no
RestartSec=2
"""
ART = """\033[2J\033[H
\033[1;31m       \\__             __/
        \\##-._ \033[1;33m/^^>\033[1;31m _.-##/         \033[1;37mL A Z A R U S   O S
\033[1;31m         \\####\033[1;33m/  /\033[1;31m####/           \033[1;33m===================
\033[1;31m           \\##\033[1;33m\\/\033[1;31m##/             \033[1;37mRECOVERY  /  LIVE
\033[1;33m             / /\\
            /_/  \\_
\033[0m
\033[1;37m       Preparando o console de diagnostico...\033[0m
"""
FILES = {Path('etc/rescue-welcome.ansi'): ART, SYSTEM/UNIT: SPLASH,
         SYSTEM/'getty@tty1.service.d/zz-rescue-console.conf': GETTY}
LINK = SYSTEM/'sysinit.target.wants'/UNIT
TARGET = '../'+UNIT


def check(ok):
    if not ok:
        raise SystemExit('Identidade, montagem ou estado do destino incompatível.')


def query(*cmd):
    return subprocess.check_output(cmd, text=True).strip()


def locate():
    check(os.geteuid()==0 and PART.is_block_device())
    part=PART.resolve(strict=True)
    disk=PART.with_name(PART.name.removesuffix('-part3')).resolve(strict=True)
    check(query('lsblk','-bdno','SIZE,RM,TRAN',disk).split()==['15483273216','1','usb'])
    check(query('lsblk','-no','PKNAME,LABEL,FSTYPE',part).split()==[disk.name,'RESCUE-PERSIST','ext4'])
    mount=Path(query('findmnt','-rn','-S',part,'-o','TARGET'))
    check(mount.is_absolute() and mount.is_mount() and mount.stat().st_dev==part.stat().st_rdev)
    root=mount/'rw'
    check(root.resolve()==root and (root/'home/user/.rescue-menu.py').is_file())
    check((mount/'persistence.conf').read_text().strip()=='/ union')
    return root


def deploy(root, remove=False):
    for name in [*FILES,LINK]:
        path=root/name
        for parent in [root, *(root/p for p in reversed(name.parents) if p!=Path('.'))]:
            if parent.is_symlink():
                check(False)
            if parent.exists():
                st=parent.stat()
                check(st.st_uid==os.geteuid() and not st.st_mode & 0o022 and st.st_dev==root.stat().st_dev)
        if name==LINK:
            check(not os.path.lexists(path) or (path.is_symlink() and os.readlink(path)==TARGET))
        else:
            check(not os.path.lexists(path) or (not path.is_symlink() and path.is_file() and
                  path.stat().st_uid==os.geteuid() and path.read_text()==FILES[name]))
    if remove:
        for name in [LINK,*reversed(FILES)]:
            (root/name).unlink(missing_ok=True)
        return
    for folder in ("etc", "etc/systemd", "etc/systemd/system"):
        parent = root/folder
        check(not parent.is_symlink())
        parent.mkdir(mode=0o755,exist_ok=True)
    for name,text in FILES.items():
        path=root/name
        path.parent.mkdir(parents=True,exist_ok=True,mode=0o755)
        if not path.exists():
            with path.open('x') as out:
                out.write(text)
                os.fchmod(out.fileno(),0o644)
                out.flush()
                os.fsync(out.fileno())
    link=root/LINK
    link.parent.mkdir(parents=True,exist_ok=True,mode=0o755)
    if not link.is_symlink():
        link.symlink_to(TARGET)
    check(link.resolve()==root/SYSTEM/UNIT)


if __name__=='__main__':
    os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
    check(sys.argv[1:] in (['install'],['remove']))
    root=locate()
    deploy(root, sys.argv[1]=='remove')
    subprocess.run(['sync','-f',root], check=True)
    print('Console atualizado apenas na persistência.')

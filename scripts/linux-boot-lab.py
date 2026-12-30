"""Independent validation: boot an isolated Debian kernel with a synthetic root."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from rescue_os import workshop, repair

KERNEL_SHA="14159c607ad9762133db41e479dafecde1d6a5fe715a8d65d292a3262e4b6bed"
GOOD=b"rootfs / rootfs noauto 0 0\ntmpfs /srv tmpfs nodev,nosuid,noexec,size=1m 0 0\n"
BAD=GOOD.replace(b"/srv tmpfs",b"/srv unavailablefs")
INIT="""#!/bin/busybox sh
export PATH=/bin
busybox mount -t proc proc /proc || exit 1
busybox --install -s /bin
mount -t devtmpfs devtmpfs /dev || exit 1
ip link set lo up || exit 1
mount -a
if grep -q ' /srv tmpfs ' /proc/mounts; then
    echo LAZARUS-MOUNT-OK
    cp /etc/control /srv/index.html || exit 1
    httpd -p 127.0.0.1:8080 -h /srv || exit 1
else
    echo LAZARUS-MOUNT-FAILED
fi
if wget -q -T 2 -O /reply http://127.0.0.1:8080/ && cmp /reply /etc/control; then
    echo LAZARUS-HTTP-OK
else
    echo LAZARUS-HTTP-FAILED
fi
if [ -f /etc/hosts ]; then
    if wget -q -T 2 -O /byname http://localhost:8080/ && cmp /byname /etc/control; then
        echo LAZARUS-NAME-OK
    else
        echo LAZARUS-NAME-FAILED
    fi
fi
sha256sum /etc/control
poweroff -f
"""


def boot(root,phase,expected,name=None):
    fs=root/"root"
    shutil.copyfile(workshop.ROOT/"fstab",fs/"etc/fstab")
    names=["."]+[str(p.relative_to(fs)) for p in sorted(fs.rglob("*"))]
    with (root/"ramdisk").open("wb") as stream:
        subprocess.run(["cpio","--quiet","--owner=0:0","-o","-H","newc"],cwd=fs,
                       input=("\n".join(names)+"\n").encode(),stdout=stream,check=True)
    args=["qemu-system-x86_64","-enable-kvm","-m","384","-smp","1","-nic","none",
          "-display","none","-monitor","none","-serial","stdio","-no-reboot",
          "-kernel",str(root/"kernel"),"-initrd",str(root/"ramdisk"),
          "-append","console=ttyS0 quiet panic=1"]
    reply=subprocess.run(args,capture_output=True,timeout=100,check=True)
    (root/"serial").write_bytes(reply.stdout)
    lines=reply.stdout.decode(errors="replace").splitlines()
    markers=[s for s in lines if s.startswith("LAZARUS-")]
    control=workshop.sha((fs/"etc/control").read_bytes())
    match=any(s.startswith(control+" ") for s in lines)
    wanted=["LAZARUS-MOUNT-"+expected,"LAZARUS-HTTP-"+expected]
    if name:
        wanted.append("LAZARUS-NAME-"+name)
    ok=markers==wanted and match
    print(json.dumps(dict(phase=phase,markers=markers,control_ok=match,passed=ok)),flush=True)
    if not ok:
        raise ValueError("unexpected synthetic boot: "+str(lines[:8]))


def main(root,combined=False):
    kernel=root/"kernel"
    subprocess.run(["xorriso","-osirrox","on","-indev",str(ROOT/"outputs/lazarus-direct.iso"),
                    "-extract","/live/vmlinuz-6.12.117+deb13-amd64",str(kernel)],check=True,capture_output=True)
    if workshop.sha(kernel.read_bytes())!=KERNEL_SHA:
        raise ValueError("kernel mismatch")
    fs=root/"root"
    for name in ("etc","bin","dev","proc","srv"):
        (fs/name).mkdir(parents=True)
    shutil.copy("/usr/bin/busybox",fs/"bin/busybox")
    (fs/"etc/control").write_bytes(b"Lazarus independent service check\n")
    (fs/"init").write_text(INIT)
    (fs/"init").chmod(0o755)
    workshop.ROOT=root/"desk"
    workshop.LOG=root/"audit.jsonl"
    workshop.private()
    target=workshop.ROOT/"fstab"
    target.write_bytes(BAD)
    (workshop.ROOT/"fstab.good").write_bytes(GOOD)
    if combined:
        (fs/"etc/hosts").write_bytes(b"# no local mapping\n")
    boot(root,"failed_mount","FAILED","FAILED" if combined else None)
    def approve(prompt):
        return prompt.split()[1]
    with contextlib.redirect_stdout(io.StringIO()):
        token=workshop.commit("fstab",workshop.inspect("fstab"),approve)
    if combined:
        boot(root,"mount_only","OK","FAILED")
        def lab_confirm(prompt):
            return prompt.split()[-2]
        with contextlib.redirect_stdout(io.StringIO()):
            hosts_id=repair.transaction(fs,root/"records","localhost",confirm=lab_confirm)
        boot(root,"both_repaired","OK","OK")
        with contextlib.redirect_stdout(io.StringIO()):
            repair.transaction(fs,root/"records","localhost",confirm=lab_confirm,undo=hosts_id)
        if (fs/"etc/hosts").read_bytes()!=b"# no local mapping\n":
            raise ValueError("hosts checkpoint mismatch")
        boot(root,"hosts_rollback","OK","FAILED")
    else:
        boot(root,"repaired","OK")
    with contextlib.redirect_stdout(io.StringIO()):
        workshop.commit("fstab",{"alvo":workshop.sha(target.read_bytes())},approve,token)
    if target.read_bytes()!=BAD:
        raise ValueError("checkpoint mismatch")
    boot(root,"rolled_back","FAILED","FAILED" if combined else None)


if __name__=="__main__":
    if not os.getuid() or sys.argv[1:] not in ([],["--combined"]):
        raise SystemExit("Run as an ordinary user with optional --combined only")
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp),bool(sys.argv[1:]))

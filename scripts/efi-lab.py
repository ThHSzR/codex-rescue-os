"""Exercise restoration of the x64 fallback loader in a disposable QEMU FAT tree."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rescue_os import workshop

MARKER=b"LAZARUS-EFI-RECOVERED"


def boot(root,phase,*,raw=False):
    source=str(root/"disk.img") if raw else f"fat:ro:{root}/fat"
    firmware=Path("/usr/share/OVMF")
    nvram=root/(phase+".fd")
    shutil.copyfile(firmware/"OVMF_VARS_4M.fd",nvram)
    serial=root/(phase+".serial")
    args=["qemu-system-x86_64","-enable-kvm","-machine","q35","-m","384","-smp","1",
          "-nic","none","-display","none","-monitor","none","-no-reboot",
          "-serial","file:"+str(serial),
          "-drive",f"if=pflash,format=raw,readonly=on,file={firmware}/OVMF_CODE_4M.fd",
          "-drive",f"if=pflash,format=raw,file={nvram}",
          "-device","qemu-xhci","-drive",f"if=none,id=esp,format=raw,readonly=on,file={source}",
          "-device","usb-storage,drive=esp,bootindex=1"]
    started=time.monotonic()
    with subprocess.Popen(args,stdout=subprocess.DEVNULL) as vm:
        try:
            while time.monotonic()-started<100:
                output=serial.read_bytes() if serial.exists() else b""
                if MARKER in output:
                    return "marker"
                if b"UEFI Interactive Shell" in output or b"No bootable option" in output:
                    return "firmware"
                if vm.poll() is not None:
                    raise RuntimeError("Guest terminated without expected evidence")
                time.sleep(.25)
            raise TimeoutError(phase)
        finally:
            if vm.poll() is None:
                vm.terminate()
                vm.wait(timeout=10)


def lab(root):
    esp=root/"fat/EFI/BOOT"
    esp.mkdir(parents=True)
    workshop.ROOT=root/"desk"
    workshop.LOG=root/"audit.jsonl"
    workshop.private()
    cfg=root/"grub.cfg"
    cfg.write_text("serial --unit=0 --speed=115200\nterminal_output serial\necho "+MARKER.decode()+"\nsleep 5\nhalt\n")
    backup=workshop.ROOT/"BOOTX64.EFI.good"
    subprocess.run(["grub-mkstandalone","-O","x86_64-efi","--locales=","--fonts=",
                    "--modules=serial sleep halt","-o",str(backup),"boot/grub/grub.cfg="+str(cfg)],check=True)
    target=workshop.ROOT/"BOOTX64.EFI"
    target.write_bytes(b"broken")
    def approve(prompt):
        return prompt.split()[1]
    def check(phase,expected):
        state=boot(root,phase)
        print(json.dumps(dict(phase=phase,result=state,expected=expected)),flush=True)
        if state!=expected:
            raise ValueError(phase)
    check("missing_loader","firmware")
    token=workshop.commit("efi",workshop.inspect("efi"),approve)
    if target.read_bytes()!=backup.read_bytes():
        raise ValueError("backup mismatch")
    shutil.copyfile(target,esp/target.name)
    check("repaired","marker")
    workshop.commit("efi",{"alvo":workshop.sha(target.read_bytes())},approve,token)
    if target.read_bytes()!=b"broken":
        raise ValueError("rollback mismatch")
    shutil.copyfile(target,esp/target.name)
    check("broken_again","firmware")


if __name__=="__main__":
    if os.getuid()==0 or len(sys.argv)!=1:
        raise SystemExit("Run as an ordinary user without arguments")
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as folder:
        lab(Path(folder))

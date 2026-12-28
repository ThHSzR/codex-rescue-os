"""Check runtime resolution against extracted Live libraries and exercise disposable images."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check(pack,lib):
    pack=pack.resolve()
    lib=lib.resolve()
    def run(*args,allowed=(0,)):
        result=subprocess.run(args,timeout=30,capture_output=True,env={"LC_ALL":"C","PATH":os.environ["PATH"]})
        if result.returncode not in allowed:
            raise RuntimeError(str(args[-1])+" "+result.stderr.decode()[:220])
        return result.stdout
    prefix=[lib/"ld-linux-x86-64.so.2","--inhibit-cache","--library-path",f"{pack}/lib:{lib}"]
    for exe in sorted((pack/"programs").iterdir()):
        output=run(*prefix,"--list",exe).decode()
        for line in output.splitlines():
            if "=>" in line:
                path=Path(line.split("=>")[1].strip().split()[0]).resolve()
                if not (path.is_relative_to(pack/"lib") or path.is_relative_to(lib)):
                    raise ValueError((exe.name,path))
    print("Linked",len(list((pack/"programs").iterdir())))
    def tool(name,*args):
        return run(*prefix,pack/"programs"/name,*args)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        cfg=root/"grub.cfg"
        cfg.write_text("menuentry 'Live' {\n echo Live\n}\n")
        tool("grub-script-check",cfg)
        tool("ddrescue","-q","-n",cfg,root/"output",root/"map")
        tool("ddrescuelog","-D",root/"map")
        if cfg.read_bytes()!=(root/"output").read_bytes():
            raise ValueError("copy")
        print("GRUB and ddrescue OK")
        for fs,formatter,checkname in [("fat",["mkfs.fat"],"fsck.fat"),
                                       ("exfat",["mkfs.exfat"],"fsck.exfat"),
                                       ("ntfs",["mkfs.ntfs","-F","-Q"],"ntfsfix")]:
            path=root/fs
            with path.open("wb") as stream:
                stream.truncate(16*1024*1024)
            run(*formatter,path)
            tool(checkname,"-n",path)
            print(fs,"OK")


if __name__=="__main__":
    check(Path(sys.argv[1]),Path(sys.argv[2]))

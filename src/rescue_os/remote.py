"""Operator-started, bounded export over SSH. No shell or forwarding."""
import base64
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import pwd
import shlex
import socket
import subprocess
import tempfile
import threading
import time

PACK=Path(__file__).resolve().parent
LOADER="/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2"
PRIVATE=tuple(map(ipaddress.ip_network,("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")))


def public_key(value):
    parts=value.strip().split()
    if len(parts)<2 or parts[0]!="ssh-ed25519":
        raise ValueError("Use a chave pública Ed25519")
    raw=base64.b64decode(parts[1],validate=True)
    if len(raw)!=51 or not raw.startswith(b"\0\0\0\x0bssh-ed25519\0\0\0 "):
        raise ValueError("Chave pública inválida")
    return "ssh-ed25519 "+base64.b64encode(raw).decode()


def private_ip(value):
    ip=ipaddress.IPv4Address(value)
    if not any(ip in net for net in PRIVATE):
        raise ValueError("Use um IPv4 privado da rede isolada")
    return str(ip)


def tool(name):
    return [LOADER,"--library-path",str(PACK),str(PACK/name)]


def prepare(folder,key,report):
    if not os.getuid() or folder.stat().st_mode&0o077:
        raise ValueError("Use diretório privado e conta comum")
    (folder/"authorized_keys").write_text("no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding "+public_key(key)+"\n")
    (folder/"report").write_bytes(report)
    generated=subprocess.run([*tool("dropbearkey"),"-t","ed25519","-f",str(folder/"host")],
                             capture_output=True,check=True,text=True,timeout=10)
    return public_key(next(s for s in generated.stdout.splitlines() if s.startswith("ssh-ed25519 ")))


def serve(listener,peer,folder,attempts,seconds):
    deadline=time.monotonic()+seconds
    for _ in range(attempts):
        remaining=deadline-time.monotonic()
        if remaining<=0:
            return
        try:
            listener.settimeout(remaining)
            channel,addr=listener.accept()
        except OSError:
            return
        with channel:
            if addr[0]!=peer:
                continue
            argv=[*tool("dropbear"),"-i","-E","-m","-w","-s","-j","-k","-T","1",
                  "-D",str(folder),"-r",str(folder/"host"),"-c","/usr/bin/cat -- "+shlex.quote(str(folder/"report"))]
            try:
                subprocess.run(argv,stdin=channel,stdout=channel,stderr=subprocess.DEVNULL,
                               timeout=max(.1,min(15,deadline-time.monotonic())),
                               env={"PATH":"/usr/bin:/bin","LANG":"C"})
            except subprocess.TimeoutExpired:
                continue


def manual(report,log):
    address=private_ip(input("IPv4 local da rede isolada > "))
    peer=private_ip(input("IPv4 do técnico > "))
    route=json.loads(subprocess.check_output(["/usr/bin/ip","-j","route","get",peer],timeout=4))
    if len(route)!=1 or "gateway" in route[0] or route[0].get("prefsrc")!=address or peer==address:
        raise ValueError("Use um cliente no mesmo enlace")
    key=public_key(input("Somente chave pública ssh-ed25519 > "))
    if input(f"Exportar resumo a {peer} por até 120 s em {address}:2222? Digite EXPORTAR > ")!="EXPORTAR":
        log("cancelado")
        return
    with tempfile.TemporaryDirectory(dir="/run/user/"+str(os.getuid())) as tmp, socket.socket() as listener:
        folder=Path(tmp)
        host=prepare(folder,key,report)
        listener.bind((address,2222))
        log("autorizado")
        listener.listen(2)
        print("known_hosts:",f"[{address}]:2222",host)
        print("Usuário",pwd.getpwuid(os.getuid()).pw_name,"SHA256",hashlib.sha256(report).hexdigest())
        serve(listener,peer,folder,3,120)
    log("encerrado")


def lab():
    with tempfile.TemporaryDirectory(dir="/run/user/"+str(os.getuid())) as tmp, socket.socket() as listener:
        root=Path(tmp)
        subprocess.run(["ssh-keygen","-q","-t","ed25519","-N","","-C","lab","-f",str(root/"key")],check=True)
        data=b'{"fixture":true}\n'
        host=prepare(root,(root/"key.pub").read_text(),data)
        listener.bind(("127.0.0.1",0))
        listener.listen(2)
        port=listener.getsockname()[1]
        (root/"known").write_text(f"[127.0.0.1]:{port} "+host+"\n")
        server=threading.Thread(target=serve,args=(listener,"127.0.0.1",root,3,30),daemon=True)
        server.start()
        args=["ssh","-F","/dev/null","-p",str(port),"-T","-o","IdentityAgent=none",
              "-o","IdentitiesOnly=yes","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes",
              "-o","GlobalKnownHostsFile=/dev/null","-o","UserKnownHostsFile="+str(root/"known"),
              "-i",str(root/"key"),pwd.getpwuid(os.getuid()).pw_name+"@127.0.0.1","uname -m"]
        denied=subprocess.run([args[0],"-o","PubkeyAuthentication=no",*args[1:]],capture_output=True,timeout=8)
        if denied.returncode!=255 or b"Permission denied (publickey)" not in denied.stderr:
            raise ValueError("Expected public key requirement")
        for _ in range(2):
            received=subprocess.run(args,capture_output=True,timeout=8)
            if received.returncode or received.stdout!=data:
                raise ValueError("Transfer failed")
        server.join(3)
        if server.is_alive():
            raise ValueError("Server still active")
        print(json.dumps({"loopback":True,"no_key_denied":True,"forced_report":True,"transfers":2,
                          "sha256":hashlib.sha256(data).hexdigest()}))


if __name__=="__main__":
    lab()

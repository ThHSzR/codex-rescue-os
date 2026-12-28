"""Exercise a temporary diagnostic-only SSH channel on loopback as an ordinary user."""
import hashlib
import json
import shlex
import os
from pathlib import Path
import pwd
import socket
import subprocess
import tempfile
import time


def run(*args):
    return subprocess.run(args,check=True,timeout=10,capture_output=True,text=True)


def lab(root):
    user=pwd.getpwuid(os.getuid()).pw_name
    for key in ("server","client"):
        run("ssh-keygen","-q","-t","ed25519","-N","","-C","lab","-f",str(root/key))
    pub=(root/"client.pub").read_text()
    (root/"allow").write_text('restrict,from="127.0.0.1" '+pub)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    (root/"known").write_text(f"[127.0.0.1]:{port} "+(root/"server.pub").read_text())
    config=root/"sshd_config"
    config.write_text(f"""ListenAddress 127.0.0.1
Port {port}
PidFile {root}/pid
HostKey {root}/server
AuthorizedKeysFile {root}/allow
AllowUsers {user}
UsePAM no
PubkeyAuthentication yes
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitEmptyPasswords no
AuthenticationMethods publickey
PermitTTY no
DisableForwarding yes
PermitUserRC no
PermitUserEnvironment no
MaxSessions 1
ForceCommand /usr/bin/uname -m
""")
    daemon=["/usr/sbin/sshd","-f",str(config)]
    run(*daemon,"-t")
    effective=run(*daemon,"-T").stdout.splitlines()
    for directive in ("passwordauthentication no","kbdinteractiveauthentication no",
                      "disableforwarding yes","permitrootlogin no","permittty no"):
        if directive not in effective:
            raise ValueError(directive)
    args=["ssh","-F","/dev/null","-T","-p",str(port),"-o","BatchMode=yes","-o","ConnectTimeout=4",
          "-o","IdentityAgent=none","-o","IdentitiesOnly=yes","-o","StrictHostKeyChecking=yes",
          "-o","GlobalKnownHostsFile=/dev/null","-o",f"UserKnownHostsFile={root}/known",
          "-i",str(root/"client"),user+"@127.0.0.1","ignored-by-forced-command"]
    def connect():
        if run(*args).stdout.strip()!=os.uname().machine:
            raise ValueError("diagnostic")
    sample=root/"report.json"
    sample.write_bytes(b'{"device":"synthetic","status":"ok"}\n')
    digest=hashlib.sha256(sample.read_bytes()).hexdigest()
    for cycle in range(3):
        if cycle==2:
            config.write_text(config.read_text().replace(
                "ForceCommand /usr/bin/uname -m",
                "ForceCommand /usr/bin/cat -- "+shlex.quote(str(sample))))
            run(*daemon,"-t")
        server=subprocess.Popen([*daemon,"-D","-e"],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            time.sleep(.5)
            if server.poll() is not None:
                raise ValueError("temporary listener unavailable")
            if cycle==0:
                denied=subprocess.run([*args[:1],"-o","PubkeyAuthentication=no",
                                       "-o","PreferredAuthentications=password",*args[1:]],
                                      capture_output=True,timeout=8,env=dict(os.environ,LC_ALL="C"))
                if denied.returncode!=255 or b"Permission denied (publickey)" not in denied.stderr:
                    raise ValueError("expected public-key only refusal")
            if cycle<2:
                connect()
            else:
                received=subprocess.run(args,check=True,capture_output=True,timeout=10).stdout
                if hashlib.sha256(received).hexdigest()!=digest:
                    raise ValueError("report integrity")
        finally:
            if server.poll() is None:
                server.terminate()
            server.wait(timeout=5)
            server.stderr.close()
        if cycle==0 and subprocess.run(args,capture_output=True,timeout=8).returncode==0:
            raise ValueError("listener persisted")
    print(json.dumps({"transport":"loopback","authorized_sessions":3,"diagnostics":2,
                      "no_key_denied":True,"synthetic_report_sha256":digest,
                      "password_config":False,"forwarding_config":False,"listener_stop_verified":True}))


if __name__=="__main__":
    if not os.getuid():
        raise SystemExit("Use uma conta comum")
    os.umask(0o077)
    with tempfile.TemporaryDirectory(dir=Path.home(),prefix="lazarus-ssh-") as tmp:
        lab(Path(tmp))

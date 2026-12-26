"""Reparos fechados. Nenhum texto do modelo entra no executor."""
import hashlib
import ipaddress
import json
import os
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

FILES = {"localhost": "hosts", "dns": "resolv.conf"}
ROOTS = {"live": Path("/"), "linux": Path("/mnt/rescue-target")}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def mount_id(path):
    # OverlayFS may report different st_dev values inside a single mount.
    fd = os.open(path, os.O_PATH | os.O_NOFOLLOW)
    try:
        for line in Path(f"/proc/self/fdinfo/{fd}").read_text().splitlines():
            if line.startswith("mnt_id:"):
                return int(line.split()[1])
        raise ValueError("Identificador de montagem indisponível.")
    finally:
        os.close(fd)


def file_mount(path):
    return mount_id(path) != mount_id(path.parent)


def read_file(path):
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size <= 65536,
            "Exige arquivo regular único de até 64 KiB, sem link.")
    require(st.st_uid == os.geteuid() and not st.st_mode & 0o7022 and not os.listxattr(path),
            "Proprietário, permissões ou atributos especiais incompatíveis.")
    return path.read_bytes()


def fields(data):
    return [line.partition("#")[0].split() for line in data.decode().splitlines()
            if line.partition("#")[0].strip()]


def nameservers(data):
    return [row[1] for row in fields(data) if len(row) > 1 and row[0] == "nameserver"]


def change(action, data, address):
    if action == "localhost":
        require(not any("localhost" in row[1:] for row in fields(data)),
                "localhost já definido. Não vou sobrepor mapeamentos.")
        line = "127.0.0.1 localhost"
    else:
        require(not any(r[0] == "nameserver" for r in fields(data)),
                "Já existe diretiva nameserver. Revise manualmente.")
        ip = ipaddress.ip_address(address)
        require(not (ip.is_multicast or ip.is_unspecified or ip.is_loopback or
                     ip.is_link_local or ip.is_reserved or getattr(ip, "scope_id", None)),
                "DNS inválido.")
        line = f"nameserver {ip}"
    return data + (b"" if data.endswith(b"\n") else b"\n") + line.encode() + b"\n"


def atomic(path, data, source=None):
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            if source:
                os.fchown(fd, source.st_uid, source.st_gid)
                os.fchmod(fd, stat.S_IMODE(source.st_mode))
            stream.write(data)
            stream.flush()
            os.fsync(fd)
        os.replace(name, path)
        directory = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(name).unlink(missing_ok=True)


def verify(path, expected, action, undo):
    actual = read_file(path)
    require(actual == expected, "Conteúdo divergente após gravação.")
    if not undo:
        if action == "localhost":
            require(re.search(rb"(?m)^127\.0\.0\.1 localhost$", actual), "Mapeamento ausente.")
        else:
            require(len(nameservers(actual)) == 1, "DNS ausente.")
            ipaddress.ip_address(nameservers(actual)[0])


class RolledBack(ValueError):
    pass


def functional(action):
    host = "localhost" if action == "localhost" else "chatgpt.com"
    result = subprocess.run(["/usr/bin/getent", "ahostsv4", host], timeout=8,
                            capture_output=True, text=True)
    ips = [line.split()[0] for line in result.stdout.splitlines() if line.strip()]
    require(result.returncode == 0 and ips, "Resolução IPv4 falhou.")
    if action == "localhost":
        require(all(ipaddress.ip_address(ip).is_loopback for ip in ips),
                "localhost não retornou loopback.")
    else:
        require(all(ipaddress.ip_address(ip).is_global for ip in ips),
                "DNS sem endereço público para o teste.")


def transaction(root, store, action, address="", undo="", confirm=input, expected="", check=None):
    require(action in FILES, "Ação não permitida.")
    path = root / "etc" / FILES[action]
    require(path.resolve(strict=True) == path and not file_mount(path), "Link ou montagem recusada.")
    parent = path.parent.stat()
    require(parent.st_uid == os.geteuid() and not parent.st_mode & 0o022,
            "Diretório de configuração não confiável.")
    before = read_file(path)
    st = path.stat()
    if expected:
        require(not undo and expected == f"{st.st_dev}:{st.st_ino}:{digest(before)}",
                "O arquivo mudou desde a proposta. Reinicie o diagnóstico.")
    identity = [str(path), parent.st_dev, st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)]
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(store.resolve() == store and store.stat().st_uid == os.geteuid()
            and not store.stat().st_mode & 0o077, "Cofre de checkpoints inseguro.")
    if undo:
        require(re.fullmatch("[a-f0-9]{16}", undo), "Identificador inválido.")
        meta = json.loads(read_file(store / (undo + ".json")))
        require(meta["identity"] == identity and meta["after"] == digest(before),
                "Alvo ou conteúdo alterado desde o checkpoint.")
        after = read_file(store / (undo + ".bak"))
        require(meta["before"] == digest(after), "Backup corrompido.")
        plan = "Restaurar checkpoint " + undo
    else:
        after = change(action, before, address)
        plan = "Adicionar " + after.splitlines()[-1].decode()
    require(len(after) <= 65536, "Resultado grande demais.")
    code = secrets.token_hex(4)
    print(plan, "em", path, "\nRisco: altera resolução de nomes. DNS recebe consultas.")
    print("SHA-256 anterior", digest(before), "\nSHA-256 previsto", digest(after))
    if check and not undo:
        print("Teste de resolução IPv4:", "localhost" if action == "localhost" else "chatgpt.com")
    else:
        print("Validação local do arquivo. Não testa serviços do sistema offline.")
    issued = time.monotonic()
    if confirm("Para aprovar somente esta ação, digite " + code + " > ").strip() != code:
        print("Cancelado.")
        return None
    require(time.monotonic() - issued < 120, "Código expirado.")
    require(path.resolve() == path and path.stat().st_ino == st.st_ino and path.stat().st_ctime_ns == st.st_ctime_ns and read_file(path) == before,
            "Arquivo alterado após o plano.")
    key = secrets.token_hex(8)
    backup = store / (key + ".bak")
    atomic(backup, before)
    require(read_file(backup) == before, "Backup não confere.")
    record = dict(time=int(time.time()), action=action, identity=identity, before=digest(before), after=digest(after), undo=undo)
    atomic(store / (key + ".json"), json.dumps(record).encode())
    print("Checkpoint", key, flush=True)
    require(path.resolve() == path and path.stat().st_ino == st.st_ino and path.stat().st_ctime_ns == st.st_ctime_ns and read_file(path) == before,
            "Conflito antes da troca.")
    try:
        atomic(path, after, st)
        verify(path, after, action, undo)
        if check and not undo:
            check(action)
            verify(path, after, action, undo)
    except (Exception, KeyboardInterrupt):
        if path.resolve() == path and path.read_bytes() == after:
            atomic(path, before, st)
            require(read_file(path) == before, "Restauração falhou.")
            raise RolledBack("Validação falhou. Estado anterior restaurado e conferido.") from None
        if path.resolve() != path or path.read_bytes() != before:
            raise ValueError("Conflito externo. Inspecione o checkpoint " + key) from None
        raise
    print("Arquivo e resolução IPv4 verificados." if check and not undo
          else "Arquivo verificado. Teste o serviço separadamente.")
    return key


def main():
    require(os.geteuid() == 0 and Path("/run/live/medium").is_mount()
            and "boot=live" in Path("/proc/cmdline").read_text().split(), "Exige Debian Live.")
    require(sys.stdin.isatty(), "Exige confirmação no terminal.")
    target, action, undo, expected = sys.argv[1:]
    require(target in ROOTS and action in FILES, "Plano inválido.")
    root = ROOTS[target]
    if target == "linux":
        require(root.is_mount() and root.resolve() == root and root.stat().st_dev != Path("/").stat().st_dev,
                "Monte o Linux offline em /mnt/rescue-target.")
        require((root / "etc").stat().st_dev == root.stat().st_dev and
                (root / "etc/os-release").is_file(), "Linux offline não reconhecido.")
        subprocess.run(["/usr/bin/findmnt", "-M", str(root), "-o", "SOURCE,TARGET,FSTYPE"], check=True)
        if input("Confirme o alvo acima e backup externo validado digitando BACKUP > ") != "BACKUP":
            return 3
    address = input("IP do DNS confiável > ").strip() if action == "dns" and not undo else ""
    store = Path("/var/lib/rescue-checkpoints")
    key = transaction(root, store, action, address, undo, expected=expected,
                      check=functional if target == "live" else None)
    if key:
        print("Para reverter: /desfazer", target, action, key)
    return 0 if key else 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RolledBack as exc:
        print(exc)
        sys.exit(4)
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        sys.exit("Operação interrompida: " + str(exc))

#!/usr/bin/env python3
"""Verify a marker survives two real live boots on a disposable GPT/ext4 disk."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys


project = Path(__file__).resolve().parents[1]
iso = Path(os.environ.get("RESCUE_ISO", project / "outputs/rescue-os-debian-13.8.0-amd64.iso"))
work = project / "work/qemu-persistence-test"
work.mkdir(parents=True, exist_ok=True)
disk = work / "persistence-disk.img"
partition = work / "persistence-partition.img"
after = work / "persistence-partition-after.img"
if not iso.is_file():
    raise SystemExit(f"ISO ausente: {iso}")
for tool in ("qemu-system-x86_64", "parted", "mkfs.ext4", "debugfs", "e2fsck", "dd"):
    if not shutil.which(tool):
        raise SystemExit(f"Ferramenta ausente: {tool}")

with partition.open("wb") as target:
    target.truncate(507 * 1024 * 1024)
subprocess.run(["mkfs.ext4", "-q", "-F", "-L", "RESCUE-PERSIST", str(partition)], check=True)
with (work / "persistence.conf").open("w", encoding="ascii") as config:
    config.write("/ union\n")
subprocess.run([
    "debugfs", "-w", "-R", f"write {work / 'persistence.conf'} /persistence.conf", str(partition)
], check=True, stdout=subprocess.DEVNULL)
with disk.open("wb") as target:
    target.truncate(512 * 1024 * 1024)
subprocess.run([
    "parted", "-s", str(disk), "mklabel", "gpt", "mkpart", "primary", "ext4", "1MiB", "508MiB"
], check=True)
subprocess.run([
    "dd", f"if={partition}", f"of={disk}", "bs=1M", "seek=1", "conv=notrunc", "status=none"
], check=True)


def validate_marker(label: str) -> None:
    with after.open("wb") as target:
        target.truncate(507 * 1024 * 1024)
    subprocess.run([
        "dd", f"if={disk}", f"of={after}", "bs=1M", "skip=1", "count=507", "status=none"
    ], check=True)
    subprocess.run(["e2fsck", "-f", "-y", str(after)], check=False, stdout=subprocess.DEVNULL)
    subprocess.run(["e2fsck", "-f", "-n", str(after)], check=True, stdout=subprocess.DEVNULL)
    result = subprocess.run([
        "debugfs", "-R", "stat /rw/home/user/x", str(after)
    ], check=False, capture_output=True, text=True)
    if "Inode:" not in result.stdout:
        raise RuntimeError(f"Marcador x não persistiu após {label}: {result.stdout} {result.stderr}")
    print(f"PASS: marcador x encontrado no ext4 após {label}.")


for session, guest_command in (("session-1", "touch x"), ("session-2", "ls x")):
    env = os.environ.copy()
    env["RESCUE_ISO"] = str(iso)
    env["RESCUE_QEMU_DISK"] = str(disk)
    env["RESCUE_GUEST_COMMAND"] = guest_command
    env["RESCUE_QEMU_SCREEN"] = str(work / f"{session}.ppm")
    subprocess.run([sys.executable, str(project / "scripts/qemu-smoke.py")], env=env, check=True)
    validate_marker(session)

print("PASS: persistência RESCUE-PERSIST sobreviveu a duas sessões Debian Live em QEMU/KVM.")

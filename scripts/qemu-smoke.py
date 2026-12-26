#!/usr/bin/env python3
"""Boot the built live ISO in a one-vCPU QEMU VM and capture its console."""

from __future__ import annotations

import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time


project = Path(__file__).resolve().parents[1]
iso = Path(os.environ.get("RESCUE_ISO", project / "outputs/rescue-os-debian-13.8.0-amd64.iso"))
disk_value = os.environ.get("RESCUE_QEMU_DISK")
disk = Path(disk_value) if disk_value else None
boot_disk = os.environ.get("RESCUE_QEMU_BOOT_DISK", "0") == "1"
disk_format = os.environ.get("RESCUE_QEMU_DISK_FORMAT", "raw")
disk_bus = os.environ.get("RESCUE_QEMU_DISK_BUS", "virtio")
guest_command = os.environ.get("RESCUE_GUEST_COMMAND", "rescue-os diagnose")
evidence = Path(os.environ.get("RESCUE_QEMU_SCREEN", project / "work/qemu-smoke/boot.ppm"))
uefi = os.environ.get("RESCUE_QEMU_UEFI", "0") == "1"
if not boot_disk and not iso.is_file():
    raise SystemExit(f"ISO ausente: {iso}")
if boot_disk and (disk is None or not disk.is_file()):
    raise SystemExit("RESCUE_QEMU_BOOT_DISK exige RESCUE_QEMU_DISK válido.")
if disk_format not in {"raw", "qcow2"}:
    raise SystemExit(f"Formato de disco não aceito: {disk_format}")
if disk_bus not in {"virtio", "usb"}:
    raise SystemExit(f"Barramento de disco não aceito: {disk_bus}")
evidence.parent.mkdir(parents=True, exist_ok=True)

with tempfile.TemporaryDirectory(prefix="rescue-os-qemu-") as tmp:
    monitor = Path(tmp) / "monitor.sock"
    accelerator = "kvm" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "tcg"
    command = [
        "qemu-system-x86_64", "-machine", f"accel={accelerator}", "-m", "2048", "-smp", "1",
        "-vga", "std", "-display", "none", "-serial", "none", "-monitor",
        f"unix:{monitor},server,nowait", "-boot", "order=c" if boot_disk else "order=d",
    ]
    if not boot_disk:
        command += ["-cdrom", str(iso)]
    if uefi:
        firmware = Path("/usr/share/OVMF")
        code = firmware / "OVMF_CODE_4M.fd"
        vars_template = firmware / "OVMF_VARS_4M.fd"
        if not code.is_file() or not vars_template.is_file():
            raise SystemExit("OVMF_CODE_4M.fd / OVMF_VARS_4M.fd ausentes; UEFI não pode ser testado.")
        vars_copy = Path(tmp) / "OVMF_VARS_4M.fd"
        vars_copy.write_bytes(vars_template.read_bytes())
        command += [
            "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
            "-drive", f"if=pflash,format=raw,file={vars_copy}",
        ]
    if disk is not None:
        if disk_bus == "usb":
            command += ["-device", "qemu-xhci", "-drive", f"if=none,id=rescueusb,file={disk},format={disk_format}", "-device", "usb-storage,drive=rescueusb"]
        else:
            command += ["-drive", f"file={disk},format={disk_format},if=virtio"]
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    try:
        deadline = time.monotonic() + 25
        while not monitor.exists() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.25)
        if not monitor.exists():
            raise RuntimeError(f"QEMU não abriu o monitor; stderr={process.stderr.read() if process.stderr else ''}")
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(3)
            client.connect(str(monitor))
            time.sleep(0.5)
            try:
                client.recv(4096)
            except TimeoutError:
                pass
            if uefi:
                time.sleep(12)
            client.sendall(b"sendkey ret\n")
            time.sleep(45)
            for character in guest_command:
                key = {" ": "spc", "-": "minus"}.get(character, character)
                client.sendall(f"sendkey {key}\n".encode())
                time.sleep(0.08)
            client.sendall(b"sendkey ret\n")
            time.sleep(3)
            for character in "sync":
                client.sendall(f"sendkey {character}\n".encode())
                time.sleep(0.1)
            client.sendall(b"sendkey ret\n")
            time.sleep(3)
            client.sendall(f"screendump {evidence}\n".encode())
            time.sleep(0.5)
            try:
                response = client.recv(4096).decode(errors="replace")
            except TimeoutError:
                response = ""
            client.sendall(b"info status\n")
            time.sleep(0.2)
            try:
                status = client.recv(4096).decode(errors="replace")
            except TimeoutError:
                status = ""
        process.terminate()
        process.wait(timeout=10)
        if not evidence.is_file() or evidence.stat().st_size < 1024:
            raise RuntimeError(f"QEMU não produziu screenshot válido: {response}")
        with evidence.open("rb") as screenshot:
            magic = screenshot.readline().strip()
            dimensions = screenshot.readline().split()
            max_value = screenshot.readline().strip()
            pixels = screenshot.read()
        if magic != b"P6" or max_value != b"255" or len(dimensions) != 2:
            raise RuntimeError("Screenshot PPM inválido.")
        width, height = map(int, dimensions)
        if len(pixels) != width * height * 3:
            raise RuntimeError("Screenshot PPM truncado.")
        bright = sum(all(channel > 150 for channel in pixels[index:index + 3]) for index in range(0, len(pixels), 3))
        if max(pixels[:3]) > 30 or bright < 1000:
            raise RuntimeError(f"Guest não chegou ao console verificável: {bright} pixels claros; screenshot={evidence}")
        if process.returncode != 0:
            raise RuntimeError(f"QEMU terminou com status {process.returncode}")
        firmware_mode = "UEFI/OVMF" if uefi else "BIOS"
        print(f"PASS: QEMU ({accelerator}, {firmware_mode}) iniciou o live, recebeu `{guest_command}` e permaneceu ativo; screenshot={evidence}; monitor={status.strip()}")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()

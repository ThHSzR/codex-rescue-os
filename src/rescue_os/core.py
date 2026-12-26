from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class Finding:
    check: str
    status: str
    detail: str
    evidence: dict[str, Any]


def command_output(argv: list[str], timeout: float = 5) -> str | None:
    """Run a fixed, read-only host query. Never invoke a shell."""
    try:
        result = subprocess.run(argv, check=False, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def diagnose(root: Path = Path("/")) -> list[Finding]:
    findings = [Finding("platform", "info", "Host platform identified", {
        "system": platform.system(), "release": platform.release(),
        "machine": platform.machine(), "python": platform.python_version(),
        "uid": os.getuid() if hasattr(os, "getuid") else None,
    })]
    usage = shutil.disk_usage(root)
    findings.append(Finding("filesystem", "info", f"Filesystem available: {usage.free} bytes", {
        "path": str(root), "total_bytes": usage.total,
        "used_bytes": usage.used, "free_bytes": usage.free,
    }))
    for name, argv in (("block_devices", ["lsblk", "-J", "-o", "NAME,TYPE,SIZE,FSTYPE,LABEL,MOUNTPOINTS,RO,RM"]),
                       ("mounts", ["findmnt", "-J"]),
                       ("ip_addresses", ["ip", "-j", "address", "show"]),
                       ("routes", ["ip", "-j", "route", "show"])):
        raw = command_output(argv)
        payload = json.loads(raw) if raw else None
        if name == "mounts" and payload:
            payload = {"filesystems": len(payload.get("filesystems", []))}
        elif name == "block_devices" and payload:
            def summarize(devices: list[dict[str, Any]]) -> list[dict[str, Any]]:
                return [{k: item.get(k) for k in ("name", "type", "size", "fstype", "mountpoints", "ro", "rm")}
                        | ({"children": summarize(item["children"])} if item.get("children") else {})
                        for item in devices]
            payload = {"blockdevices": summarize(payload.get("blockdevices", []))}
        findings.append(Finding(name, "ok" if raw is not None else "unavailable",
                                "Read-only system query" if raw is not None else "Command unavailable or failed",
                                {"json": payload}))
    return findings


def validate_device_mutation(device: str, *, confirmed: bool = False) -> None:
    """V1 policy: no raw block device mutation is currently implemented."""
    if not device.startswith("/dev/"):
        raise ValueError("target must be an explicit /dev path")
    if not confirmed:
        raise PermissionError("device operation requires an explicit confirmation")
    raise PermissionError("raw block-device writes are disabled in V1")


def append_audit(path: Path, actor: str, action: str, result: str, evidence: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    event = {"time_unix": time.time(), "actor": actor, "action": action,
             "result": result, "evidence": evidence}
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(event, sort_keys=True) + "\n")


def independent_validate(path: Path) -> dict[str, Any]:
    """Check audit JSONL structure without trusting the producer's in-memory result."""
    count = 0
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            event = json.loads(line)
            required = {"time_unix", "actor", "action", "result", "evidence"}
            if not required.issubset(event):
                raise ValueError(f"audit line {line_number} is missing required fields")
            if not isinstance(event["time_unix"], (float, int)) or not isinstance(event["evidence"], dict):
                raise ValueError(f"audit line {line_number} has invalid field types")
            count += 1
    return {"valid": True, "events": count}

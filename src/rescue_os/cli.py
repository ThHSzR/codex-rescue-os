from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from .core import append_audit, diagnose, independent_validate, validate_device_mutation


def main() -> int:
    parser = argparse.ArgumentParser(prog="rescue-os", description="Diagnóstico local somente leitura")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("diagnose", help="coletar informações do host sem alterar estado")
    audit = sub.add_parser("audit", help="validar um log JSONL de auditoria")
    audit.add_argument("path", type=Path)
    blocked = sub.add_parser("device-write", help="placeholder protegido; escrita em bloco está desativada")
    blocked.add_argument("device")
    blocked.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    log_value = os.environ.get("RESCUE_OS_AUDIT")
    log = Path(log_value) if log_value else Path.home() / ".local/state/rescue-os/audit.jsonl"
    if args.command == "diagnose":
        findings = diagnose()
        for finding in findings:
            print(json.dumps(finding.__dict__, ensure_ascii=False, sort_keys=True))
        try:
            append_audit(log, str(os.getuid()), "diagnose", "completed", {"finding_count": len(findings)})
        except OSError as exc:
            print(f"auditoria não gravada em {log}: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.command == "audit":
        print(json.dumps(independent_validate(args.path), sort_keys=True))
        return 0
    try:
        validate_device_mutation(args.device, confirmed=args.confirm)
    except (ValueError, PermissionError) as exc:
        append_audit(log, str(os.getuid()), "device-write", "blocked", {"device": args.device, "reason": str(exc)})
        parser.exit(2, f"bloqueado: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

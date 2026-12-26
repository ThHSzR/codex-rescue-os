"""Emit only fixed event labels from new Live records. No transcript or auth files."""
from pathlib import Path
import hashlib
import json
import socket
import ssl
import time

home = Path.home()
cli = home / '.rescue/bin/codex'
log = home / '.local/state/rescue-os/audit.jsonl'
offset = log.stat().st_size if log.exists() else 0
with cli.open('rb') as binary:
    if hashlib.file_digest(binary,'sha256').hexdigest() != '046cfe6da4cb02263537141873d63f8a7b457062aabc4a47d99a08c37ccec51b':
        raise SystemExit('Binary mismatch')
print('LIVE_CLI_OK')
for _ in range(12):
    try:
        with socket.create_connection(('auth.openai.com',443),timeout=6) as s:
            with ssl.create_default_context().wrap_socket(s,server_hostname='auth.openai.com'):
                print('AUTH_TLS_OK')
                break
    except OSError:
        time.sleep(3)
else:
    print('AUTH_TLS_FAILED')
seen = False
while True:
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            if (proc/'exe').resolve(strict=True) != cli:
                continue
            name = (proc/'cmdline').read_bytes().split(b'\0')[1]
            if name == b'login' and not seen:
                print('DEVICE_LOGIN_STARTED')
                seen = True
            if name == b'exec' and seen:
                print('LIVE_EXEC_STARTED')
                seen = False
        except (OSError, IndexError):
            pass
    if log.exists():
        with log.open('rb') as f:
            f.seek(offset)
            for line in f:
                if not line.endswith(b'\n'):
                    break
                offset += len(line)
                try:
                    item = json.loads(line)
                    if item['action']=='chat' and item['evidence'].get('provider')=='codex':
                        if item['result'] in ('started','completed','interrupted'):
                            print('CODEX_'+item['result'].upper())
                    if item['action']=='planner' and item['result'] in ('selected','observed','hipotese','inconclusivo','rejected','interrupted'):
                        print('PLAN_'+item['result'].upper())
                except (ValueError, KeyError, TypeError, AttributeError):
                    pass
    time.sleep(1)

#!/bin/bash
# Private user and mount namespaces, only temporary fixtures.
set -euo pipefail
cd "$(dirname "$0")/.."
lab=$(mktemp -d)
trap 'rm -rf -- "$lab"' EXIT
export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
unshare --user --map-root-user --mount --propagation private bash -eu -s "$lab" <<'INNER'
cd "$1"
umask 022
mkdir lower upper merged
mount -t tmpfs tmpfs upper
mkdir upper/data upper/work lower/etc
printf '# original\n' > lower/etc/hosts
mount -t overlay overlay -o lowerdir=lower,upperdir=upper/data,workdir=upper/work,xino=off merged
python3 - <<'PY'
from pathlib import Path
from rescue_os import planner, repair
root = Path.cwd()/'merged'
path = root/'etc/hosts'
print('is_mount',path.is_mount(),'file_mount',repair.file_mount(path))
assert path.is_mount() and not repair.file_mount(path)
stamp = planner.snapshot(root,'localhost')
assert stamp
def approve(prompt):
    return prompt.split()[-2]
store = Path.cwd()/'vault'
key = repair.transaction(root,store,'localhost',expected=stamp,confirm=approve)
assert path.read_bytes()==b'# original\n127.0.0.1 localhost\n'
repair.transaction(root,store,'localhost',undo=key,confirm=approve)
assert path.read_bytes()==b'# original\n'
print('PASS overlay copy-up and undo')
PY
touch bind-source
mount --bind bind-source merged/etc/hosts
python3 - <<'PY'
from pathlib import Path
from rescue_os import planner, repair
root = Path.cwd()/'merged'
assert repair.file_mount(root/'etc/hosts')
assert planner.snapshot(root,'localhost') is None
try:
    repair.transaction(root,Path.cwd()/'vault','localhost',confirm=lambda _: exit(1))
except ValueError as e:
    assert 'montagem recusada' in str(e)
else:
    raise AssertionError
print('PASS file bind mount blocked')
PY
INNER

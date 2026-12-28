"""Migrate only known V1 console files on the prepared Kingston."""
import hashlib
import os
from pathlib import Path
import runpy
import stat
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
BACKUP = ROOT / 'work/lazarus-backup/console'
PREVIOUS = {
    'etc/rescue-welcome.ansi': 'a35cfbd46e3e846ed43921102653c7a6cf31b237abd2836c60f63f97d78d2b79',
    'etc/systemd/system/rescue-welcome.service': '96b321aefc42e58d8bfaf284cd43bf50ecc011216ce7f30c6ac1a7c4b7b525dc',
    'home/user/.rescue-menu.py': 'd723013eae9d4f133d09b0073f4c2ef4f6359aabc592f5410721c3e599053bee',
    'home/user/.rescue/console_ui.py': '4a1e46c358bbf895019f75b2f9539e76e27b6b19e0d0c7409e3eebb6f29477f3',
    'home/user/.rescue/orchestrator.py': '96d27d5c98a4c2d9adf91b11ff6fa0499620374dd71833bc155c4a93a1e45119',
    'home/user/.rescue/planner.py': 'f4d221a57b5d92540083ba6960b39a911fc1e46aff28afd979304b820806302d',
}


PROFILE = ['home/user/.profile']
STAGE21 = {
    'etc/rescue-welcome.ansi': '841a0b8f2e7a1e2df6be6e0a59c3af0391d545690b2d561a94623ca6fd7c8b3b',
    'home/user/.rescue-menu.py': '6fdfbcb0180f98f125eb03cc76275405e0b2539854b0e9e4dd2ecd27685db87c',
    'home/user/.rescue/console_ui.py': '7b0362af3ecb367b602656d68f0b48dff21020dcd387053b112930ff5b447171',
    'home/user/.rescue/orchestrator.py': '840b0d24391647b69a902c045ffa45069df334ff1a535fe43e7b12e8b47920ec',
}


def require(ok, path):
    if not ok:
        raise ValueError(f'Unexpected file or device state: {path}')


def content(path, root):
    st = path.lstat()
    require(path.resolve() == path and stat.S_ISREG(st.st_mode) and st.st_nlink == 1
            and st.st_dev == root.stat().st_dev and st.st_size < 1048576, path)
    return path.read_bytes()


def replace(path, data):
    st = path.stat()
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            os.fchown(fd, st.st_uid, st.st_gid)
            os.fchmod(fd, stat.S_IMODE(st.st_mode))
            stream.flush()
            os.fsync(fd)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def plan(root, mapping):
    changes = {}
    for key, expected in PREVIOUS.items():
        path = root / key
        old = content(path, root)
        require(hashlib.sha256(old).hexdigest() == expected, path)
        if key.startswith('etc/'):
            new = mapping[Path(key)].encode()
        else:
            module = 'menu.py' if path.name == '.rescue-menu.py' else path.name
            new = (ROOT/'src/rescue_os'/module).read_bytes()
        changes[path] = (old, new)
    if not PROFILE:
        return changes
    profile = root/'home/user/.profile'
    old = content(profile, root)
    marker, body = (ROOT/'scripts/menu-login.sh').read_bytes().split(b'\n', 1)
    require(old.count(body) == 1, profile)
    head, tail = old.split(body)
    prefix, line = head.rstrip(b'\n').rsplit(b'\n', 1)
    require(line.startswith(b'# ') and line.endswith(b' - tty1'), profile)
    changes[profile] = (old, prefix+b'\n'+marker+b'\n'+body+tail)
    return changes


def main(mode):
    os.environ['PATH'] = '/usr/sbin:/usr/bin:/sbin:/bin'
    install = runpy.run_path(str(ROOT/'scripts/console/install.py'))
    root = install['locate']()
    require(BACKUP.parent.resolve() == BACKUP.parent and BACKUP.parent.stat().st_uid == 0,
            BACKUP.parent)
    if mode == 'install':
        changes = plan(root, install['FILES'])
        BACKUP.mkdir(mode=0o700)
        for path, (old, new) in changes.items():
            for ext, data in [('old', old), ('new', new)]:
                file = BACKUP/(path.name+'.'+ext)
                with file.open('xb') as out:
                    out.write(data)
                    out.flush()
                    os.fsync(out.fileno())
                require(file.read_bytes() == data, file)
    else:
        changes = {}
        for key in [*PREVIOUS, *PROFILE]:
            path = root/key
            changes[path] = tuple((BACKUP/(path.name+'.'+ext)).read_bytes()
                                  for ext in ('new','old'))
    for path, (old, _) in changes.items():
        require(content(path, root) == old, path)
    if mode != 'verify':
        completed = []
        try:
            for path, (old, new) in changes.items():
                require(content(path, root) == old, path)
                replace(path, new)
                completed.append(path)
                require(content(path, root) == new, path)
        except Exception:
            for path in reversed(completed):
                old, new = changes[path]
                if content(path, root) == new:
                    replace(path, old)
            raise
    print(mode, len(changes), 'OK')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--from-stage21']:
        BACKUP = ROOT / 'work/phoenix-backup/console'
        PREVIOUS = STAGE21
        PROFILE = []
        del sys.argv[1]
    require(sys.argv[1:] in (['install'], ['verify'], ['restore']), 'mode')
    main(sys.argv[1])

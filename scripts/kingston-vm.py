from gi.repository import Gio,GLib
import os,fcntl
path='/dev/disk/by-id/usb-Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0'
dev=os.path.realpath(path)
bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
res,fds=bus.call_with_unix_fd_list_sync('org.freedesktop.UDisks2','/org/freedesktop/UDisks2/block_devices/'+os.path.basename(dev),'org.freedesktop.UDisks2.Block','OpenForBackup',GLib.Variant('(a{sv})',({},)),None,Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,300000,None,None)
fd=fds.get(res.unpack()[0])
assert os.fstat(fd).st_rdev==os.stat(path).st_rdev and fcntl.fcntl(fd,3)&3==0
print(dev,os.pread(fd,2,510).hex())

import subprocess as sp, time, tempfile, shutil, socket
from pathlib import Path
assert os.pread(fd,2,510)==bytes.fromhex('55aa')
assert not sp.check_output(['lsblk','-nro','MOUNTPOINTS',dev]).strip()
with tempfile.TemporaryDirectory(dir='work') as tmp:
    overlay=tmp+'/usb.qcow2'
    sp.run(['qemu-img','create','-u','-f','qcow2','-F','raw','-b','/dev/fdset/1',overlay,str(os.lseek(fd,0,2))],check=True)
    for mode in (('uefi',) if os.getenv('RESCUE_UEFI_ONLY') == '1' else ('bios',) if os.getenv('RESCUE_BIOS_ONLY') == '1' else ('uefi','bios')):
        mon=tmp+'/'+mode
        args=['qemu-system-x86_64','-enable-kvm','-m','2048','-smp','1','-nic','none','-display','none','-monitor','unix:'+mon+',server=on,wait=off','-add-fd',f'fd={fd},set=1','-device','qemu-xhci','-blockdev','driver=host_device,filename=/dev/fdset/1,node-name=physical,read-only=on','-blockdev','driver=raw,file=physical,node-name=base,read-only=on','-blockdev','driver=qcow2,node-name=stick,backing=base,file.driver=file,file.filename='+overlay,'-device','usb-storage,drive=stick,bootindex=1']
        firmware_test = os.getenv('RESCUE_FIRMWARE_TEST') == '1'
        if firmware_test:
            if os.getenv('RESCUE_CONSOLE_TEST') != '1' or sum(
                os.getenv(k) == '1' for k in ('RESCUE_BIOS_ONLY','RESCUE_UEFI_ONLY')
            ) != 1 or os.getenv('RESCUE_REPAIR_LAB') == '1':
                raise ValueError('Select console test and exactly one firmware, without lab disk')
            if mode == 'bios':
                args += ['-bios','/usr/share/seabios/bios-256k.bin']
        secure = os.getenv('RESCUE_SECURE_BOOT') == '1'
        if secure and (mode != 'uefi' or not firmware_test):
            raise ValueError('Secure Boot needs UEFI firmware test')
        if mode=='uefi':
            suffix = '.ms' if secure else ''
            if secure:
                args += ['-machine','q35,smm=on','-global','driver=cfi.pflash01,property=secure,value=on']
            shutil.copyfile(f'/usr/share/OVMF/OVMF_VARS_4M{suffix}.fd',tmp+'/vars')
            args+=['-drive',f'if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M{suffix}.fd','-drive','if=pflash,format=raw,file='+tmp+'/vars']
        lab=os.getenv('RESCUE_REPAIR_LAB') == '1'
        if lab:
            if mode != 'uefi':
                raise RuntimeError('Use RESCUE_UEFI_ONLY=1')
            args+=['-smbios','type=1,product=RESCUE-LAB-OVERLAY','-drive','if=none,id=labdisk,format=raw,readonly=on,file=work/lab.iso',
                   '-device','usb-storage,drive=labdisk,removable=on',
                   '-serial','unix:'+tmp+'/serial,server=on,wait=off']
        p=sp.Popen(args,pass_fds=(fd,))
        try:
            time.sleep(2)
            if p.poll()!=None: raise RuntimeError(p.returncode)
            with socket.socket(socket.AF_UNIX) as sock:
                sock.connect(mon)
                def send(line):
                    sock.sendall((line+chr(10)).encode())
                    time.sleep(.15)
                    sock.setblocking(False)
                    try: sock.recv(65536)
                    except BlockingIOError: pass
                    sock.setblocking(True)
                def shot(name):
                    base=(str(dest/name) if firmware_test else 'work/chat-'+mode+'-'+name)
                    send('screendump '+base+'.ppm')
                    time.sleep(.6)
                    sp.run(['convert',base+'.ppm',base+'.png'],check=True)
                    print(base,flush=True)
                def keys(cmd):
                    for c in cmd: send('sendkey '+('shift-'+c.lower() if c.isupper() else {'&':'shift-7','*':'shift-8','/':'slash',' ':'spc','-':'minus','.':'dot'}.get(c,c)))
                    send('sendkey ret')
                    time.sleep(2)
                if firmware_test:
                    dest = Path(tempfile.mkdtemp(prefix='firmware-'+mode+'-', dir='work'))
                    print(dest, flush=True)
                time.sleep(10)
                shot('menu')
                if os.getenv('RESCUE_CONSOLE_TEST') == '1':
                    import hashlib
                    if not firmware_test:
                        dest = Path(tempfile.mkdtemp(prefix='console-', dir='work'))
                    print(dest, flush=True)
                    frame = Path(tmp)/'boot.ppm'
                    previous = None
                    if not firmware_test:
                        send('sendkey ret')
                    start = time.monotonic()
                    while time.monotonic()-start < (int(os.getenv("RESCUE_BOOT_WAIT","240")) if os.getenv("RESCUE_BENCH_TEST")=="1" else 115 if firmware_test else 100):
                        send('screendump '+str(frame))
                        digest = hashlib.sha256(frame.read_bytes()).digest()
                        if digest != previous:
                            elapsed = int((time.monotonic()-start)*1000)
                            sp.run(['convert',frame,dest/f'{elapsed:06}.png'],check=True)
                            previous = digest
                        time.sleep(1.5 if firmware_test else .6)
                    if firmware_test:
                        shot('chat')
                    if os.getenv('RESCUE_BRAND_TEST') == '1':
                        shot('lazarus-chat')
                        keys('teclado')
                        shot('lazarus-keyboard')
                        keys('0')
                        keys('qr')
                        shot('lazarus-qr')
                    keys('menu')
                    shot('console-tools')
                    if firmware_test and os.getenv("RESCUE_BENCH_TEST")=="1":
                        keys("7")
                        shot("bench")
                        for item in ("sistema", "placa", "imagens", "volumes", "redelocal"):
                            keys(item)
                            shot("bench-"+item)
                            keys("")
                        keys("0")
                    if firmware_test:
                        keys('1')
                        time.sleep(4)
                        shot('local-diagnosis')
                        keys('')
                    if firmware_test and mode=="bios" and os.getenv("RESCUE_BENCH_TEST")=="1":
                        keys("6")
                        keys("2")
                        keys("")
                        keys("0")
                        keys("clear")
                        keys("cd .rescue/toolkit/bin")
                        keys("./ddrescue --version")
                        keys("./sgdisk --version")
                        shot("toolkit")
                        keys("clear")
                        keys("./grub-script-check /run/live/medium/boot/grub/grub.cfg && echo grub-ok")
                        keys("./ddrescue -q -n /etc/os-release /tmp/copy /tmp/map")
                        keys("./ddrescuelog -D /tmp/map && cmp /etc/os-release /tmp/copy && echo copy-ok")
                        shot("toolkit-test")
                    if secure:
                        # Switch only the disposable guest to US before sending shell keys.
                        keys('6')
                        keys('2')
                        keys('')
                        keys('0')
                        keys('clear')
                        keys('cd /sys/firmware/efi/efivars')
                        for variable in ('SecureBoot', 'SetupMode'):
                            keys('od -An -tu1 -j4 '+variable+'-*')
                        keys('cat /sys/kernel/security/lockdown')
                        shot('secure-state')
                        if os.getenv("RESCUE_BENCH_TEST")=="1":
                            keys("cd")
                            keys("python3 .rescue/bootlab.py")
                            shot("bootlab")
                            keys("clear")
                            keys("python3 .rescue/remote.py")
                            shot("ssh-lab")
                    send('system_powerdown')
                    try:
                        p.wait(timeout=25 if firmware_test else 15)
                        if firmware_test:
                            print('ACPI exit', p.returncode, flush=True)
                    except sp.TimeoutExpired:
                        print('Timeout ACPI, encerrando VM descartável')
                    continue
                keys('')
                time.sleep(115 if lab else 50)
                shot('console')
                # Physical ABNT2 keys, then select US for HMP's US key names.
                for key in ('semicolon','shift-semicolon','slash','shift-slash'):
                    send('sendkey '+key)
                shot('br-keys')
                send('sendkey ctrl-u')
                keys('menu')
                shot('tools')
                keys('6')
                shot('keyboard')
                keys('2')
                send('sendkey semicolon')
                shot('us-keys')
                keys('')
                if lab:
                    keys('0')
                    keys('sudo mount -r -t iso9660 -L RESCUELAB /mnt')
                    keys('bash /mnt/run')
                    shot('lab')
                    sock.close()
                    sp.run(['/usr/bin/python3','-u','scripts/usb-lab/provider.py',tmp+'/serial'],
                           timeout=600, check=True)
                    with socket.socket(socket.AF_UNIX) as sock:
                        sock.connect(mon)
                        send('system_powerdown')
                    p.wait(timeout=60)
                    break
                keys('5')
                keys('/sondas')
                shot('catalog')
                keys('/aplicar')
                shot('no-offer')
                keys('sem internet e disco lento')
                shot('investigation')
                keys('/reparar live localhost')
                shot('guard')
                keys('')
                keys('/versao')
                shot('version')
                keys('/local')
                shot('offline')
                keys('/menu')
                keys('1')
                shot('menu-diagnostic')
                keys('')
                keys('0')
                keys('rescue-os diagnose')
                shot('diagnose')
                keys('touch kingstonvone' if mode=='uefi' else 'ls kingstonvone')
                keys('sync')
                shot('marker')
                send('system_powerdown')
                try: p.wait(timeout=15)
                except sp.TimeoutExpired: pass
        finally:
            if p.poll()==None: p.terminate()
            p.wait()

"""Run the physical Live via private VNC. Check the public QR preview before authentication only."""
import os, socket, subprocess as sp, tempfile, shutil, time, fcntl
from pathlib import Path
from gi.repository import Gio, GLib

os.umask(0o077)
usb=Path('/dev/disk/by-id/usb-Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0')
dev=usb.resolve(strict=True)
assert sp.check_output(['lsblk','-bdno','SIZE,RM,TRAN',dev]).split()==[b'15483273216',b'1',b'usb']
assert not sp.check_output(['lsblk','-nro','MOUNTPOINTS',dev]).strip()
sp.run(['xorriso','-as','mkisofs','-quiet','-R','-V','LIVELOGIN','-o','work/login.iso','scripts/live-login'],check=True)
bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
res,fds=bus.call_with_unix_fd_list_sync('org.freedesktop.UDisks2','/org/freedesktop/UDisks2/block_devices/'+dev.name,'org.freedesktop.UDisks2.Block','OpenForBackup',GLib.Variant('(a{sv})',({},)),None,Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,300000,None,None)
fd=fds.get(res.unpack()[0])
assert os.fstat(fd).st_rdev==usb.stat().st_rdev and fcntl.fcntl(fd,3)&3==0
assert not sp.check_output(['lsblk','-nro','MOUNTPOINTS',dev]).strip()
print('KINGSTON_READ_ONLY')
with tempfile.TemporaryDirectory(dir='/tmp',prefix='rescue-live-') as tmp:
    overlay=tmp+'/usb.qcow2'
    sp.run(['qemu-img','create','-q','-u','-f','qcow2','-F','raw','-b','/dev/fdset/1',overlay,str(os.lseek(fd,0,2))],check=True)
    shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd',tmp+'/vars')
    args=['qemu-system-x86_64','-enable-kvm','-name','Codex Rescue OS - Kingston','-m','2560','-smp','1',
          '-nic','user,model=e1000,ipv6=off','-display','none','-vnc','unix:'+tmp+'/vnc',
          '-monitor','unix:'+tmp+'/mon,server=on,wait=off','-add-fd',f'fd={fd},set=1',
          '-device','qemu-xhci','-blockdev','driver=host_device,filename=/dev/fdset/1,node-name=physical,read-only=on',
          '-blockdev','driver=raw,file=physical,node-name=base,read-only=on',
          '-blockdev','driver=qcow2,node-name=stick,backing=base,file.driver=file,file.filename='+overlay,
          '-device','usb-storage,drive=stick,bootindex=1',
          '-drive','if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd',
          '-drive','if=pflash,format=raw,file='+tmp+'/vars','-smbios','type=1,product=RESCUE-LOGIN',
          '-drive','if=none,id=observer,format=raw,readonly=on,file=work/login.iso',
          '-device','usb-storage,drive=observer,removable=on','-serial','unix:'+tmp+'/serial,server=on,wait=off']
    with sp.Popen(args,pass_fds=(fd,)) as vm:
        try:
            time.sleep(3)
            if vm.poll() is not None:
                raise RuntimeError('VM indisponível')
            Path('work/login-socket').write_text(tmp)
            viewer=Path('work/live-gui/usr/bin/xtigervncviewer')
            env=dict(os.environ,LD_LIBRARY_PATH=str(Path('work/live-gui/usr/lib/x86_64-linux-gnu').resolve()),
                     XDG_CONFIG_HOME=tmp, XDG_STATE_HOME=tmp)
            sp.Popen([str(viewer) if viewer.exists() else 'xtigervncviewer','-SendClipboard=0','-AcceptClipboard=0',
                      '-SendPrimary=0','-SetPrimary=0',tmp+'/vnc'],env=env,stderr=sp.DEVNULL,stdout=sp.DEVNULL)
            with socket.socket(socket.AF_UNIX) as mon, socket.socket(socket.AF_UNIX) as serial:
                mon.connect(tmp+'/mon')
                serial.connect(tmp+'/serial')
                def key(k):
                    mon.sendall(('sendkey '+k+'\n').encode())
                    time.sleep(.17)
                def line(cmd):
                    for c in cmd:
                        key('shift-'+c.lower() if c.isupper() else {'/':'kp_divide',' ':'spc','-':'minus','.':'dot'}.get(c,c))
                    key('ret')
                    time.sleep(2)
                time.sleep(13)
                key('ret')
                print('BOOT_STARTED')
                time.sleep(115)
                line('menu')
                line('0')
                line('sudo mount -r -t iso9660 -L LIVELOGIN /mnt')
                line('bash /mnt/run')
                print('OBSERVER_REQUESTED')
                for event in serial.makefile('rb'):
                    if event.strip() in (b'LIVE_CLI_OK',b'AUTH_TLS_OK',b'AUTH_TLS_FAILED',b'DEVICE_LOGIN_STARTED',b'LIVE_EXEC_STARTED',
                                         b'CODEX_STARTED',b'CODEX_COMPLETED',b'CODEX_INTERRUPTED',b'PLAN_SELECTED',b'PLAN_OBSERVED',
                                         b'PLAN_HIPOTESE',b'PLAN_INCONCLUSIVO',b'PLAN_REJECTED',b'PLAN_INTERRUPTED'):
                        print(event.decode().strip())
                    if event.strip()==b'AUTH_TLS_OK':
                        time.sleep(3)
                        if os.getenv('RESCUE_CHECK_QR') == '1':
                            # Wait for tty1 to finish reloading the menu. Never capture after /login.
                            scanner=Path('work/qrtools/usr/bin/zbarimg')
                            scanenv=dict(os.environ, LD_LIBRARY_PATH=str(Path('work/qrtools/usr/lib/x86_64-linux-gnu').resolve()))
                            for attempt in range(3):
                                key('ctrl-u')
                                line('qr')
                                frame=Path(tmp)/f'preview-{attempt}.ppm'
                                try:
                                    mon.sendall(f'screendump {frame}\n'.encode())
                                    time.sleep(1)
                                    scan=sp.run([str(scanner) if scanner.exists() else 'zbarimg','--nodbus','-q','--raw',str(frame)],
                                                capture_output=True, timeout=10, env=scanenv)
                                    if scan.returncode==0 and scan.stdout.strip()==b'https://auth.openai.com/codex/device':
                                        print('PUBLIC_QR_OK')
                                        break
                                except (OSError,sp.TimeoutExpired):
                                    print('PUBLIC_QR_UNAVAILABLE')
                                    break
                                finally:
                                    frame.unlink(missing_ok=True)
                            else:
                                print('PUBLIC_QR_FAILED')
                        line('/login')
                        mon.close()
            vm.wait()
        finally:
            if vm.poll() is None:
                vm.terminate()
            Path('work/login-socket').unlink(missing_ok=True)

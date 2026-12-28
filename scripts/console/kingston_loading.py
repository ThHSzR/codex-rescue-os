"""V1 Kingston only. Backup and compare via read-only descriptors before patching."""
import fcntl
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import sys

USB = Path('/dev/disk/by-id/usb-Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0')
PART = Path(str(USB)+'-part1')
START = 64*512
END = START+2022080512
SAVE = Path('work/lazarus-base-backup')
IMAGES = [
    ('outputs/rescue-os-debian-13.8.0-amd64.iso','1ec64e011196808fd7422403830125fdf3927e1b3c6e11210680937a69477621'),
    ('outputs/lazarus-direct.iso','4862fae15387f55358ec78cc511cb766ea00440b1cfca6a816c8524efceb2066'),
]
REGIONS = sorted([
    (1419730944,114076087,'3f7479a243f5c01123186f83774c919260678c312ebdcf59fddb2c192ef2ce1e','e44f14f18adeb8b0cebe7fe897f91400c2f6ae26e2ebc3cdfc98253bbaed260e'),
    (1545981952,78531,'699809d03dad21f05a28ec79c00031c9940fd6f462d9e09219fe4c0ffacf3972','6b2b24877a191660bb534e58649ae3a50c30838ed440acb246b377641583a991'),
    (2021175296,107235,'28b01994d10f085bdbeb929baa065804a44f28b27cdcc03f328a21915004b0f3','c4d361a36a256b9101ce42c9c191035f5e2ca533083de8896af52cd22121a863'),
    (2021283840, 1811, '7481584dc142ecb2d6e3097f4156d8f84e19935d5c77bdbecceecbf4ba248fcf', '511fd1c3a36b7efa6f488621e23536383f546a8069cae43897e12b09c80e5755'),
    (132476928, 57, 'd047433cc564cc9c96ef1cd66ca20cc6e228ab1a28042cec815dd91f814b0454', 'da742e1b04e7b1b40cd753388a3a1afaebc288257b0793ba1f4ad04653cc1ac4'),
    (2021285888, 406, '914f8ad9746191c5d3d4ac2c7ef1234b95e64898979fa8ef4507613cda6c498c', '7fdb46ec518afeba2d18acd20e488ffc7623d7aac61343309f0a23adbad138a9'),
])


def _set_previous(previous):
    sources = dict(zip((1419730944, 1545981952, 2021175296), previous, strict=True))
    REGIONS[:] = [(pos,n,sources.get(pos,old),new) for pos,n,old,new in REGIONS]


def from_stage20():
    """Use the already installed loading image as source, retaining its own backup."""
    global SAVE
    SAVE = Path('work/lazarus-backup')
    IMAGES[0] = ('outputs/rescue-os-loading.iso', 'd3077151ee34dbeffe4f03bede75bc0cee3146d365400a3f2dac3be21f4f129b')
    previous = (
        'b45ec5a7cfb6c7a3d1d5056ea2709a0e5bb290816ae8ad082706c3f5e58b3719',
        '8621c8f835596100854c8e48ac6b6715000556c965c7ec85e3f73776defe2eb1',
        '5be6937495dd9b1b01706c105328622eaee74e7218c3b7172ca4e34a5a5ed974',
    )
    _set_previous(previous)


def from_stage21():
    global SAVE
    SAVE = Path('work/phoenix-backup')
    IMAGES[0] = ('outputs/lazarus-os-loading.iso', 'b4935e132171f768550f8a82afc3b54d1dee73e02bd1f4282f31338886b35c01')
    previous = (
        '69d69b3d9fc05737325e62a3859d2a48629d2c76b35708698f4ddc5ecc32ddbf',
        '2fcf3abfd32d8bec7744187ad38fc2ee3545f65e710cbcd2d6c4831dfb012c7d',
        '7b98c8b5943d199185a3bec1111b9d70a4c031ec8272a44050356f7d5d52a64c',
    )
    _set_previous(previous)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identify():
    disk = USB.resolve(strict=True)
    require(USB.is_block_device() and PART.is_block_device(), 'device')
    def query(*cmd):
        return subprocess.check_output(cmd, text=True).split()
    require(query('lsblk','-bdno','SIZE,RM,TRAN,MODEL',disk) ==
            ['15483273216','1','usb','DataTraveler','2.0'], 'model')
    require(not query('lsblk','-nro','MOUNTPOINTS',disk), 'mounted')
    for i, (start, size) in enumerate([(64,2022080512),(4384,3407872),(3983360,13443792896)],1):
        part = Path(str(USB)+'-part'+str(i))
        require(query('lsblk','-bdno','PKNAME,START,SIZE',part) ==
                [disk.name,str(start),str(size)], 'layout')
    return disk


def read(fd, pos, size):
    data = os.pread(fd,size,pos)
    require(len(data)==size,'short read')
    return data


def compare(fd, image, begin, end):
    image.seek(begin)
    for pos in range(begin,end,1048576):
        size = min(end-pos,1048576)
        require(read(fd,pos,size)==image.read(size),f'mismatch near {pos}')


def check_image(fd, version):
    path, expected = IMAGES[version]
    with open(path,'rb') as image:
        require(hashlib.file_digest(image,'sha256').hexdigest()==expected,'ISO digest')
        efi = 4384*512
        compare(fd,image,512,efi)
        image.seek(efi)
        original = image.read(3407872)
        actual = read(fd,efi,len(original))
        print('EFI differing sectors', [i//512 for i in range(0,len(actual),512) if original[i:i+512]!=actual[i:i+512]][:20],flush=True)
        compare(fd,image,efi+len(actual),os.fstat(image.fileno()).st_size)
    print('ISO outside MBR and EFI matches',expected,flush=True)


def backup_or_verify(version):
    disk = identify()
    fd = os.open(USB,os.O_RDONLY|os.O_EXCL)
    try:
        require(os.fstat(fd).st_rdev==disk.stat().st_rdev,'disk')
        os.posix_fadvise(fd,0,0,os.POSIX_FADV_DONTNEED)
        check_image(fd,version)
        if not version:
            SAVE.mkdir(mode=0o700)
        for offset,n,*hashes in REGIONS+[(0,512),(4384*512,3407872)]:
            data = read(fd,offset,n)
            if hashes:
                require(digest(data)==hashes[version],'region')
            file = SAVE/str(offset)
            if not version:
                with file.open('xb') as out:
                    out.write(data)
                    out.flush()
                    os.fsync(out.fileno())
            require(digest(file.read_bytes())==(hashes[0] if hashes else digest(data)),'backup')
            print(offset,n,digest(data),flush=True)
    finally:
        os.close(fd)


def plan(fd, version):
    blocks = []
    for offset, size, *hashes in REGIONS:
        require(4384*512+3407872 <= offset and offset+size <= END, 'extent')
        current = read(fd,offset-START,size)
        require(digest(current)==hashes[1-version], 'unexpected current region')
        backup = (SAVE/str(offset)).read_bytes()
        require(digest(backup)==hashes[0], 'bad backup')
        if version:
            with open(IMAGES[1][0],'rb') as src:
                src.seek(offset)
                target = src.read(size)
        else:
            target = backup
        require(digest(target)==hashes[version], 'bad target')
        blocks.append((offset-START,current,target))
    return blocks


def replace(fd, blocks):
    def commit(rows):
        for pos, data in rows:
            require(os.pwrite(fd,data,pos)==len(data), 'short write')
        os.fsync(fd)
        fcntl.ioctl(fd,0x1261)  # Linux BLKFLSBUF, first partition only
        for pos, data in rows:
            require(read(fd,pos,len(data))==data,'readback')
    try:
        commit([(p,new) for p,old,new in blocks])
    except Exception:
        commit([(p,old) for p,old,new in blocks])
        raise


def apply(version):
    disk = identify()
    expected = PART.stat().st_rdev
    fd = os.open(PART,os.O_RDWR|os.O_EXCL)
    try:
        require(os.fstat(fd).st_rdev==expected and identify()==disk, 'changed device')
        require(os.lseek(fd,0,2)==END-START, 'size')
        blocks = plan(fd,version)
        print('Validated six regions and backup',flush=True)
        signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGINT,signal.SIGHUP,signal.SIGTERM})
        replace(fd,blocks)
        print('All six regions read back OK',flush=True)
    finally:
        os.close(fd)


if __name__=='__main__':
    os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
    if sys.argv[1:2] == ['--from-stage20']:
        from_stage20()
        del sys.argv[1]
    elif sys.argv[1:2] == ['--from-stage21']:
        from_stage21()
        del sys.argv[1]
    require(len(sys.argv)==2,'mode')
    mode = sys.argv[1]
    if mode in ('backup','verify'):
        backup_or_verify(int(mode=='verify'))
    elif mode in ('install','restore'):
        apply(int(mode=='install'))
    else:
        raise SystemExit('Use backup, install, verify or restore')

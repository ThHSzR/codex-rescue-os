"""Build early splash assets and a fixed-layout delta for the stage 24 USB."""
import hashlib
import io
import itertools
from pathlib import Path
import struct
import subprocess
import gi
gi.require_version('Rsvg','2.0')
from gi.repository import Rsvg
from PIL import Image

SOURCE = '4862fae15387f55358ec78cc511cb766ea00440b1cfca6a816c8524efceb2066'
FILES = {
    'boot/grub/splash.png': (2785,83329),
    'boot/grub/grub.cfg': (986955,1811),
    'isolinux/isolinux.cfg': (64686,57),
    'isolinux/menu.cfg': (64885,288),
    'isolinux/splash.png': (64886,58099),
    'md5sum.txt': (754874,78531), 'sha256sum.txt': (986902,107235)
}


def render(width):
    source=Path('docs/assets/rescue.svg').read_text()
    art=source[source.index('<defs>'):source.index('<g font-family')]
    art=art.replace('translate(216 160)','translate(400 238)').replace('M0 0H1200V360H0Z','M0 0H800V600H0Z').replace('cx="19%" cy="47%"','cx="50%" cy="40%"')
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{width*3//4}" viewBox="0 0 800 600">
    {art}
    <g text-anchor="middle" font-family="DejaVu Sans" font-weight="bold">
    <text x="400" y="461" font-size="48" fill="#fff6ea">LAZARUS <tspan fill="#ff612e">OS</tspan></text>
    <text x="400" y="505" font-size="16" letter-spacing="4" fill="#ffb46a">INICIANDO O SISTEMA</text>
    </g></svg>'''
    buf=Rsvg.Handle.new_from_data(svg.encode()).get_pixbuf()
    return Image.frombytes('RGBA',(width,width*3//4),buf.get_pixels()).convert('RGB')


def lss16(image):
    # Syslinux VGA RLE. Each scan line starts with previous colour zero.
    pal=Image.new('P',(1,1))
    pal.putpalette(bytes.fromhex('000000 180e13 381319 751621 a50d30 d52822 ff4a22 ff7028 ff9919 ffc457 fff0a9 94372a 541012 222222 aaa090 ffffff'))
    indexed=image.quantize(palette=pal,dither=Image.Dither.NONE)
    out=bytearray(struct.pack('<IHH',0x1413f33d,*image.size))
    out.extend(v>>2 for v in pal.getpalette()[:48])
    for y in range(image.height):
        row=[]
        last=0
        for color,run in itertools.groupby(indexed.crop((0,y,image.width,y+1)).getdata()):
            n=sum(1 for _ in run)
            if color!=last:
                row.append(color)
                last=color
                n-=1
            while n:
                count=min(n,271)
                row.extend([color,count] if count<16 else [color,0,count%16,count//16-1])
                n-=count
        if len(row)%2:
            row.append(0)
        out.extend(a+b*16 for a,b in zip(row[::2],row[1::2]))
    return bytes(out)


def build():
    with open('outputs/lazarus-direct.iso','rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SOURCE:
            raise ValueError('input')
        old={}
        for path,(sector,n) in FILES.items():
            f.seek(sector*2048)
            old[path]=f.read(n)
    png=io.BytesIO()
    render(800).save(png,format='PNG',optimize=True)
    cfg=old['boot/grub/grub.cfg'].rstrip()
    cfg=cfg.replace(b'# Live boot',b'background_image /boot/grub/splash.png\nclear')
    subprocess.run(['grub-script-check'],input=cfg,check=True)
    new={'boot/grub/grub.cfg': cfg+b'\n', 'boot/grub/splash.png':png.getvalue(),
         'isolinux/isolinux.cfg': b'default live-amd64\ndisplay menu.cfg\ninclude live.cfg\n',
         'isolinux/menu.cfg':b'\x0c\x18splash.png\n\x1a',
         'isolinux/splash.png':lss16(render(640))}
    for path,data in list(new.items()):
        size=len(old[path])
        if len(data)>size:
            raise ValueError((path,len(data),size))
        new[path]=data.ljust(size,b' ' if path.endswith('.cfg') else b'\0')
    for algo in ('md5','sha256'):
        key=algo+'sum.txt'
        data=old[key]
        for path in list(new)[:5]:
            def line(blob):
                return hashlib.new(algo,blob).hexdigest().encode()+b'  ./'+path.encode()
            if data.count(line(old[path]))!=1:
                raise ValueError(path)
            data=data.replace(line(old[path]),line(new[path]))
        new[key]=data
    with open('outputs/lazarus-direct.iso','rb') as src,open('outputs/early.iso','xb') as out:
        import shutil
        shutil.copyfileobj(src,out)
        for path,blob in new.items():
            out.seek(FILES[path][0]*2048)
            out.write(blob)


if __name__=='__main__':
    build()

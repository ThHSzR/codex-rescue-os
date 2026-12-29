"""Validate operator-provided boot backups. Never execute a target file."""
import re
import struct

FILES = {"fstab":"fstab", "entrada":"linux.conf", "efi":"BOOTX64.EFI",
         "bootmgr":"bootmgfw.efi", "bcd":"BCD", "initrd":"initrd.img"}


def require(ok):
    if not ok:
        raise ValueError("Backup de boot incompatível ou incompleto")


def validate(action, data):
    if action in ("fstab", "entrada"):
        require(len(data)<=262144 and b"\0" not in data)
        rows=[line.split() for line in data.decode().splitlines()
              if line.strip() and not line.lstrip().startswith("#")]
        if action=="fstab":
            require(all(4<=len(row)<=6 and all(n.isdecimal() for n in row[4:])
                        and (row[1].startswith("/") or row[2]=="swap") for row in rows))
            targets=[r[1] for r in rows if r[2]!="swap"]
            require(targets.count("/")==1 and len(set(targets))==len(targets))
            return {"montagens":len(targets)}
        require(all(len(row)>=2 for row in rows))
        for key in ("title","linux"):
            require(sum(row[0]==key for row in rows)==1)
        require(all(row[0] in {"title","version","machine-id","sort-key","linux","initrd","options"}
                    for row in rows))
        for row in rows:
            if row[0] in ("linux","initrd"):
                require(len(row)==2 and re.fullmatch(r"/[A-Za-z0-9_./+~-]+",row[1])
                        and ".." not in row[1].split("/"))
        return {"initrds":sum(r[0]=="initrd" for r in rows)}
    if action in ("efi","bootmgr"):
        require(len(data)>=64 and data[:2]==b"MZ")
        off=struct.unpack_from("<I",data,60)[0]
        require(64<=off<=len(data)-264 and data[off:off+4]==b"PE\0\0")
        machine,count=struct.unpack_from("<HH",data,off+4)
        size=struct.unpack_from("<H",data,off+20)[0]
        require(machine==0x8664 and 1<=count<=96 and size>=240 and
                struct.unpack_from("<H",data,off+24)[0]==0x20b and
                struct.unpack_from("<H",data,off+92)[0]==10)
        if action=="bootmgr":
            require("bootmgfw.efi".encode("utf-16le") in data.lower())
        start=off+24+size
        require(start+40*count<=len(data))
        for pos in range(start,start+40*count,40):
            length,offset=struct.unpack_from("<II",data,pos+16)
            require(not length or 0<offset<=len(data)-length)
        return {"secoes":count}
    if action=="bcd":
        require(len(data)>=8192 and data[:4]==b"regf" and data[4:8]==data[8:12])
        length=struct.unpack_from("<I",data,40)[0]
        require(length>=4096 and length%4096==0 and length<=len(data)-4096)
        crc=0
        for word, in struct.iter_unpack("<I",data[:508]):
            crc^=word
        require(struct.unpack_from("<I",data,508)[0]==max(1,min(crc,0xfffffffe)))
        pos=4096
        while pos<4096+length:
            require(data[pos:pos+4]==b"hbin")
            offset,size=struct.unpack_from("<II",data,pos+4)
            require(offset==pos-4096 and size>=4096 and size%4096==0)
            pos+=size
        require(pos==4096+length and b"Objects" in data and b"Elements" in data)
        return {"bytes_hive":length}
    require(action=="initrd" and data.startswith((b"070701",b"070702",b"\x1f\x8b",b"\xfd7zXZ\0",b"\x28\xb5\x2f\xfd",b"\x04\x22\x4d\x18")))
    return {"bytes_initrd":len(data)}


def external(action,path,cmd):
    if action=="fstab":
        targets=cmd("findmnt","--fstab","--tab-file",str(path),"-rn","-o","TARGET")
        require(targets.splitlines().count(b"/")==1)
    elif action in ("efi","bootmgr"):
        require(b"pei-x86-64" in cmd("objdump","-f",str(path)))
    elif action=="initrd":
        require(b"init" in cmd("lsinitramfs",str(path)).splitlines())

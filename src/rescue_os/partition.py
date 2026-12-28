"""Partition plans for workshop copies. All offsets are 512-byte sectors."""
import json
import struct
import zlib

ACTIONS={
    "novagpt":"Criar GPT com uma partição Linux em imagem vazia",
    "novambr":"Criar MBR com uma partição Linux em imagem vazia",
    "mbr":"Realinhar partição MBR e limpar a faixa anterior na cópia",
    "ampliar":"Ampliar partição na cópia sem redimensionar o sistema de arquivos",
    "recuperargpt":"Reconstruir cabeçalho e entradas GPT primárias usando o espelho íntegro",
}


def require(ok):
    if not ok:
        raise ValueError("Plano incompatível, dados ocupados ou geometria inválida")


def mirror(data):
    last=len(data)//512-1
    require(len(data)%512==0 and last>=4095 and data[510:512]==b"\x55\xaa"
            and data[450]==238 and not any(data[462:510]))
    header=bytearray(data[-512:])
    require(header[:8]==b"EFI PART" and struct.unpack_from("<II",header,8)==(65536,92))
    crc=struct.unpack_from("<I",header,16)[0]
    struct.pack_into("<I",header,16,0)
    require(zlib.crc32(header[:92])==crc)
    here,alternate,first,end=struct.unpack_from("<QQQQ",header,24)
    pos,count,width,expected=struct.unpack_from("<QIII",header,72)
    require((here,alternate,pos,count,width)==(last,1,last-32,128,128)
            and 34<=first<=end<pos)
    entries=data[pos*512:last*512]
    require(zlib.crc32(entries)==expected)
    spans=[]
    for i in range(0,len(entries),128):
        if any(entries[i:i+16]):
            lo,hi=struct.unpack_from("<QQ",entries,i+32)
            require(first<=lo<=hi<=end and all(hi<a or lo>b for a,b in spans))
            spans.append((lo,hi))
    require(spans)
    struct.pack_into("<QQ",header,24,1,last)
    struct.pack_into("<Q",header,72,2)
    struct.pack_into("<I",header,16,zlib.crc32(header[:92]))
    return bytes(header)+entries, sorted(spans)


def layout(path,cmd):
    table=json.loads(cmd("sfdisk","--json",str(path)))["partitiontable"]
    parts=table["partitions"]
    require(table["label"] in ("dos","gpt") and table["sectorsize"]==512
            and len(parts)==1 and parts[0]["node"]==str(path)+"1")
    p=parts[0]
    require(p["start"]>=1 and p["size"]>0 and p["type"].lower() not in ("5","f","85","ee"))
    return table,p


def plan(action,path,data,read,cmd):
    sectors=len(data)//512
    require(len(data)%512==0 and sectors>=8192)
    if action.startswith("nova"):
        require(not any(data))
        return {"tabela":"gpt" if action=="novagpt" else "dos","inicio":2048,
                "setores":((sectors-2048-33)//2048)*2048}
    if action=="recuperargpt":
        primary,spans=mirror(data)
        current=data[512:34*512]
        require(current!=primary)
        # Do not arbitrate between conflicting tables with valid checksums.
        if current[:8]==b"EFI PART":
            header=bytearray(current[:92])
            crc=struct.unpack_from("<I",header,16)[0]
            struct.pack_into("<I",header,16,0)
            require(zlib.crc32(header)!=crc or
                    zlib.crc32(current[512:])!=struct.unpack_from("<I",header,88)[0])
        return {"espelho":spans}
    table,p=layout(path,cmd)
    limit=table.get("lastlba",sectors-1)+1
    a,n=p["start"],p["size"]
    require(a+n<=limit<=sectors)
    if action=="mbr":
        require(table["label"]=="dos")
        start=int(read("setor.txt").decode("ascii"))
        size=n
        require(abs(a-start)>=size)
        gap=start
    else:
        require(action=="ampliar")
        start=a
        size=int(read("tamanho.txt").decode("ascii"))
        require(size>n and size%2048==0)
        gap=a+n
    require(start>=2048 and start%2048==0 and start+size<=limit)
    require(not any(data[gap*512:(start+size)*512]))
    return {"tabela":table["label"],"antes":[a,n],"depois":[start,size]}


def apply(action,path,stamp,cmd):
    data=path.read_bytes()
    if action=="recuperargpt":
        primary,spans=mirror(data)
        require(spans==stamp["espelho"])
        with path.open("r+b") as out:
            out.seek(512)
            out.write(primary)
        require(path.read_bytes()==data[:512]+primary+data[34*512:])
    elif action.startswith("nova"):
        table=stamp["tabela"]
        text=f"label: {table}\nstart=2048,size={stamp['setores']},type=L\n"
        cmd("sfdisk","--no-reread","--no-tell-kernel",str(path),stdin=text.encode())
        new,q=layout(path,cmd)
        require(new["label"]==table and q["start"]==2048 and q["size"]==stamp["setores"])
    else:
        table,p=layout(path,cmd)
        a,n=stamp["antes"]
        b,m=stamp["depois"]
        require((a,n)==(p["start"],p["size"]))
        if action=="mbr":
            with path.open("r+b") as out:
                out.seek(b*512)
                out.write(data[a*512:(a+n)*512])
                out.seek(a*512)
                out.write(bytes(n*512))
        cmd("sfdisk","--no-reread","--no-tell-kernel","--wipe","never","--wipe-partitions",
            "never","-N","1",str(path),stdin=f"start={b},size={m}\n".encode())
        new,q=layout(path,cmd)
        require(table["id"]==new["id"] and q==dict(p,start=b,size=m))
        require(path.read_bytes()[b*512:(b+n)*512]==data[a*512:(a+n)*512])
    cmd("sfdisk","--verify",str(path))
    if action=="recuperargpt" or stamp["tabela"]=="gpt":
        require(b"No problems found" in cmd("sgdisk","-v",str(path)))

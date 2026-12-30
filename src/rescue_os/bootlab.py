"""Self-test with generated files only. No arguments, devices or user targets."""
import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile


def main():
    if os.getuid()==0 or len(sys.argv)!=1:
        raise SystemExit("Execute sem argumentos como usuário comum")
    sys.path.insert(0,"/usr/lib/rescue-os")
    if __package__:
        from . import workshop
    else:
        import workshop
    os.umask(0o077)
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        workshop.ROOT=Path(tmp)
        workshop.LOG=Path(tmp)/"audit.jsonl"
        digest=workshop.sha(b"invalid")
        (Path(tmp)/"indicadores.sha256").write_text(digest+"\n")
        for key,data in [("quarentena",b"LAZARUS:QUARANTINE:"+digest.encode()+b"\n"),
                         ("fstab",b"UUID=sample / ext4 defaults 0 1\n"),
                         ("entrada",b"title Test\nlinux /kernel\ninitrd /initrd.img\n")]:
            path=Path(tmp)/workshop.TARGET[key]
            path.write_bytes(b"invalid")
            if key!="quarentena":
                path.with_name(path.name+".good").write_bytes(data)
            stamp=workshop.inspect(key)
            def approve(prompt):
                if workshop.ROOT!=Path(tmp) or path.parent!=Path(tmp):
                    raise ValueError("Destino fora do laboratório")
                return prompt.split()[1]
            with contextlib.redirect_stdout(io.StringIO()):
                if workshop.commit(key,stamp,lambda _: "") or path.read_bytes()!=b"invalid":
                    raise ValueError("Falha na recusa")
                token=workshop.commit(key,stamp,approve)
                if not token or path.read_bytes()!=data:
                    raise ValueError("Falha na recuperação")
                workshop.commit(key,{"alvo":workshop.sha(data)},approve,token)
                if path.read_bytes()!=b"invalid":
                    raise ValueError("Falha no retorno")
            print(key,"refusal repair rollback OK")


if __name__=="__main__":
    main()

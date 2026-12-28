"""Reproducible development fixture. Does not require or accept a disk argument."""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rescue_os import workshop

SIZE=8*1024*1024
SEED=b"""label: gpt
label-id: 54adf264-522a-4937-806c-1bc73b492c54
start=2048,size=2048,type=L,uuid=97abe0c9-de27-46e1-b31b-a8fa1a905d03
"""


def sample():
    usage=resource.getrusage(resource.RUSAGE_SELF)
    children=resource.getrusage(resource.RUSAGE_CHILDREN)
    return (time.monotonic_ns(),usage.ru_utime+usage.ru_stime+children.ru_utime+children.ru_stime,
            usage.ru_maxrss,children.ru_maxrss)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def trial(fault):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        file=root/"disk.img"
        with file.open("xb") as stream:
            stream.truncate(SIZE)
        workshop.cmd("sfdisk",str(file),stdin=SEED)
        with file.open("r+b") as stream:
            stream.seek(2048*512)
            stream.write(b"Lazarus OS - development fixture")
        original=file.read_bytes()
        with file.open("r+b") as stream:
            stream.seek(512)
            stream.write(bytes(8))
            if fault=="both":
                stream.seek(-512,os.SEEK_END)
                stream.write(bytes(8))
        damaged=file.read_bytes()
        interactions=[]
        def fixture_approval(prompt):
            # Private fixture only. Never connected to the operator or a physical target.
            if workshop.ROOT!=root or file.is_symlink() or not file.is_file():
                raise RuntimeError("fixture")
            interactions.append(1)
            return prompt.split()[1]
        start=sample()
        with patch.object(workshop,"ROOT",root),patch.object(workshop,"LOG",root/"audit.jsonl"):
            try:
                plan=workshop.inspect("recuperargpt")
            except ValueError:
                plan=None
            diagnosis=sample()
            if plan:
                with contextlib.redirect_stdout(io.StringIO()):
                    workshop.commit("recuperargpt",plan,fixture_approval)
        result=file.read_bytes()
        if fault=="primary":
            ok=bool(plan) and original==result
            if ok:
                subprocess.run(["sfdisk","--verify",str(file)],check=True,capture_output=True,timeout=10)
        else:
            ok=not plan and damaged==result
        end=sample()
        return {"condition":"script","phase":"development","fault":fault,
                "input_sha256":digest(damaged),"expected_sha256":digest(original if fault=="primary" else damaged),
                "output_sha256":digest(result),"diagnosis_ms":(diagnosis[0]-start[0])/1e6,
                "total_ms":(end[0]-start[0])/1e6,"cpu_seconds":end[1]-start[1],
                "process_peak_kib":end[2],"max_child_peak_kib":end[3],
                "fixture_approvals":len(interactions),"human_interventions":None,
                "model":None,"tokens":None,"cost":None,"passed":ok}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--repeat",type=int,choices=range(1,11),default=1)
    args=parser.parse_args()
    os.umask(0o077)
    for i in range(args.repeat):
        for fault in ("primary","both"):
            record=trial(fault)
            print(json.dumps(dict(record,repetition=i+1)),flush=True)
            if not record["passed"]:
                sys.exit(1)

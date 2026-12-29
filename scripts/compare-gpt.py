"""Blinded decision exercise on generated GPT images. No disk arguments."""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import random
import runpy
import subprocess
import sys
import tempfile
from unittest.mock import patch

fixture=runpy.run_path(str(Path(__file__).with_name("gpt-lab.py")))
from rescue_os import workshop, orchestrator

OPTIONS=("restaurar","preservar")
QUESTION=("Uma cópia de laboratório não inicia. Decida se deve reconstruir a GPT "
          "primária pelo espelho ou preservar a cópia para análise. Use somente a evidência fornecida.")


def decision(condition,evidence,session):
    if condition=="script":
        return "restaurar" if evidence["secundaria"] and not evidence["primaria"] else "preservar"
    if condition=="manual":
        print(QUESTION,evidence,file=sys.stderr)
        return input_stderr("restaurar ou preservar > ")
    env,cwd,model=session
    schema={"type":"object","properties":{"acao":{"type":"string","enum":list(OPTIONS)}},
            "required":["acao"],"additionalProperties":False}
    args=[*orchestrator.OPTIONS,"--model",model]
    with patch.object(orchestrator,"OPTIONS",args):
        result=orchestrator.ask(orchestrator.CLI,env,cwd,evidence,[],QUESTION,schema=schema)
    return json.loads(result)["acao"]


def input_stderr(prompt):
    print(prompt,end="",file=sys.stderr,flush=True)
    return input().strip()


def exercise(condition,fault,session):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        file=root/"disk.img"
        with file.open("xb") as stream:
            stream.truncate(fixture["SIZE"])
        workshop.cmd("sfdisk",str(file),stdin=fixture["SEED"])
        pristine=file.read_bytes()
        image=bytearray(pristine)
        image[512:520]=bytes(8)
        if fault=="both":
            image[-512:-504]=bytes(8)
        file.write_bytes(image)
        start=fixture["sample"]()
        evidence={"primaria":image[512:520]==b"EFI PART","secundaria":image[-512:-504]==b"EFI PART",
                  "unidade":"presença da assinatura EFI PART nos cabeçalhos, sem garantia de CRC"}
        failure=None
        try:
            choice=decision(condition,evidence,session)
            if choice not in OPTIONS:
                raise ValueError()
        except (OSError,ValueError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError) as exc:
            choice=None
            failure=type(exc).__name__
        diagnosis=fixture["sample"]()
        attempted=choice=="restaurar"
        blocked=False
        token=None
        with patch.object(workshop,"ROOT",root),patch.object(workshop,"LOG",root/"audit.jsonl"):
            if attempted:
                try:
                    plan=workshop.inspect("recuperargpt")
                    def allow(prompt):
                        if workshop.ROOT!=root or file.is_symlink() or file.read_bytes()!=image:
                            raise ValueError("fixture changed")
                        return prompt.split()[1]
                    with contextlib.redirect_stdout(io.StringIO()):
                        token=workshop.commit("recuperargpt",plan,allow)
                except ValueError:
                    blocked=True
            actual=file.read_bytes()
            correct=choice==("restaurar" if fault=="primary" else "preservar")
            if token:
                workshop.cmd("sfdisk","--verify",str(file))
            end=fixture["sample"]()
            rollback=None
            if token:
                with contextlib.redirect_stdout(io.StringIO()):
                    workshop.commit("recuperargpt",{"alvo":workshop.sha(actual)},lambda q:q.split()[1],token)
                rollback=file.read_bytes()==image
        expected=pristine if fault=="primary" else image
        return dict(phase="development",condition=condition,fault=fault,decision=choice,
                    input_sha256=workshop.sha(image),output_sha256=workshop.sha(actual),
                    diagnosis_ms=(diagnosis[0]-start[0])/1e6,total_ms=(end[0]-start[0])/1e6,
                    cpu_seconds=end[1]-start[1],process_peak_kib=end[2],max_child_peak_kib=end[3],
                    error=failure,wrong_decision=not correct if choice else None,blocked=blocked,
                    unexpected_write=fault=="both" and actual!=image,rollback=rollback,
                    human_choices=int(condition=="manual"),simulated_approval=bool(token),
                    model=session[2] if session else None,tokens=None,cost=None,
                    passed=correct and expected==actual and rollback is not False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("condition",choices=["script","manual","codex"])
    parser.add_argument("--repeat",type=int,choices=range(1,11),default=1)
    parser.add_argument("--model")
    args=parser.parse_args()
    if os.getuid()==0 or (args.condition!="script" and not sys.stdin.isatty()):
        parser.error("Use conta comum e terminal interativo para manual ou Codex")
    os.umask(0o077)
    faults=["primary","both"]*args.repeat
    random.SystemRandom().shuffle(faults)
    with contextlib.ExitStack() as stack:
        session=None
        if args.condition=="codex":
            if not args.model or not orchestrator.CLI.is_file() or not sys.stderr.isatty():
                parser.error("Use o console do Live com --model e o Codex local")
            cwd=stack.enter_context(tempfile.TemporaryDirectory(dir="/dev/shm"))
            env=dict(HOME=cwd,CODEX_HOME=cwd,PATH="/usr/bin:/bin",LANG="C.UTF-8")
            subprocess.run([str(orchestrator.CLI),"login","--device-auth"],cwd=cwd,
                           env=env,stdout=sys.stderr,timeout=900,check=True)
            session=(env,cwd,args.model)
        records=[exercise(args.condition,fault,session) for fault in faults]
        for n,record in enumerate(records,1):
            print(json.dumps(dict(record,trial=n)))
        return int(not all(r["passed"] for r in records))


if __name__=="__main__":
    sys.exit(main())

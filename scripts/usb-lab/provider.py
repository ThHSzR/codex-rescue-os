import sys
import hashlib
from pathlib import Path
import socket,time,json,os,tempfile,shutil
from rescue_os import planner
from rescue_os.orchestrator import ask
s=socket.socket(socket.AF_UNIX)
s.connect(sys.argv[1])
s.settimeout(210)
s.sendall(b'lab\n')
stream=s.makefile('rb')
cache={}
overlay_checks = 0
manual = modules = False
expected = [hashlib.sha256(Path('src/rescue_os', name+'.py').read_bytes()).hexdigest()
            for name in ('orchestrator','planner','repair')]
while line:=stream.readline(8192):
    if b'ASK ' in line:
        obs=json.loads(line.split(b'ASK ')[-1])
        if obs != {}:
            if (not isinstance(obs,dict) or list(obs)!=['resolver']
                    or not isinstance(obs['resolver'],dict)
                    or set(obs['resolver'])!={'localhost','nameserver'}
                    or obs['resolver']['localhost'] is not False
                    or type(obs['resolver']['nameserver']) is not bool):
                raise ValueError('Sonda fora do contrato do laboratório')
        key=json.dumps(obs)
        if key not in cache:
            print('Codex autenticado no host, nova consulta')
            choices=list(planner.END) if obs else ['resolver',*planner.END]
            repairs=planner.candidates(obs)
            info=dict(resultados=obs,disponiveis={} if obs else {'resolver':planner.CATALOG['resolver']},reparos_disponiveis=list(repairs))
            reply=ask(shutil.which('codex'),os.environ,tempfile.gettempdir(),info,[], 'Um aplicativo exige entrada explícita de localhost em /etc/hosts do Live. Investigue via resolver e proponha correção se aplicável.', schema=planner.schema(choices,repairs),timeout=90)
            cache[key]=json.dumps(json.loads(reply)).encode()
        print('OBS',obs,'DECISION',json.loads(cache[key])['acao'],json.loads(cache[key])['reparo'])
        s.sendall(cache[key]+b'\n')
    else:
        if line.startswith((b'Traceback', b'  File ', b'AssertionError', b'TimeoutError', b'OSError', b'PermissionError', b'ModuleNotFoundError')):
            print('Falha no convidado', line.decode(errors='replace').strip()[:140])
        if b'PASS ' in line or b'MODULES ' in line or b'UEFI Live' in line:
            print(line.decode(errors='replace').strip())
        if line.startswith(b'MODULES '):
            modules = line.decode().split()[1:] == expected
            if not modules:
                raise RuntimeError('Versões divergentes no convidado')
        if line.strip() == b'PASS original overlay /etc/hosts overlay same mount as /':
            overlay_checks += 1
        if line.strip() == b'PASS manual undo':
            manual = True
        if line.startswith(b'PASS automatic rollback and audit '):
            original = hashlib.sha256(b'# disposable lab\n').hexdigest()
            if not (manual and modules and overlay_checks == 2 and line.decode().split()[-1] == original):
                raise RuntimeError('Evidências incompletas ou hash divergente')
            print('PASS host verified modules, original overlay and restored SHA-256')
            break
else:
    raise RuntimeError('Sessão encerrada sem confirmação do rollback')

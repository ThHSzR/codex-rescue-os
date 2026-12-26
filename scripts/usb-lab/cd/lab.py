import sys, os, subprocess as sp, json, tty, pty, re, select, hashlib
from pathlib import Path
if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):
    raise RuntimeError('Verificações obrigatórias')
sys.path.insert(0, "/usr/lib/rescue-os")
sys.path.insert(0,str(Path.home()/".rescue"))
import orchestrator as chat, planner, repair
assert Path('/sys/class/dmi/id/product_name').read_text().strip()=='RESCUE-LAB-OVERLAY'
assert os.getuid()!=0 and Path('/run/live/medium').is_mount()
path=Path('/etc/hosts')
assert not repair.file_mount(path) and not path.is_symlink()
before=b'# disposable lab\n'
def write(dest,data):
    sp.run(['sudo','tee',dest],input=data,stdout=sp.DEVNULL,check=True)
write(path,before)
print('UEFI Live',planner.collect('boot'),planner.collect('resolver'))
print('MODULES',*[hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest() for m in (chat,planner)])
def relay(binary,env,tmp,state,*args,**kwargs):
    os.write(3,b'ASK '+json.dumps(state['resultados']).encode()+b'\n')
    return os.fdopen(os.dup(3),'rb',buffering=0).readline().decode()
chat.ask=relay
chat.CLI=Path('/bin/true')  # Login stub, provider on host
chat.LOG=Path('/tmp/overlay-lab.jsonl')
chat.LOG.unlink(missing_ok=True)
pid,fd=pty.fork()
if not pid:
    chat.chat()
    os._exit(0)
def wait(pattern):
    buf=b''
    while not (match:=re.search(pattern,buf)):
        if not select.select([fd],[],[],150)[0]: raise TimeoutError(pattern)
        data=os.read(fd,1)
        if not data: raise EOFError
        buf+=data

    return match
def send(cmd):
    os.write(fd,cmd+b'\n')
def approve():
    code=wait(rb'digite ([a-f0-9]{8}) > ').group(1)
    send(code)
wait(b'Voc.* > ')
send(b'/login')
wait(b'Conectado')
send(b'localhost ausente no Live')
wait(b'Validade de 5 minutos')
send(b'/aplicar')
approve()
key=wait(rb'Checkpoint ([a-f0-9]{16})').group(1)
wait(b'IPv4 verificados')
assert path.read_bytes()==before+b'127.0.0.1 localhost\n'
sp.run(['getent','ahostsv4','localhost'],check=True)
wait(b'Voc.* > ')
send(b'/desfazer live localhost '+key)
approve()
wait(b'Teste o servi')
assert path.read_bytes()==before
print('\nPASS manual undo')
nss=Path('/etc/nsswitch.conf')
old=nss.read_bytes()
try:
    write(nss,re.sub(rb'(?m)^hosts:.*$',b'hosts: dns',old))
    wait(b'Voc.* > ')
    send(b'localhost ausente no Live')
    wait(b'Validade de 5 minutos')
    send(b'/aplicar')
    approve()
    wait(b'restaurado e conferido')
    assert path.read_bytes()==before
    wait(b'Voc.* > ')
    send(b'/sair')
    os.waitpid(pid,0)
    log=chat.LOG.read_text()
    assert 'rolled_back' in log and log.count('verified')==2
    print('\nPASS automatic rollback and audit',hashlib.sha256(path.read_bytes()).hexdigest())
finally:
    write(nss,old)

import socket, subprocess, tempfile, json
with tempfile.TemporaryDirectory(dir='work') as d, socket.socket(socket.AF_UNIX) as sock:
    sock.bind(d+'/serial')
    sock.listen()
    p=subprocess.Popen(['python3','-u','scripts/usb-lab/provider.py',d+'/serial'])
    conn,_=sock.accept()
    conn.settimeout(100)
    f=conn.makefile('rb')
    assert f.readline()==b'lab\n'
    for i in range(2):
        for obj,action,repair in [({},'resolver','nenhum'),({'resolver':{'localhost':False,'nameserver':False}},'hipotese','live_localhost')]:
            conn.sendall(b'ASK '+json.dumps(obj).encode()+b'\n')
            reply=json.loads(f.readline())
            assert (reply['acao'],reply['reparo'])==(action,repair)
    print('Protocolo sintético aprovado, sem execução do auxiliar')
    p.terminate()
    p.wait()

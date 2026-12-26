# 13 — Atualização da persistência e ensaio no OverlayFS original

26/12/2026. Hipótese — identificar montagens pelo mnt_id do kernel permite executar o ciclo de localhost no Live original, mantendo a recusa de bind mounts de arquivo. A revisão instalada corresponde ao código de d08f162.

## Instalação e integridade

- Confirmados via by-id, udevadm e lsblk o modelo DataTraveler 2.0, transporte USB, removibilidade, capacidade de 15.483.273.216 bytes e terceira partição RESCUE-PERSIST. A série não é publicada.
- Cópia local anterior de planner.py, repair.py e orchestrator.py em work/before-mntid. Para reverter, confira o by-id novamente, monte a persistência e recoloque os três módulos juntos em rw/home/user/.rescue com modo 0600. Sincronize e confira a releitura antes do boot.
- Executados `bash scripts/install-menu.sh`, sincronização, desmontagem e remontagem somente leitura. cmp dos quatro módulos passou. Conferência independente na raiz do repositório com `(cd src/rescue_os && sha256sum -c ../../audit/v1/evidence/kingston-mntid.sha256)`. A imagem base, a tabela de partições e o boot do Note ficaram intactos.
- PASSOU — `bash scripts/test-overlay.sh` confirmou copy-up, restauração e bloqueio de bind. `PYTHONPATH=src python3 -m unittest discover -s tests -v` passou em 43 testes (evidence/kingston-mntid-tests.txt).

## Protocolo de boot

Com o Kingston desmontado, configure o by-id local no script sanitizado e execute na raiz do projeto. A mídia auxiliar contém apenas o controlador de teste.

```sh
mkdir -p work
xorriso -as mkisofs -quiet -R -V RESCUELAB -o work/lab.iso scripts/usb-lab/cd
PYTHONPATH=src RESCUE_UEFI_ONLY=1 RESCUE_REPAIR_LAB=1 systemd-run --user --scope -p CPUQuota=45% nice -n 15 /usr/bin/python3 -u scripts/kingston-vm.py
```

A base do QEMU é o descritor de leitura do dispositivo físico aberto pelo UDisks. O overlay qcow2 temporário recebe as escritas da VM. A VM usa 1 vCPU, 2 GiB e nenhuma placa de rede. O endereço de documentação 192.0.2.1/32 na interface lo do convidado permite o ensaio IPv4 isolado. Não há cópia nem remontagem de /etc. O controlador exige que o tipo seja overlay e os IDs de montagem de /, /etc e /etc/hosts coincidam no início e no fim.

O chat instalado é exercitado em pseudoterminal após o boot. O login é simulado e o provedor autenticado roda no Note. O contexto enviado é dirigido à sonda resolver. Decisões idênticas são reutilizadas no segundo cenário. O operador de laboratório fornece os códigos no convidado. O teste não mede acurácia da IA, login no Live ou reparo em um sistema instalado.

## Resultado do boot após a instalação

FALHOU a abertura de leitura. Em duas tentativas, o agente Polkit esteve ativo e UDisks OpenForBackup retornou `g-io-error-quark: Timeout was reached (24)` após 300 segundos em cada uma. O processo não recebeu o descritor do Kingston. A conta do executor não possui acesso de leitura direta ao dispositivo de bloco.

NÃO EXECUTADO — boot do Kingston atualizado, diagnóstico, aplicação, desfazer e reversão automática no /etc original da VM. Os resultados anteriores da etapa 12 não valem para esta revisão. O próximo ensaio começa na autorização local de leitura com o comando acima, sem nova instalação.

O reteste foi concluído no boot da [etapa 14](14-teclado.md), incluindo a verificação da montagem original.

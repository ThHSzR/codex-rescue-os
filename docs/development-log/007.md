# 12 — Diagnóstico e reversão no Live do Kingston

26/12/2026. Hipótese de trabalho — a partir do boot UEFI do USB físico, o chat instalado consegue propor, aplicar, validar e desfazer uma correção de localhost e restaurar o original quando a resolução falha.

## Reprodução

No Note, confirme modelo, série e capacidade com lsblk e o by-id em scripts/kingston-vm.py. A cópia publicada substitui a série por SERIAL_LOCAL. Use apenas o Kingston do laboratório, com partições desmontadas. Requer QEMU/KVM, OVMF, UDisks, Python com Gio, ImageMagick, xorriso e Codex autenticado no host. Execute sem sudo na raiz do projeto.

```sh
mkdir -p work
xorriso -as mkisofs -quiet -R -V RESCUELAB -o work/lab.iso scripts/usb-lab/cd
PYTHONPATH=src RESCUE_UEFI_ONLY=1 RESCUE_REPAIR_LAB=1 nice -n 15 /usr/bin/python3 -u scripts/kingston-vm.py
```

Autorize OpenForBackup na área de trabalho. O descritor do USB deve ser somente leitura. O QEMU usa uma CPU, 2 GiB, nenhuma placa de rede e overlay qcow2 temporário. A imagem ISO auxiliar, conectada como segundo USB virtual somente leitura, contém apenas o ensaio, sem bootloader ou SO. Não rode o conteúdo da imagem auxiliar no host. O script espera a tela inicial, entra no terminal e monta a imagem por rótulo no convidado. A identificação SMBIOS do laboratório é uma guarda adicional.

O ensaio abre outra instância do chat instalado em pseudoterminal. Substitui login e transporte do provedor para não levar credenciais ao convidado. O Codex no host recebe um cenário dirigido e os campos booleanos da sonda resolver. As decisões ficam em cache por observação para repetir o cenário. O operador de teste digita programaticamente os códigos de autorização apenas nesse Live descartável. Não testa login real dentro do Live nem consentimento humano.

Critérios de aceite no convidado

1. Remover o mapeamento apenas no Live descartável. Observar resolver e obter live_localhost. Aplicar pelo chat e verificar os bytes e getent. Usar /desfazer e comparar o original.
2. Configurar NSS temporariamente para ignorar hosts sem rede. Repetir a aplicação e exigir restauração automática, igualdade do arquivo, dois eventos verified e um rolled_back. Restaurar nsswitch.conf e descartar a VM.

## Evidências

- PASSOU — `PYTHONPATH=src python3 scripts/usb-lab/test-provider.py` com socket Unix sintético, Codex real e duas decisões repetidas em cache. O modelo solicitou resolver e propôs live_localhost. Veja evidence/usb-relay-synthetic.txt. Esse teste isolado não executa reparos e não demonstra boot.
- FALHOU — primeira chamada OpenForBackup expirou em 120 s antes do boot. Nova chamada iniciada com prazo de 300 s.
- PASSOU — segunda chamada autorizada. Assinatura 55aa e capacidade de 15.483.273.216 bytes. O QEMU abriu a base pelo descritor validado e o chat apareceu automaticamente em UEFI. Evidência em evidence/usb-repair-console.png. Houve aviso sobre a extensão SVM indisponível para o convidado. O processo terminou com código 143 antes do reparo, causa não confirmada. A leitura térmica pontual do Note chegou a 94 °C durante o boot e caiu a 59 °C na amostra seguinte.
- FALHOU — na terceira chamada o Live iniciou e detectou persistência, mas /dev/sr0 não estava disponível. A montagem falhou antes da injeção de falha, conforme evidence/usb-lab-sr0.png. A reprodução acima já incorpora a troca por USB virtual com rótulo RESCUELAB.

## Resultado da quarta chamada

O Kingston físico iniciou em UEFI. A imagem auxiliar montou por rótulo. Os hashes dos módulos do convidado em evidence/usb-live-decisions.txt correspondem a orchestrator e planner da revisão 36acd0f. O registro é um extrato das decisões, incluindo repetições durante a depuração. A conexão serial usou o Codex autenticado no Note, com uma consulta inicial e outra após observar a sonda. As repetições reutilizaram essas respostas.

O ensaio precisou de intervenções. Foi necessário incluir /usr/lib/rescue-os no caminho do Python, como no menu. No Live, stat indicou dispositivos 28 e 29 para /etc e /etc/hosts, sem montagem individual listada por findmnt. A versão instalada tratou o arquivo como montagem e recusou a operação. Para avaliar o restante do fluxo sem suspender a guarda, usamos no convidado `sudo cp -a /etc /run/testetc` seguido de `sudo mount --bind /run/testetc /etc`. Ambos passaram a indicar dispositivo 24. Isso não valida o caminho original do OverlayFS.

Houve uma reversão antes do cenário positivo. Durante a investigação adicionamos o endereço de documentação 192.0.2.1/32 a lo somente no convidado, sem placa de rede, e verificamos getent com um mapeamento de controle. Não isolamos a causa dessa primeira reversão. O ensaio reinicializou hosts com a falha antes de repetir. O leitor do pseudoterminal passou a consumir um byte por vez e foi necessário aguardar antes de /desfazer. A versão publicada aguarda o próximo prompt em vez de um atraso fixo.

- PASSOU com intervenção no laboratório — resolver observou ausência de localhost, o Codex propôs live_localhost, o chat recebeu /aplicar e o auxiliar confirmou o código fornecido pelo ensaio. O arquivo e getent passaram. O comando /desfazer restaurou os bytes do checkpoint. A saída serial registrou PASS manual undo.
- PASSOU com conferência independente — com hosts configurado para consultar apenas DNS no NSS, o executor registrou rolled_back. O console mostrou os dois eventos verified, o evento rolled_back e o SHA-256 de /etc/hosts igual ao de `printf '# disposable lab\n' | sha256sum`, 3fb899038d4647060205aaeb1127757428c9efe7af8c97a967965a2b0881560b. Ver evidence/usb-repair-results.png.
- FALHOU a finalização automática — o controlador não recebeu o marcador serial final. A conferência acima foi feita pelo console no convidado. O processo de transporte excedeu 360 s e a VM foi encerrada. Não se confirmou o desligamento limpo. O overlay dessa execução foi descartado. Foram observados picos de até 96 °C no Note durante o boot, depois 55 °C. Não repetimos o boot após a correção. O dispositivo físico permaneceu somente leitura durante o ensaio.

## Correção posterior no repositório

O planejador e o auxiliar comparam mnt_id do arquivo e do pai em /proc/self/fdinfo no Linux. O checkpoint usa o dispositivo do diretório para não perder a identidade após copy-up. O arquivo original continua vinculado à proposta por dispositivo, inode e hash. A ausência de metadados bloqueia a operação.

PASSOU — `bash scripts/test-overlay.sh` reproduziu o falso positivo em OverlayFS real com xino=off, verificou aplicação, copy-up e restauração e bloqueou uma montagem bind de arquivo. O primeiro teste gerou um arquivo gravável pelo grupo e foi recusado. Corrigimos a umask da fixture. Ver evidence/overlay-mounts.txt. PASSOU — 43 testes em evidence/usb-regression.txt. A correção e as mudanças do controlador estão no Git. Não foram instaladas no Kingston, nem validadas em novo boot. A reprodução automatizada acima pressupõe que a mídia já tenha recebido a revisão corrigida.

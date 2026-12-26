# 12 — Diagnóstico e reversão no Live do Kingston

26/12/2026. Hipótese de trabalho — a partir do boot UEFI do USB físico, o chat instalado consegue propor, aplicar, validar e desfazer uma correção de localhost e restaurar o original quando a resolução falha.

## Reprodução

No Note, confirme modelo, série e capacidade com lsblk e o by-id em scripts/kingston-vm.py. A cópia publicada substitui a série por SERIAL_LOCAL. Use apenas o Kingston do laboratório, com partições desmontadas. Requer QEMU/KVM, OVMF, UDisks, Python com Gio, ImageMagick, xorriso e Codex autenticado no host. Execute sem sudo na raiz do projeto.

```sh
mkdir -p work
xorriso -as mkisofs -quiet -R -o work/lab.iso scripts/usb-lab/cd
PYTHONPATH=src RESCUE_UEFI_ONLY=1 RESCUE_REPAIR_LAB=1 nice -n 15 /usr/bin/python3 -u scripts/kingston-vm.py
```

Autorize OpenForBackup na área de trabalho. O descritor do USB deve ser somente leitura. O QEMU usa uma CPU, 2 GiB, nenhuma placa de rede e overlay qcow2 temporário. O CD auxiliar contém apenas o ensaio, sem bootloader ou SO. Não rode o conteúdo do CD no host. O script espera a tela inicial, entra no terminal e monta o CD no convidado. A identificação SMBIOS do laboratório é uma guarda adicional.

O ensaio abre outra instância do chat instalado em pseudoterminal. Substitui login e transporte do provedor para não levar credenciais ao convidado. O Codex no host recebe um cenário dirigido e os campos booleanos da sonda resolver. As decisões ficam em cache por observação para repetir o cenário. O operador de teste digita programaticamente os códigos de autorização apenas nesse Live descartável. Não testa login real dentro do Live nem consentimento humano.

Critérios de aceite no convidado

1. Remover o mapeamento apenas no Live descartável. Observar resolver e obter live_localhost. Aplicar pelo chat e verificar os bytes e getent. Usar /desfazer e comparar o original.
2. Configurar NSS temporariamente para ignorar hosts sem rede. Repetir a aplicação e exigir restauração automática, igualdade do arquivo, dois eventos verified e um rolled_back. Restaurar nsswitch.conf e descartar a VM.

## Evidências

- PASSOU — `PYTHONPATH=src python3 scripts/usb-lab/test-provider.py` com socket Unix sintético, Codex real e duas decisões repetidas em cache. O modelo solicitou resolver e propôs live_localhost. Veja evidence/usb-relay-synthetic.txt. Esse teste isolado não executa reparos e não demonstra boot.
- FALHOU — primeira chamada OpenForBackup expirou em 120 s antes do boot. Nova chamada iniciada com prazo de 300 s.
- PASSOU — segunda chamada autorizada. Assinatura 55aa e capacidade de 15.483.273.216 bytes. O QEMU abriu a base pelo descritor validado e o chat apareceu automaticamente em UEFI. Evidência em evidence/usb-repair-console.png. Houve aviso sobre a extensão SVM indisponível para o convidado. O processo terminou com código 143 antes do reparo, causa não confirmada. A leitura térmica pontual do Note chegou a 94 °C durante o boot e caiu a 59 °C na amostra seguinte.

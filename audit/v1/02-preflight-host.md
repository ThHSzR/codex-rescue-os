# Preflight do host e da mídia

Data das observações: 24/12/2026 (America/Sao_Paulo).

## Host e ferramentas

- O host reportado no inventário desta tarefa é `host-local`, x86_64; o projeto não depende de alterar o sistema host para construir a ISO personalizada.
- Ferramentas de customização e teste observadas disponíveis: Python 3, `xorriso`, `mksquashfs`, `sha512sum`, `qemu-system-x86_64`, `parted`, `mkfs.ext4`, `debugfs`, `e2fsck`, `dd` e OVMF em `/usr/share/OVMF`.
- `live-build`/`debootstrap` não estavam instalados. Não foi necessário instalar esses pacotes: foi usado o construtor local sobre a ISO oficial validada.
- Uma tentativa autorizada de provisionar pacotes do host parou quando o script de pós-remoção do kernel tentou regenerar `/boot/grub/grub.cfg` e recebeu `Operation not permitted`. O usuário confirmou que o GRUB é customizado/protegido. A tentativa não foi repetida; não se deve alterar GRUB, EFI ou partições do host.
- O estado `rH` do pacote `linux-image-7.0.0-34-generic` foi observado na consulta dpkg após a tentativa. Os logs indicam ocorrências anteriores do mesmo erro. A recuperação desse estado não faz parte da V1 e não foi tentada.

## Dispositivos

Identidade observada do pendrive autorizado:

- by-id: `/dev/disk/by-id/usb-Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0`
- modelo: `DataTraveler 2.0`
- serial: `SERIAL_LOCAL`
- capacidade observada: 14.4G
- transporte removível: USB, `RM=1`
- partição observada na última inspeção: `/dev/sdb1`, FAT `ESD-USB`, montada em `/media/usuario/ESD-USB`.

O nome `/dev/sdb` pode mudar e não é critério suficiente para selecionar o alvo. SATA Toshiba de 931.5 GiB e NVMe Kingston de 465.8 GiB foram identificados como discos internos no preflight da tarefa; não foram alvos de escrita. A instalação USB compara também caminho by-id, modelo e serial.

## Limite de intervenção

O executor Codex não tem elevação: `sudo -n` falha com `no new privileges`, e `pkexec` falha porque não está setuid root. Portanto, apesar da autorização explícita para substituir o conteúdo do Kingston, a etapa física não foi realizada. A mídia permaneceu montada e sem escrita/desmontagem por este trabalho. Nenhuma configuração de GitHub foi usada; o repositório é local.

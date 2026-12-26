# Boot virtual do layout instalado

Data: 24/12/2026, America/Sao_Paulo.

## Escopo da evidência

O executor não possui leitura bruta de `/dev/sdb` (`root:disk`, `NoNewPrivs=1`). Portanto, a VM **não iniciou o dispositivo físico diretamente**. Ela iniciou uma imagem equivalente criada com a ISO final já comparada integralmente no Kingston pelo instalador, MBR com as mesmas entradas e início da terceira partição (`3983360` setores), ext4 `RESCUE-PERSIST` e o conteúdo de `persistence.conf` lido da mídia. O QEMU recebeu somente um overlay QCOW2 descartável sobre essa imagem. A mídia física não foi escrita por este teste.

A leitura dos arquivos montados confirmou `live/filesystem.module` com os módulos Debian e rescue-os, e SHA-256 idêntico do `rescue-os.squashfs` físico e do overlay usado no build (`d5f8d57b6e1edd5f761602d99f3afd088a4227c2ec74e07f2b281036ae63cd59`). `persistence.conf` físico contém `/ union`.

## Método

1. Copiar a ISO final para arquivo raw descartável, estender a 3 GiB e acrescentar partição MBR tipo 83 com `sfdisk`, preservando as duas entradas de boot.
2. Criar ext4 com label `RESCUE-PERSIST`, inserir `/ union` e escrever esse filesystem no offset da partição 3.
3. Criar overlay QCOW2 com `qemu-img create -f qcow2 -F raw -b ...`.
4. Inicializar QEMU/KVM, 1 vCPU e 2 GiB, pelo disco virtual em BIOS. Executar `rescue-os diagnose` e `touch x`.
5. Reinicializar em UEFI/OVMF, apresentando o mesmo overlay como USB, e executar `ls x`.
6. Converter o overlay de volta a raw, extrair a partição 3, verificar `/rw/home/user/x` com `debugfs` e executar `e2fsck -f -n`.

## Resultados observados

- **PASSOU — BIOS pelo disco:** console Debian Live e saída JSON do `rescue-os diagnose`; `vda3` ext4 em `/run/live/persistence/vda3`. Captura: `evidence/boot-disco-bios.png`.
- **PASSOU — UEFI/OVMF pelo USB virtual:** console Debian Live, `ls x` retornou `x`. Captura: `evidence/boot-usb-uefi-persistencia.png`.
- **PASSOU — verificação independente do overlay:** `debugfs` encontrou inode regular em `/rw/home/user/x`; `e2fsck -f -n` mostrou “Fix? no”. Resultado inconclusivo, ver errata em 06-kingston-real.md.
- **NÃO EXECUTADO — boot direto da mídia física em VM:** dispositivo de bloco inacessível ao executor. O boot físico do Note também não foi executado nesta tarefa.

## Correção da evidência anterior

A captura UEFI antiga em `evidence/uefi-smoke.png` mostra o editor GRUB, não o guest. O smoke test antigo aceitava qualquer screenshot, então sua indicação de PASS era falso positivo. O teste foi ajustado para esperar o menu UEFI e rejeitar capturas sem console; a evidência válida é a nova captura `boot-usb-uefi-persistencia.png`.

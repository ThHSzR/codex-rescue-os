# Boot direto do Kingston em QEMU/KVM — 25/12/2026

O teste anterior usou uma reconstrução. Nesta rodada, o UDisks2 autorizou OpenForBackup no dispositivo inteiro identificado pelo by-id registrado no preflight. As partições 1 e 3 foram desmontadas antes da abertura. Assinatura 55aa e tamanho de 15.483.273.216 bytes. O QEMU abriu o Kingston como host_device somente leitura, apresentado via usb-storage em xHCI. Nenhum CD ou ISO local foi anexado. O QCOW2 temporário recebeu as escritas e foi descartado após a segunda sessão.

Durante UEFI (PID 2589972) e BIOS (2590106), os descritores 5 e 9 apontavam para /dev/sdb com flags octais 02100000 (acesso O_RDONLY). O nome sda nas capturas pertence à VM isolada. A VM usou 1 vCPU, 2 GiB e nenhuma placa de rede. Houve um pico observado de 96 °C no host e a prioridade da segunda VM foi reduzida. A primeira tentativa usou o driver file e falhou antes do boot. O driver host_device resolveu a abertura.

- PASSOU em UEFI/OVMF. O GRUB apresentou Codex Rescue OS, o Debian 13 iniciou e rescue-os diagnose mostrou os dois módulos SquashFS, o meio live e sda3 ext4 de 12,5 GiB montada. Ver evidence/real-uefi-diagnose.png e real-uefi-marker.png.
- PASSOU em BIOS. O Debian iniciou e executou o diagnóstico. ls kingstonvone retornou o marcador criado com touch na VM UEFI. Ver evidence/real-bios-marker.png.
- A persistência foi exercitada no overlay compartilhado. Não houve teste de escrita física. Thiago relatou falha ao iniciar diretamente no Note. Causa e etapa ainda desconhecidas. Secure Boot desativado segundo mokutil no host.

Para reproduzir, desmonte os volumes do Kingston, mantenha o dispositivo conectado e rode /usr/bin/python3 scripts/kingston-vm.py da raiz com work/ existente. Requer Python GI, UDisks2, KVM, QEMU, OVMF e ImageMagick. Autentique no diálogo local. Inspecione as capturas work/real-*.png. A saída zero do script indica apenas que a coleta terminou. O console esperado é user@debian e a CLI requer digitar rescue-os diagnose. Não há abertura automática da interface.

Errata do ensaio 05. A saída de e2fsck na cópia virtual anterior mostrou “Fix? no” e o status não foi preservado. Retira-se a afirmação de filesystem limpo nessa cópia. Isso não afeta a checagem física anterior do instalador.

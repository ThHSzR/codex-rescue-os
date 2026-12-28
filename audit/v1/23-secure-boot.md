# 23 · Secure Boot pelo Kingston físico

28/12/2026 · A etapa 22 demonstrou o modo UEFI. Esta etapa verifica também a política de inicialização observada pelo convidado. A pergunta é se o Kingston entra no Lazarus OS com as chaves do perfil OVMF da distribuição sem editar o GRUB ou inscrever chaves no computador de preparação.

## Método

- Kingston DataTraveler 2.0 de 15.483.273.216 bytes identificado por by-id, USB removível, geometria e volumes desmontados. QEMU 8.2.2 com KVM, máquina Q35, SMM habilitado e pflash protegido. Uma vCPU, cota de 35%, 2 GiB e nenhuma placa de rede.
- Perfil local /usr/share/qemu/firmware/40-edk2-x86_64-secure-enrolled.json do OVMF 2024.02-2ubuntu0.10. Código em leitura e cópia privada nova das variáveis com chaves Microsoft pré-inscritas. O firmware físico do hospedeiro não participa da decisão do convidado.
- OVMF_CODE_4M.ms.fd, SHA-256 `1286f2a3217d09b374d05951355d7a561c8bacecd74845c8a1fbb71a48c0de8d`.
- OVMF_VARS_4M.ms.fd antes da cópia, SHA-256 `a9b2b13aba3d4629593913471af7545bd8eef1d414f33cab4c86fff7d5bc09b9`.
- Descritor de leitura aberto pelo identificador estável antes de abandonar privilégios, como na etapa 22. QEMU executado sem root com NoNewPrivs. Camadas host_device e raw em leitura, escritas do convidado isoladas em QCOW2 temporário. Nenhuma ISO anexada.
- A sequência seleciona a entrada normal com Enter, espera o chat, abre teclado e prévia pública do QR, navega até o menu e executa a opção 1. Depois seleciona o mapa US somente no overlay da VM para digitar comandos de inspeção no shell, sem depender da posição da barra no ABNT2.

Para repetir pelo UDisks2 na cópia privada com o serial conferido e o USB desmontado, execute na raiz do projeto.

```bash
mkdir -p work
RESCUE_UEFI_ONLY=1 RESCUE_FIRMWARE_TEST=1 RESCUE_CONSOLE_TEST=1 RESCUE_SECURE_BOOT=1 RESCUE_BRAND_TEST=1 systemd-run --user --scope -p CPUQuota=35% nice -n 18 /usr/bin/python3 -u scripts/kingston-vm.py
```

A prova exige conferir a tela secure-state.png da pasta de ensaio. O status de saída da VM ou a indicação UEFI no menu, isoladamente, não bastam. No convidado, os quatro primeiros bytes de cada arquivo de efivarfs são atributos. O comando od pula esses bytes e lê o dado em decimal.

```sh
cd /sys/firmware/efi/efivars
od -An -tu1 -j4 SecureBoot-*
od -An -tu1 -j4 SetupMode-*
cat /sys/kernel/security/lockdown
```

O critério é SecureBoot igual a 1 e SetupMode igual a 0 no mesmo convidado que exibiu o chat. O estado de lockdown é uma observação complementar. Não houve tentativa de inicializar binário adulterado, modificar chaves ou contornar validação de assinatura. O resultado não certifica outras bases de confiança, versões de firmware ou listas de revogação. Também não atesta a integridade de todo o initramfs e da persistência.

## Resultado anterior ao boot direto

PASSOU. O Linux informou SecureBoot 1, SetupMode 0 e lockdown em integrity. O chat abriu e a VM encerrou por ACPI com código 0. O contador de setores escritos permaneceu em 449460 no dispositivo e em 446368, 4 e 3088 nas três partições. O QR continha somente a URL pública de autenticação. Nenhuma sessão de login foi iniciada.

![Estado lido dentro do Live](evidence/secure-before.png)

Para reproduzir a sequência histórica com Enter, use o controlador anterior à mudança de boot automático ou envie Enter manualmente na mídia antiga. Na revisão da etapa 24, o controlador em modo firmware aguarda o chat sem enviar teclas.

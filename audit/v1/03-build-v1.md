# Construção V1

## Método executado

A ISO Debian Live oficial 13.8.0 amd64 standard foi validada por SHA-512. `scripts/build-local-live-iso.sh` então:

1. copia o pacote Python `src/rescue_os` para um overlay temporário;
2. gera `/live/rescue-os.squashfs` com `mksquashfs` (XZ, um processador);
3. publica `/live/filesystem.module` para carregar primeiro o filesystem Debian e depois o overlay da aplicação;
4. modifica os menus GRUB e ISOLINUX para o rótulo Codex Rescue OS e argumentos `persistence persistence-label=RESCUE-PERSIST`;
5. remonta a ISO com `xorriso -boot_image any replay`, preservando os dados de boot híbrido da fonte;
6. grava o SHA-256 da imagem resultante.

Comando de reprodução: `scripts/build-local-live-iso.sh`.

## Artefatos observados

- ISO: `outputs/rescue-os-debian-13.8.0-amd64.iso` (2,022,440,960 bytes; aproximadamente 1.89 GiB).
- SHA-256: registrado em `outputs/rescue-os-debian-13.8.0-amd64.iso.sha256`.
- Relatório xorriso: imagem híbrida com El Torito, área system MBR/isohybrid, GPT e APM reportados.
- Manifesto de pacotes da base: `inputs/filesystem.packages`.
- Log de construção: `evidence/build-v1.log`.

A construção não instalou dependências no host, não alterou bootloader e não usou GitHub. `scripts/build-live.sh` e os manifestos Debian complementares permanecem como método modular alternativo para um builder Debian preparado; esse caminho não foi executado nesta sessão.

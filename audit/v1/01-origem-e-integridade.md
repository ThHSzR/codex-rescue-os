# Origem e integridade

## Base Debian

- Fonte consultada: [Debian Live — imagens oficiais](https://www.debian.org/CD/live/).
- Artefato usado: `debian-live-13.8.0-amd64-standard.iso`.
- Manifesto oficial obtido junto da imagem: [`inputs/SHA512SUMS`](inputs/SHA512SUMS).
- Verificação executada no diretório `work/`:

  ```sh
  rg 'debian-live-13\.8\.0-amd64-standard\.iso$' work/SHA512SUMS | (cd work && sha512sum -c -)
  ```

- Resultado observado: `debian-live-13.8.0-amd64-standard.iso: OK`.
- Tamanho observado: 2,024,095,744 bytes.
- Manifesto de pacotes reportado pela própria ISO: [`inputs/filesystem.packages`](inputs/filesystem.packages).

O checksum é verificado pelo construtor antes de customizar a ISO. A imagem final recebe SHA-256 próprio em `outputs/rescue-os-debian-13.8.0-amd64.iso.sha256`. O manifesto publicado cobre os arquivos da V1 e das evidências desta auditoria em `SHA256SUMS`.

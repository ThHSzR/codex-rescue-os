# 26 · Recuperação nativa e pacote de bancada no Kingston

28/12/2026 · A [issue 1](https://github.com/ThHSzR/lazarus-os/issues/1) foi reaberta. O encerramento da etapa 25 foi prematuro. O Lazarus OS substitui o ambiente de bancada anterior com ferramentas Linux. O Windows pode ser o sistema em recuperação.

## Como usar

Entre em `/bancada` ou digite `menu` e escolha 7. As sondas abaixo também estão no catálogo do planejador. O agente recebe resultados estruturados. O técnico continua responsável por identificar os discos, montar os volumes e autorizar a operação exata.

| Entrada | O que verifica | Limite |
|---|---|---|
| sistema | Volume em /mnt/rescue-target. Cabeçalhos de BCD e hives SYSTEM e SOFTWARE, executáveis EFI, presença de hiberfil.sys, fstab, GRUB e pares vmlinuz/initrd Debian | Assinaturas curtas indicam formato provável. Não validam a estrutura interna ou a inicialização. A ESP e o sistema instalado podem exigir montagens separadas |
| fabricante | Família DMI, quantidade de parâmetros expostos pelos drivers e de entradas ESRT | Sem escrita no firmware e sem atualização automática |
| imagens | Cópias volume.ext4, volume.fat, volume.exfat, volume.btrfs, volume.ntfs e volume.xfs na oficina | Usa arquivos temporários, até 256 MiB, e recusa alterações inesperadas. ntfsfix -n é limitado |
| oficina | FAT e exFAT passam a aceitar correção na cópia com validação, código e retorno | Nunca use o original. Para reverter, digite voltar fat ID ou voltar exfat ID |
| perfis | Digite copiar, escolha o número e confirme. Para conferir novamente, use verificar ID | Manual. A cópia inclui conteúdo regular, sem preservar ACL, metadados NTFS, diretórios vazios ou links. Não é imagem forense |
| resgate | Enter cria uma imagem ou o ID de 16 caracteres retoma uma cópia parcial | Manual. Exige origem identificável e mapa e imagem inalterados. Uma queda abrupta sem partial.json exige análise manual |

### Perfis e resgate

Monte o Windows ou Linux offline somente para leitura em /mnt/rescue-target. Use outro disco físico confiável em /mnt/rescue-backup, com permissões de escrita e espaço adequado. Para perfis, a aplicação rejeita o mesmo sistema de arquivos e procura Users e home. Duas partições diferentes podem pertencer ao mesmo disco. Confirme a separação física antes de autorizar. A operação não desbloqueia volumes nem força acesso a Windows hibernado.

Os arquivos ficam sob ID/dados. O manifesto JSONL contém nomes relativos, tamanhos e SHA-256. O programa relê cada destino e grava resultado.json somente ao concluir. Proteja o backup e o manifesto, que contêm informações privadas. A auditoria registra identificador e contagens. Links, pontos de montagem e arquivos especiais são ignorados e contados. Dados parciais ficam disponíveis para inspeção. Não há restauração automática sobre um perfil existente.

O resgate integral exige disco de origem desmontado, destino montado e acesso de leitura autorizado. O token da sessão é combinado com tamanho, WWN, modelo e série para verificar a origem sem publicar identificadores. Na interrupção tratada, o programa confere e guarda hashes do mapa e da imagem. A retomada recusa mudanças e recalcula o espaço restante. Um mapa completo e o hash da imagem não provam que cada setor corresponde a dados anteriores à falha.

## Pacote portátil

O arquivo scripts/console/toolkit.lock.json fixa versões, caminhos e SHA-256 de 16 pacotes Debian 13 amd64. A preparação usou o chaveiro da própria ISO Debian de referência. As assinaturas Bookworm e Trixie automáticas e a assinatura de lançamento Trixie foram aceitas por gpgv. O índice InRelease de 21/11/2026 teve SHA-256 `bfacad4ca61899ce20d4a0d439f29339f66541561b67506364efb88e27dee870`. O Packages.xz de main/binary-amd64 conferiu com `be3d7d96a040eda0505c1808cccc67f183bbc05dff0842c50f88e6c396557412`. O construtor reproduz a seleção pelos hashes fixos. Não execute scripts de instalação dos pacotes. Se o espelho remover uma versão, recupere o pacote exato de arquivo Debian verificado.

```bash
mkdir -p work
python3 scripts/console/toolkit.py work/deb26 work/toolkit26
sha256sum work/toolkit26/manifest.json
```

A saída deve ser inédita. O manifesto esperado é `97ce007cac56145dbae207dac436aa4f4f68f0f78394393b8fcfc2b4acded719`. O pacote inclui avisos de licença, sete bibliotecas e 23 programas. O Git mantém o construtor, sem binários. A bancada prioriza o sistema e usa ~/.rescue/toolkit/bin como complemento. O técnico pode executar, por exemplo, `~/.rescue/toolkit/bin/ntfsinfo --help` ou `~/.rescue/toolkit/bin/photorec` no terminal do Live. Não use sudo nesses arquivos do usuário. TestDisk, PhotoRec e editores de partição interativos não recebem comandos do agente. O uso direto no terminal fica fora da auditoria e dos checkpoints da oficina.

### Atualização incremental

Somente para a configuração da etapa 25, confirme o identificador privado em scripts/install-menu.sh, a geometria e a montagem UDisks da terceira partição. Execute como proprietário do perfil. Não rode o instalador integral.

```bash
/usr/bin/python3 -I scripts/console/pack_install.py install
/usr/bin/python3 -I scripts/console/bench_update.py --from-stage25 install
```

Desmonte e remonte em leitura. Execute os mesmos comandos com verify no lugar de install. O retorno usa bench_update.py --from-stage25 restore com work/bench26-backup íntegro, seguido de pack_install.py disable em montagem para escrita. O pacote desativado permanece em toolkit.disabled. Preserve os backups locais. A recuperação física não foi exercitada.

## Validação

- PASSOU no Kingston. Identificação estável, USB removível de 15483273216 bytes, dados gravados apenas em RESCUE-PERSIST. Releitura em montagem somente leitura confirmou cinco módulos e 70 arquivos no manifesto. Não houve escrita em MBR, EFI, carregadores ou discos internos como dispositivos.
- PASSOU no menu gravado no USB com Python do host e HOME temporário. /bancada → sistema e menu → 7 → imagens e fabricante registraram três eventos válidos. Sem alvo ou imagem, o resultado foi indisponível.
- PASSOU no pacote gravado. O carregador dinâmico e as bibliotecas extraídos do SquashFS resolveram os 23 executáveis sem dependências do host. scripts/console/test_toolkit.py recebeu o diretório do pacote e o diretório das bibliotecas extraídas. Foram executados grub-script-check, ddrescue, ddrescuelog e conferências FAT, exFAT e NTFS em arquivos temporários. Os formatadores criaram apenas arquivos de teste. O exfatprogs de laboratório foi extraído do pacote Ubuntu 1.2.2-1build1 com SHA-256 `64ef15897c8b80b92670fd14edd47733b90ea12c9fa836694158c04e6f60bc0d` conferido contra o APT.
- PASSOU na suíte. make test no clone público com ddrescue do laboratório e cota de CPU de 12% executou 91 casos, 90 aprovados e uma omissão por falta da ISO local. A execução de test_direct.py na árvore privada com a ISO aprovou os dois casos incluindo o omitido. Os sete novos testes cobrem perfis, corrupção, caminhos, troca de origem, adulteração de mapa, retomada efetiva e FAT.
- Não houve teste com dados de cliente, firmware físico, reparo de Windows instalado ou agente online. Os testes de carregamento dinâmico não equivalem a boot. Não foram medidos ganhos de MTTR ou acurácia. As capacidades não demonstradas da issue continuam abertas.
- NÃO EXECUTADO no boot da revisão 26. A autorização interativa OpenForBackup do UDisks expirou em 90 segundos antes de abrir o dispositivo. A VM não iniciou. O controlador de ensaio recebeu RESCUE_BENCH_TEST=1 para percorrer o menu 7 quando o acesso estiver disponível.

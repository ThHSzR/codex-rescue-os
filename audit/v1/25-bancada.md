# 25 · Bancada técnica e oficina de cópias

28/12/2026 · [Issue 1](https://github.com/ThHSzR/lazarus-os/issues/1) encerrada por revisão de escopo. Hipótese experimental desta entrega — operador e planejador podem compartilhar verificações e propostas limitadas, mantendo autorização humana, validação independente e rastreabilidade.

## Uso no Kingston

Entre em `/bancada` no chat ou escolha `7` no menu. Consulte os identificadores exibidos. Use `?texto` para buscar, `+nome` para marcar ou desmarcar favorito da sessão, `*` para listar favoritos, `exportar` para gerar JSON local e `0` para voltar. O relatório fica em ~/.local/state/rescue-os/relatorios com modo 0600. Revise antes de compartilhar. A persistência não é um cofre criptografado.

| Entrada | Medição ou ação | Limite |
|---|---|---|
| placa, energia | PCI, USB, CPU, GPU, drivers, baterias e zonas térmicas | O kernel pode ocultar sensores |
| uefi | SecureBoot, SetupMode, ordem e entradas ausentes | Dados da máquina em uso |
| mapa, raid, smart | Volumes, tipos, geometria básica, RAID Linux, temperatura SMART e erros de mídia | SMART depende de permissão e smartctl, até quatro discos |
| interfaces, servicos | Link, Wi-Fi, VLAN, erros, unidades e eventos críticos | Visão do Live |
| instalado | Presença de arquivos de boot Linux e Windows e configuração | Requer alvo montado pelo operador em /mnt/rescue-target. Links simbólicos ficam inconclusivos |
| ferramentas | Disponibilidade de binários em dez categorias | Não instala nem certifica os programas detectados |
| resgate | ddrescue em primeira passagem, mapa ddrescuelog, tamanho e SHA-256 da imagem | Requer disco desmontado legível e destino externo gravável em /mnt/rescue-backup. Imagem pode conter dados pessoais. Sem retomada automática |
| oficina | Operações na cópia privada do técnico | Não grava dispositivos de bloco |
| bootnext | Uma escolha de boot UEFI, sem reiniciar | Somente tty1 no Live, efivarfs, efibootmgr e permissão local. Não atualiza o firmware |

O agente recebe medições estruturadas no modo online. Ele pode propor uma ação da oficina ou solicitar seleção local de BootNext. O técnico escolhe a entrada UEFI. Nenhum caminho, comando shell, número de disco ou ID de firmware é aceito do modelo. Use `/aplicar` para revisar, `/cancelar` para descartar. A confirmação local expira em cinco minutos. O resgate é manual.

## Oficina

Prepare **cópias descartáveis** em ~/.local/state/rescue-os/oficina, diretório 0700, arquivos 0600 do usuário, sem links. Preserve o original em outra mídia. Limite de 256 MiB por arquivo, com memória e espaço suficientes para várias cópias. O checkpoint local não substitui backup externo. Não inclua imagens de clientes na publicação.

- `grub` substitui grub.cfg por grub.cfg.good após conferir os hashes e testar a sintaxe via grub-script-check. Confira pessoalmente a origem. Sintaxe válida não garante boot.
- `gpt` move a partição única número 1 em disk.img para o LBA decimal informado em setor.txt. Requer setores de 512 bytes, destino alinhado a 2048 setores, livre, zerado e sem sobreposição. Valida UUID, metadados e conteúdo com sfdisk, sgdisk e comparação direta. Limpa os setores anteriores na cópia.
- `ext` aplica e2fsck -fp em volume.ext4 e confere com e2fsck -fn e dumpe2fs. Use volume sem tabela de partições.
- Para reverter use `voltar gpt ID`, `voltar grub ID` ou `voltar ext ID` dentro da oficina. O aplicativo verifica os hashes antes de restaurar. Uma falha de validação na cópia temporária mantém o arquivo anterior. Se houver erro na releitura posterior à troca, preserve o checkpoint e investigue.
- Dentro de bootnext, use `voltar ID` antes de reiniciar. O estado atual deve corresponder exatamente ao esperado. Se o firmware consumir BootNext, a restauração será recusada. Em caso de erro após escrita, a reversão só ocorre se a alteração esperada puder ser comprovada.

## Implantação e evidência

A etapa 24 é o pré-requisito da atualização incremental. Na cópia local, confira o by-id privado em scripts/install-menu.sh. Monte somente RESCUE-PERSIST pelo UDisks como proprietário do perfil. Execute `/usr/bin/python3 -I scripts/console/bench_update.py install`. O programa salva as três versões anteriores em work/bench25-backup e instala quatro módulos novos, menu, planejador e orquestrador. Desmonte, remonte somente para leitura e repita com `verify`. Em caso de retorno, com o mesmo backup, monte em escrita e use `restore`. O processo rejeita divergências. Os pacotes de debian/config/package-lists são para builds futuros. Não houve instalação desses pacotes no Kingston.

- PASSOU no USB físico — modelo, geometria, versão anterior, instalação e releitura após remontagem, install 7 OK e verify 7 OK. Menu executado diretamente da persistência em leitura com Python do host, HOME temporário e núcleo local. As sequências /bancada → placa e menu → 7 → uefi geraram dois eventos aceitos pelo validador independente. Seleção de firmware desabilitada fora do Live. Unidade desmontada ao final.
- PASSOU no repositório público — make test com cota de CPU de 12%. Dos 84 testes, 83 passaram e o teste da ISO fixa foi omitido por ausência do artefato naquele clone. Casos novos incluem recusa, alteração concorrente, falha antes da troca, arquivos GPT e ext4 descartáveis, restauração de grub.cfg proposta por provedor simulado, variáveis EFI simuladas, exclusão de volumes montados e filtragem de seriais.
- PASSOU isoladamente — apt-get download gddrescue 1.27-1, SHA-256 e3a542a7ec4cdcff0346ff2c5239934e22b8898d9a42574f8c167293ecedd8ae conferido contra o índice APT. Extração local sem instalar no host. ddrescue -n por descritor, ddrescuelog -D e cmp em arquivo sintético. Aquisição integral de disco não ensaiada.
- Experimento visual separado — scripts/console/early.py produz outputs/early.iso a partir de lazarus-direct.iso e do SVG do banner. Requer Python do sistema com Rsvg, GI e Pillow. A captura em OVMF com perfil MS mostrou a fênix. Legacy chegou à arte textual sem demonstrar o gráfico. O experimento não foi gravado. Não usar a ISO experimental para atualizar o USB.
- NÃO EXECUTADO — novo boot físico ou virtual da bancada instalada, autenticação online, NVRAM real, restauro físico e recuperação Windows. O ensaio da ISO foi interrompido após o sensor alcançar 95 °C. Foram observados até 98 °C mesmo com a VM parada. A sessão também exige autenticação de sistema para acesso bruto ao Kingston. Nenhuma mudança no boot do host.

## Escopo em aberto

Faltam testes de bancada dedicados, suporte específico de firmware por fabricante, recuperação offline de Windows por ferramentas Linux, integração completa de ferramentas opcionais, reparo generalizado de boot e volumes, retomada de imagem, quarentena, perfis de distribuição e comparação experimental de MTTR, custo e erros. A referência ao WinPE descreve a bancada a substituir. A integração com WinPE foi descartada.

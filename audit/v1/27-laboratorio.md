# 27 · Boot do Kingston e laboratório de partições

O objetivo é verificar o sistema instalado na etapa 26 e, separadamente, testar operações adicionais da oficina em cópias pequenas. A existência de uma opção no menu não prova que seus binários funcionam no Live.

## Método

- Kingston DataTraveler 2.0 de 15.483.273.216 bytes conferido por identificador estável, modelo, transporte, geometria e ausência de montagens. A autorização OpenForBackup do UDisks fornece um descritor somente leitura. O QEMU recebe o descritor e usa uma camada QCOW2 descartável. Nenhum disco interno ou ISO é anexado.
- QEMU/KVM, uma vCPU, RAM de 2 GiB, controlador USB xHCI, sem rede e cota de CPU de 22%. O modo UEFI usa Q35, SMM e uma cópia privada de variáveis OVMF com chaves Microsoft. O modo Legacy usa SeaBIOS. Não há Enter automático durante o boot.
- Roteiro reproduzível para a cópia local com identificador conferido, a partir da raiz. Execute um modo por vez. O sistema pode pedir autenticação local para cada abertura do dispositivo.

```bash
RESCUE_UEFI_ONLY=1 RESCUE_SECURE_BOOT=1 RESCUE_FIRMWARE_TEST=1 RESCUE_CONSOLE_TEST=1 RESCUE_BRAND_TEST=1 RESCUE_BENCH_TEST=1 systemd-run --user --scope -p CPUQuota=22% nice -n 18 /usr/bin/python3 -u scripts/kingston-vm.py
RESCUE_BIOS_ONLY=1 RESCUE_FIRMWARE_TEST=1 RESCUE_CONSOLE_TEST=1 RESCUE_BENCH_TEST=1 systemd-run --user --scope -p CPUQuota=22% nice -n 18 /usr/bin/python3 -u scripts/kingston-vm.py
```

## Oficina de partições

Apenas arquivos regulares privados em ~/.local/state/rescue-os/oficina, até 256 MiB, setores de 512 bytes. Não use cópias únicas de dados do cliente. A oficina opera em arquivo temporário e exige código local. O planejador só propõe ações identificadas pelo catálogo. O operador prepara o arquivo e define os setores antes da revisão. A gravação no disco de origem não faz parte dessas ações.

| Ação | Pré-requisito | Verificação |
|---|---|---|
| novagpt, novambr | disk.img zerada com pelo menos 4 MiB | Tabela com uma partição Linux alinhada a 1 MiB, sem criar sistema de arquivos |
| mbr, gpt | Primeira e única partição. setor.txt contém o novo LBA inicial alinhado a 2048 setores | Destino livre, não sobreposto e zerado. O arquivo de trabalho tem a região anterior limpa. Validação de geometria, identidade e dados |
| ampliar | tamanho.txt contém o tamanho FINAL em setores, múltiplo de 2048 | Limite da imagem ou da GPT e conteúdo da faixa adjacente. Não encolhe e não amplia o sistema de arquivos |
| recuperargpt | MBR protetor e cópia GPT secundária com 128 entradas de 128 bytes | CRCs, LBAs, ausência de sobreposições, verificação por sfdisk e sgdisk. Recusa duas cópias inválidas ou tabelas válidas conflitantes |

Em caso de falha após a substituição do arquivo, a rotina tenta restaurar o checkpoint apenas se a versão instalada continuar reconhecível. Se outro processo tiver gravado um conteúdo diferente, preserva o arquivo e registra revisao_manual. A reversão explícita usa `voltar AÇÃO ID` na oficina. Não há garantia contra falha de energia nem recuperação de qualquer layout.

## Experimento de desenvolvimento

`python3 scripts/gpt-lab.py --repeat 3` cria seis imagens privadas de 8 MiB em diretórios temporários. O programa não recebe caminho de disco. A autorização é simulada exclusivamente nesse cenário. A primeira condição corrompe oito bytes do cabeçalho primário. A segunda corrompe as duas assinaturas. O teste compara a imagem inteira com a referência esperada e verifica a tabela restaurada. O hash de entrada se repetiu nas três réplicas de cada falha.

[Seis medições brutas](evidence/gpt27.jsonl) · 3 restaurações idênticas à referência e 3 recusas sem alteração. A cota de CPU do processo de laboratório foi 10%. Os picos RSS são máximos cumulativos do processo e dos filhos, não incremento por tentativa. A VM estava ativa durante as medições. Não usar estes tempos como MTTR de campo. Esta é a condição determinística de desenvolvimento, sem operador ou modelo real. O comparativo acadêmico permanece pendente.

## Evidências da sessão

**UEFI com Secure Boot, etapa 26.** PASSOU. O chat abriu automaticamente com ABNT2. O menu indicou UEFI, persistência detectada e Secure Boot ativo. A opção 7 abriu a bancada. A sonda placa mediu o hardware virtual. Sem imagem de trabalho ou sistema instalado montado, imagens e sistema retornaram indisponibilidade. O diagnóstico da opção 1 terminou. A leitura das variáveis EFI no shell confirmou SecureBoot 1 e SetupMode 0, com lockdown em integrity. A prévia do QR foi decodificada com zbarimg como https://auth.openai.com/codex/device, sem realizar login. Encerramento ACPI com código 0.

| Entrada | Bancada |
|---|---|
| ![Chat no Kingston](evidence/uefi27-chat.png) | ![Opção 7](evidence/uefi27-bench.png) |

[Placa virtual](evidence/uefi27-bench-placa.png) · [Sonda de sistema](evidence/uefi27-bench-sistema.png) · [Oficina vazia](evidence/uefi27-bench-imagens.png) · [Diagnóstico](evidence/uefi27-local-diagnosis.png) · [Variáveis EFI](evidence/uefi27-secure.png)

O controlador que coordenava os dois modos terminou com sinal 15 durante o primeiro boot. O convidado UEFI e seu controlador individual continuaram e concluíram a sequência. Foi necessário abrir novo descritor autorizado para o segundo ensaio. Os setores escritos no início e ao final do UEFI permaneceram em 688692 no USB, 669568 na primeira partição, 4 na segunda e 19120 na terceira.

**Implantação entre os boots.** Com a VM desligada, o USB foi conferido de novo. Somente a terceira partição foi montada para atualizar o planejador, a oficina e o módulo de partições. Execute scripts/console/bench_update.py com `--from-stage26 install` pelo proprietário do perfil na cópia com o identificador local. O instalador confere as versões e salva os arquivos anteriores em work/bench27-backup. Depois de desmontar e remontar em leitura, `--from-stage26 verify` confirmou três arquivos. O verificador pack_install.py verify confirmou 70 arquivos do manifesto. Para retornar, com o mesmo backup e a persistência em escrita, use `--from-stage26 restore`. Não foi feito retorno físico. O MBR, a partição EFI, os carregadores e o sistema instalado no computador ficaram fora da operação.

**Regressão.** make test com a ISO da etapa 24 disponível localmente, gddrescue no PATH e cota de CPU de 11% passou em 96 testes sem omissões. A primeira tentativa isolada de test_partition.py pulou quatro testes por falta de /usr/sbin no PATH. Corrigido o ambiente, os quatro passaram e a suíte incluiu um quinto caso de falha pós-gravação e alteração concorrente.

**SSH isolado.** O script scripts/ssh-lab.py executa sshd com uma conta comum, porta aleatória em 127.0.0.1, diretório privado temporário e chaves descartáveis. A primeira execução em /tmp foi recusada pelo controle de permissões do sshd. A correção usa um diretório temporário na home sem desativar o controle. Foram observadas duas conexões com chave e comando fixo uname -m, uma interrupção verificada e nova conexão. A configuração efetiva desabilitou senha, root, TTY e encaminhamento. O teste não abriu serviço na LAN, não alterou o SSH do host e não ensaiou manutenção remota no convidado. [Registro resumido](evidence/ssh27.json).

A extensão do ensaio executada com `python3 scripts/ssh-lab.py` exigiu também recusa explícita por chave pública ao desabilitar a chave no cliente. Uma terceira sessão usou um comando fixo para ler um relatório sintético. O SHA-256 recebido coincidiu com a origem. Isso mede a transferência no laboratório local. Acesso por rede ao Live ainda precisa de ensaio próprio.

## Legacy e correção do pacote

No primeiro boot Legacy, com os módulos novos, o sistema iniciou e encerrou por ACPI com código 0. O contador de setores escritos permaneceu em 689196 no dispositivo e em 669568, 4 e 19624 nas três partições. [A chamada relativa falhou](evidence/bios27-before.png). O lançador esperava um caminho contendo /bin/ e calculava incorretamente a raiz quando invocado como `./ddrescue`. A verificação anterior usava o carregador ELF explicitamente e deixava essa entrada sem cobertura.

Os 23 lançadores agora resolvem o diretório físico do próprio arquivo. O teste tests/test_toolkit.py exercita a chamada relativa, absoluta e via PATH em diretório com espaço e argumentos literais. Os 23 scripts gerados foram comparados com os arquivos da compilação instalada.

### Reprodução da atualização

Use o cache verificado da [etapa 26](26-recuperacao.md), a partir da raiz do projeto, com destino de compilação inexistente. O manifesto antigo se aplica à revisão 5ac51fb. Na nova revisão execute:

```bash
python3 scripts/console/toolkit.py work/deb26 work/toolkit27
sha256sum work/toolkit27/manifest.json
```

SHA-256 esperado para o manifesto com 70 arquivos: `0ed78cd0320bc0bfc084664af03de2b3e98a481417f4ab74c21f940d346ebeaa`. Não execute os instaladores com sudo. O identificador físico é privado e deve ser configurado e conferido localmente. Com a VM parada e a terceira partição identificada e montada pelo proprietário, use `python3 -I scripts/console/pack_install.py upgrade` para atualizar a etapa 26. O instalador confere os dois manifestos, copia para um diretório temporário e preserva o pacote anterior em toolkit.stage26. Uma interrupção entre renomeações pode exigir restaurar o nome toolkit manualmente. O comando rollback guarda a versão nova em toolkit.stage27 e reativa a antiga se os dois manifestos conferirem e o destino estiver livre. O retorno físico não foi executado.

Após desmontar e remontar somente para leitura, `pack_install.py verify` confirmou 70 arquivos e `bench_update.py --from-stage26 verify` confirmou três módulos. O primeiro teste externo do pacote não localizou mkfs.fat. Incluindo /usr/sbin no PATH, scripts/console/test_toolkit.py com o pacote lido do Kingston e bibliotecas extraídas do Live confirmou resolução dos 23 binários, sintaxe GRUB, cópia com ddrescue e testes FAT, exFAT e NTFS em arquivos descartáveis. A chamada pelo carregador no host é complementar ao teste pelo terminal da VM.

`python3 scripts/console/pack_lab.py` usa os pacotes das etapas 26 e 27 em diretório temporário. A atualização, o retorno ao manifesto anterior e a recusa de um lançador adulterado passaram. O laboratório dispensa acesso ao pendrive.

**Regressão final.** Na árvore de publicação, com a ISO local e as dependências no PATH, `make test` passou em 100 testes em 87,401 s, sem omissões. Inclui oferta de reparo por provedor simulado sem escrita na proposta, recusa de GPT com GUIDs divergentes e CRCs válidos, recusa de ampliação até os setores da GPT secundária, testes de retorno e regressão do lançador. Os seis experimentos GPT foram executados fora da VM.

## Repetição Legacy com pacote atualizado

O UDisks abriu novamente o Kingston físico. Nos dois ensaios Legacy a espera fixa do roteiro foi reduzida de 240 a 160 segundos antes da interação. O boot sem Enter chegou ao [chat ABNT2](evidence/bios27-chat.png). O menu 7 abriu a [bancada](evidence/bios27-bench.png). A opção sistema indicou [ausência de alvo montado](evidence/bios27-bench-sistema.png), placa mostrou [dados virtuais](evidence/bios27-bench-placa.png) e imagens identificou [oficina vazia](evidence/bios27-bench-imagens.png). A opção 1 produziu [diagnóstico local](evidence/bios27-local-diagnosis.png).

Após selecionar teclado US apenas no overlay e abrir o terminal, a [execução relativa](evidence/bios27-toolkit.png) identificou GNU ddrescue 1.29 e GPT fdisk 1.0.10. Em /home/user/.rescue/toolkit/bin, os comandos seguintes produziram [grub-ok e copy-ok](evidence/bios27-toolkit-test.png).

```bash
./grub-script-check /run/live/medium/boot/grub/grub.cfg && echo grub-ok
./ddrescue -q -n /etc/os-release /tmp/copy /tmp/map
./ddrescuelog -D /tmp/map && cmp /etc/os-release /tmp/copy && echo copy-ok
```

O primeiro comando verifica sintaxe. A inicialização Legacy usa ISOLINUX. A cópia foi verificada com o mapa concluído e comparação byte a byte. Saída ACPI 0. Antes e depois do boot, os contadores de setores escritos permaneceram em 703052 no dispositivo e 669568, 4 e 33480 nas partições. A troca de pacote entre ensaios alterou somente o contador da terceira partição e o agregado. Não houve repetição Secure Boot após a troca do pacote. Os comandos de alteração de partições foram avaliados em cópias no laboratório, fora do convidado.

**Roteiro do README sem ISO.** A primeira execução de make test no verificador do manual terminou com erro 1. A saída truncada não permitiu determinar a causa. Uma repetição do controlador recebeu sinal 15. O teste isolado passou em seguida e a nova execução completa dos quatro blocos Bash do laboratório passou com cota de 16%. A suíte descobriu 100 casos, executou 99 com sucesso e omitiu apenas test_release_image por ausência da ISO. O log novo conteve um evento válido e a tentativa de escrita bruta foi bloqueada. Também foram conferidos os destinos locais e âncoras do README e a leitura de dez imagens. A falha inicial não foi reproduzida.

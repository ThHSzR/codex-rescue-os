# 22 · Boot do Lazarus OS em BIOS Legacy e UEFI

28/12/2026 · Revisão instalada na etapa 21. A hipótese é que o mesmo Kingston preparado consegue iniciar pelos dois caminhos sem troca de imagem nem alteração do GRUB. O teste cobre firmware virtual em x86_64 com o dispositivo USB físico. A compatibilidade de cada placa-mãe precisa de validação própria.

## Critérios de aceitação

1. Confirmar identidade, capacidade, transporte USB, indicador removível, geometria e ausência de partições montadas.
2. Apresentar o Kingston como armazenamento USB, sem ISO ou outro disco de sistema. Abrir o descritor em leitura e conferir a assinatura 55aa.
3. Selecionar a entrada normal com Enter. Conferir o carregamento, a abertura automática do chat e a resposta a menu.
4. Conferir na opção Ferramentas o firmware reconhecido pelo Linux, a indicação de persistência e o teclado. O menu consulta a presença de /sys/firmware/efi no convidado. O indicador de persistência procura persistence.conf sob /run/live/persistence. Não mede durabilidade de novas escritas.
5. Executar a opção 1 e inspecionar o resultado da coleta local. Conferir a saída da VM após ACPI, a remoção do overlay e os contadores de escrita do dispositivo físico.

## Ambiente

| Item | Configuração |
|---|---|
| Dispositivo | Kingston DataTraveler 2.0, USB removível de 15.483.273.216 bytes |
| Hipervisor | QEMU 8.2.2 com KVM, uma vCPU, 2.048 MiB, sem rede |
| Legacy | SeaBIOS 1.16.3-2, firmware bios-256k.bin selecionado explicitamente |
| UEFI | OVMF 2024.02-2ubuntu0.10, código somente leitura e variáveis privadas da VM |
| Limite de CPU | 35% no escopo do ensaio, prioridade nice 18, uma VM por vez |
| Dados | Descritor de leitura → host_device e raw somente leitura → QCOW2 temporário → USB xHCI |

A abertura administrativa foi limitada ao descritor do dispositivo conferido por by-id. O processo de teste recebeu esse descritor no lugar da chamada OpenForBackup do roteiro publicado. O Python e o QEMU executaram como usuário comum com NoNewPrivs. Cada firmware teve processo, overlay e diretório de evidências próprios. A captura do console não usa login do provedor.

## Repetição

Na raiz do clone, configure SERIAL_LOCAL apenas na cópia privada do roteiro. Confira o destino e desmonte todas as suas partições. Com acesso a KVM, UDisks2, Python com Gio, QEMU, ImageMagick e os firmwares indicados, rode os comandos separadamente. Aguarde o encerramento da primeira VM antes de iniciar a segunda.

```bash
mkdir -p work
RESCUE_BIOS_ONLY=1 RESCUE_CONSOLE_TEST=1 RESCUE_FIRMWARE_TEST=1 systemd-run --user --scope -p CPUQuota=35% nice -n 18 /usr/bin/python3 -u scripts/kingston-vm.py
RESCUE_UEFI_ONLY=1 RESCUE_CONSOLE_TEST=1 RESCUE_FIRMWARE_TEST=1 systemd-run --user --scope -p CPUQuota=35% nice -n 18 /usr/bin/python3 -u scripts/kingston-vm.py
```

Os quadros em work/firmware-bios-* e work/firmware-uefi-* registram mudanças de tela por cerca de 115 segundos após Enter. Os nomes numéricos indicam milissegundos desde a seleção. O roteiro envia menu e depois 1. Verifique os arquivos chat.png, console-tools.png e local-diagnosis.png. Um retorno zero do processo por si só não comprova a interface. Os tempos dependem da carga, da leitura do USB e do cache do hospedeiro.

## BIOS Legacy

A entrada normal do menu Legacy ainda exibe o rótulo histórico. Enter disparou o carregamento do Lazarus OS. O console indicou BIOS, x86_64, kernel 6.12.117+deb13-amd64, PT-BR / ABNT2 e persistência detectada. O chat estava aberto no quadro de 66,182 s. A opção 1 retornou dois itens informativos e quatro consultas com estado ok. Ausência de placa de rede não impede a consulta às interfaces e rotas locais. O teste não demonstra acesso à internet.

| Seleção normal | Carregamento |
|---|---|
| ![Menu Legacy da mídia física](evidence/legacy-menu.png) | ![Montagem no caminho BIOS](evidence/legacy-loading.png) |
| ![Chat iniciado em Legacy](evidence/legacy-chat.png) | ![Ferramentas identificando BIOS](evidence/legacy-console-tools.png) |

![Diagnóstico local no boot BIOS](evidence/legacy-local-diagnosis.png)

A primeira VM retornou 0 após ACPI. O arquivo QCOW2 foi removido antes do próximo ensaio. A temperatura máxima amostrada no pacote da CPU do hospedeiro durante esta execução foi 72 °C.

## UEFI

O GRUB original foi selecionado com Enter. Após um quadro preto e uma transição de vídeo distorcida, a interface de carregamento apareceu legível aos 19,707 s. O chat estava aberto aos 66,560 s. O menu do convidado identificou UEFI, a mesma versão de kernel, PT-BR / ABNT2 e persistência detectada. A opção 1 apresentou dois itens informativos e quatro consultas com estado ok. A VM retornou 0 após ACPI e o QCOW2 foi removido. O máximo amostrado no pacote da CPU foi 85 °C.

| Seleção normal | Carregamento |
|---|---|
| ![GRUB original no caminho UEFI](evidence/ovmf-menu.png) | ![Montagem no caminho UEFI](evidence/ovmf-loading.png) |
| ![Chat iniciado em UEFI](evidence/ovmf-chat.png) | ![Ferramentas identificando UEFI](evidence/ovmf-console-tools.png) |

![Diagnóstico local no boot UEFI](evidence/ovmf-local-diagnosis.png)

## Resultado e preservação

| Verificação | BIOS Legacy | UEFI |
|---|---|---|
| Firmware identificado pelo convidado | BIOS | UEFI |
| Primeira amostra com chat | 66,182 s | 66,560 s |
| Menu, teclado indicado e diagnóstico local | Passou | Passou |
| Persistência detectada | Sim | Sim |
| Desligamento ACPI | Saída 0 | Saída 0 |

Os contadores de setores escritos do kernel no hospedeiro não variaram. A linha do dispositivo inteiro mede também as gravações anteriores ao ensaio.

| Região | Antes | Após Legacy | Após UEFI |
|---|---:|---:|---:|
| Dispositivo inteiro | 449460 | 449460 | 449460 |
| Partição 1 | 446368 | 446368 | 446368 |
| EFI | 4 | 4 | 4 |
| Persistência | 3088 | 3088 | 3088 |

Não houve intervenção no GRUB, ISOLINUX, EFI ou persistência física. A mídia permaneceu desmontada ao fim. O aviso de indisponibilidade da extensão SVM no processador virtual não interrompeu os boots. O ensaio não exige virtualização aninhada.

O diagnóstico grava um evento na sessão do convidado e essa escrita foi descartada junto com o overlay. Não foram testados Secure Boot, reinício físico do notebook, login online, sobrevivência de novos dados na mídia real ou reparos. Os tempos são amostras individuais e não fundamentam uma comparação de velocidade.

# Etapa 28 · Recuperação de arquivos de boot

## Hipótese e escopo

A mesma oficina que permite ao técnico restaurar o GRUB deve permitir ao planejador oferecer restauração de outros arquivos sem receber seus conteúdos nem ganhar um shell privilegiado. Todos os destinos desta etapa são arquivos de trabalho já existentes. A instalação de firmware, a escrita na ESP e a publicação das cópias em um sistema real ficam fora dessa operação.

## Operação no console

1. Em uma sessão local, prepare `~/.local/state/rescue-os/oficina` com modo 0700. Coloque uma cópia privada do arquivo danificado e outra versão previamente conferida da mesma instalação, com sufixo .good. Preserve os originais em mídia independente. Ambos precisam ser arquivos regulares não vazios, de até 256 MiB, sem links e sem escrita de grupo ou terceiros.
2. Abra o menu 7 e digite `oficina`. Escolha a ação da tabela. Pelo chat, peça por exemplo “examine a oficina e proponha restaurar fstab pelo backup revisado”. Revise a proposta com `/aplicar`. O modelo recebe as ações disponíveis. Confira o caminho, hashes e compatibilidade antes de digitar o código local. Enter cancela.
3. A oficina confere o plano novamente, salva o estado anterior, trabalha em arquivo temporário e confere o SHA-256 instalado. Para desfazer use `voltar fstab ID` na oficina com o identificador real do checkpoint. A restauração recusa alterações posteriores. O checkpoint neste diretório protege contra erro lógico, não contra perda da mídia.

| Ação | Cópia e backup | Critérios de aceitação |
|---|---|---|
| fstab | fstab e fstab.good | Campos, montagens únicas, uma raiz e leitura por findmnt. Não prova que o UUID existe |
| entrada | linux.conf e linux.conf.good | Subconjunto de entradas systemd-boot tipo 1 com title e linux únicos, caminhos absolutos sem travessia. Não confirma a existência do kernel |
| initrd | initrd.img e initrd.img.good | Assinatura reconhecida e init listado por lsinitramfs. Verificar versão do kernel separadamente |
| efi | BOOTX64.EFI e BOOTX64.EFI.good | PE32+ x86-64, aplicação EFI, limites das seções e objdump. Não comprova assinatura ou confiança do firmware |
| bootmgr | bootmgfw.efi e bootmgfw.efi.good | Mesmo filtro de EFI com nome interno esperado. Não usar para substituir um carregador de outro fornecedor |
| bcd | BCD e BCD.good | Cabeçalho regf, sequências, soma de controle, limites hbin e marcadores. Não valida os vínculos de dispositivo nem reconstrói objetos ausentes |

O filtro de formato não autentica o backup. Use exclusivamente backups confiáveis da instalação atendida. Um formato incompatível, utilitário ausente ou validação externa negativa interrompe a restauração. Não foi feito ensaio positivo com Windows licenciado. Os testes de BCD e bootmgr cobrem rejeições.

## Sondas compartilhadas

Em `/bancada`, use `volumes` ou `redelocal`. As mesmas chaves entram no catálogo do agente. A primeira combina tipos de assinatura reportados por lsblk com camadas md e device-mapper no sysfs. Conta dependências, estado degradado e membros marcados como defeituosos. A segunda resume rotas IPv4 da tabela principal, marcações DHCP, endereços globais, vizinhos em falha e resolvedores configurados, sem enviar pacotes de teste. Sem privilégios, assinaturas podem não estar visíveis. Nenhuma das sondas ativa volumes, descriptografa ou muda a rede.

## Reprodução e implantação

- A suíte da árvore pública rodou com a ISO de referência da etapa 24 disponível, PATH incluindo /usr/sbin, /sbin e o pacote local de ferramentas. `make test` passou em 107 casos sem omissões (66,095 s com cota de CPU de 14%). Na preparação, o teste novo criou arquivos com permissão de escrita pelo grupo e a oficina os recusou. A fixture passou a usar umask 077. O teste do agente também foi corrigido para ler os três primeiros campos da oferta.
- `PYTHONPATH=src python3 -m rescue_os.bootlab` testa recusa, substituição e reversão de dois arquivos gerados em /tmp. A autorização simulada é exclusiva desse laboratório sem parâmetros. O teste unitário adicional usou uma cópia do shim x64 presente no host e um initramfs sintético. O ensaio LVM/md usou sysfs sintético. O teste de proposta usou respostas simuladas e trocou o backup antes da confirmação para verificar o bloqueio.
- A verificação antiga comparava o Kingston com o código novo e recusou a diferença. Antes da implantação, a comparação byte a byte de bench, planner, workshop e partition com a revisão anterior passou. Com a VM desligada, após conferir modelo, by-id e geometria na cópia local, montou-se a terceira partição via UDisks. `python3 -I scripts/console/bench_update.py --from-stage27 install` instalou cinco módulos, preservando três anteriores em work/bench28-backup. A remontagem em leitura com `--from-stage27 verify` confirmou os cinco e `pack_install.py verify` confirmou 70 arquivos do pacote. O retorno usa `--from-stage27 restore` com o mesmo backup local e a revisão que instalou os módulos. Não houve rollback do Kingston.
- Para repetir o ensaio físico, use o identificador privado conferido na cópia local, nenhuma partição do Kingston montada, QEMU/KVM, OVMF e uma sessão com acesso ao UDisks. A autorização nativa abre o dispositivo real somente em leitura. A camada de escrita é descartável.

```bash
RESCUE_BOOT_WAIT=165 RESCUE_UEFI_ONLY=1 RESCUE_SECURE_BOOT=1 RESCUE_FIRMWARE_TEST=1 RESCUE_CONSOLE_TEST=1 RESCUE_BENCH_TEST=1 systemd-run --user --scope -p CPUQuota=22% nice -n 18 /usr/bin/python3 -u scripts/kingston-vm.py
```

## Prova de inicialização do carregador restaurado

`systemd-run --user --scope -p CPUQuota=11% nice -n 18 python3 scripts/efi-lab.py` exige QEMU/KVM, OVMF, grub-mkstandalone com módulos x86_64-efi e objdump. A primeira tentativa com o barramento padrão recusou o bloco somente leitura. A correção conecta a árvore FAT como USB somente leitura. A árvore de teste é privada, sem acesso aos discos do host. Cada partida recebe variáveis OVMF novas e rede desligada. O controlador encerra o QEMU após observar o marcador ou o firmware.

[Três resultados da serial](evidence/efi28.jsonl). Ausência do carregador levou ao firmware. A oficina recuperou a cópia de BOOTX64.EFI de um backup criado por grub-mkstandalone. Após a publicação exclusiva na árvore de teste, o firmware executou o GRUB, que emitiu LAZARUS-EFI-RECOVERED. O retorno do checkpoint produziu de novo os bytes danificados, e a terceira partida terminou no firmware. Este ensaio usa OVMF sem Secure Boot, sem kernel e sem ESP física. Ele distingue restaurar um arquivo de recriar uma partição EFI ausente.

## Decisão comparável no laboratório GPT

`python3 scripts/compare-gpt.py script --repeat 3` gerou seis imagens descartáveis de 8 MiB em ordem aleatória. Para cada condição, o operador, a regra ou o agente recebe a mesma informação sobre as duas assinaturas GPT. A tarefa é escolher entre preservar e restaurar. O executor exige também espelho válido e demais pré-condições da oficina. O mapa da falha só aparece na saída após a série. A aprovação é simulada exclusivamente nas imagens sintéticas. Este teste separa decisão e execução, sem medir o processo completo de manutenção.

[Registros de desenvolvimento](evidence/compare28.jsonl). Sob cota de CPU de 10%, com outra VM em execução, foram observadas três restaurações idênticas ao original com retorno conferido e três preservações sem tentativa de escrita. Dois hashes de entrada distintos, um por tipo de falha. Não extrapolar os tempos para hardware de campo. A decisão humana e a chamada ao provedor tiveram apenas testes de contrato com respostas sintéticas. Não há resultado de participante ou modelo real.

Para uma sessão manual, use `python3 scripts/compare-gpt.py manual --repeat 3`. Para a sessão com Codex, no Live com os fontes da mesma revisão e ferramentas sfdisk e sgdisk no PATH, execute `python3 scripts/compare-gpt.py codex --model "$MODELO" --repeat 3`, informando em MODELO o identificador do modelo definido no protocolo. A sessão exige terminal, autenticação própria pelo dispositivo e armazenamento em /dev/shm. Apenas stdout deve ser redirecionado para o arquivo de resultados privado. Não grave a tela ou stderr do login. Execute os braços em sessões independentes. O modelo não recebe ferramentas, caminhos ou dados do equipamento. Os resultados registram modelo solicitado, tempo, CPU e máximos cumulativos de memória. Tokens e custo permanecem nulos quando indisponíveis. Preserve erros e recusas na análise. O comparativo acadêmico ainda requer casos reservados, operador independente e registro de versão, rede e quotas.

## Resultado no Kingston atualizado

**Passou.** [Chat automático](evidence/uefi28-chat.png), [menu 7 com persistência](evidence/uefi28-bench.png), [volumes](evidence/uefi28-bench-volumes.png) e [redelocal](evidence/uefi28-bench-redelocal.png) foram observados no convidado. A VM sem placa de rede ou disco de cliente retornou contagens nulas. Isso não valida um arranjo degradado físico.

[SecureBoot 1, SetupMode 0 e lockdown integrity](evidence/uefi28-secure-state.png) confirmados dentro do Live. O comando `python3 .rescue/bootlab.py` no diretório pessoal produziu [recusa, reparo e retorno positivos](evidence/uefi28-bootlab.png) para fstab e entrada systemd-boot na própria VM. Encerramento ACPI 0. Setores escritos no Kingston e nas partições 1, 2 e 3 antes e depois da VM permaneceram em 703740, 669568, 4 e 34168. Não houve alteração no carregador do Note ou da mídia.

A suíte pública final com a ISO local passou em **110 testes sem omissões** em 88,094 s. O acréscimo sobre a rodada anterior corresponde a três testes dos adaptadores do experimento. A validação Legacy anterior à etapa 28 está documentada na etapa 27.

# 14 — Console ABNT2 e identidade visual

26/12/2026. Hipótese — aplicar o mapa brasileiro no tty1 permite usar o teclado ABNT2 nos consoles Linux e alternar o layout sem depender da posição da barra.

## Implementação e verificação

No Kingston identificado por by-id, udev e capacidade, a persistência foi atualizada por `bash scripts/install-menu.sh`. Os módulos anteriores e o menu foram guardados localmente em work/before-ui. Após sync, desmontagem e remontagem somente leitura, cmp conferiu menu, console_ui, orchestrator, planner, repair e investigation. Para reverter, restaure o menu e o orchestrator anteriores juntos na persistência. A nova biblioteca pode ficar sem uso. A ISO base não foi regravada.

O mapa é compilado por ckbcomp e carregado por loadkeys em Unicode no tty1 do Live. A seleção é local e limitada a quatro layouts. A primeira tentativa de compilação em modo binário sem Unicode falhou no host. O teste corrigido usa `loadkeys -b -u -`, que converte sem alterar o teclado do host. A suite `PYTHONPATH=src python3 -m unittest discover -s tests -v` passou em 48 testes. Veja evidence/keyboard-tests.txt.

O teste em QEMU segue a etapa 13 com CPUQuota=40%. A mídia física é a base somente leitura, com alterações descartadas em qcow2. O ensaio envia os códigos físicos de ponto e vírgula e barra do teclado US, com e sem Shift. Em ABNT2 espera-se çÇ e ponto e vírgula seguido de dois-pontos. Em seguida o roteiro digita menu, entra em 6 e escolhe 2. O mapa americano facilita o restante dos comandos do monitor QEMU. A seleção da VM não é salva no pendrive real.

PASSOU — boot UEFI pelo Kingston físico com abertura automática do chat, indicação PT-BR / ABNT2 e entrada observada `çÇ;:`. A opção 6 exibiu o seletor com os quatro layouts. Ao trocar para US, a mesma tecla de ç gerou ponto e vírgula. A troca foi limitada ao overlay descartável da VM. O teste de compilação cobriu a barra ABNT2 no código 89. Não houve digitação em hardware físico nem novo boot para validar retenção de uma preferência diferente. O firmware e o GRUB ficam fora do escopo. Os scripts de build foram atualizados, sem gerar outra ISO.

- [Entrada do chat](evidence/ui-console.png)
- [Teclas no ABNT2](evidence/ui-br-keys.png)
- [Menu principal](evidence/ui-tools.png)
- [Seletor](evidence/ui-keyboard.png)
- [Teste após a troca](evidence/ui-us-keys.png)

## Retomada da etapa 13 no mesmo boot

PASSOU — o controlador concluiu com saída 0. Ver [extrato serial do ensaio](evidence/ui-overlay-live.txt). O identificador de montagem de /etc/hosts coincidiu com os de /etc e / no OverlayFS original antes e depois, sem cópia de /etc para RAM. Os três hashes dos módulos carregados conferiram com as fontes. O Codex autenticado no Note solicitou resolver e propôs live_localhost com base nas observações do Live. O chat foi exercitado em pseudoterminal, com login e aprovação simulados. O teste verificou o arquivo, a resolução IPv4, o checkpoint e o retorno ao conteúdo inicial por /desfazer.

A repetição com as mesmas decisões em cache e falha NSS induzida verificou a reversão automática, o JSONL e o SHA-256 original 3fb899038d4647060205aaeb1127757428c9efe7af8c97a967965a2b0881560b. O teste restaurou nsswitch.conf e o QEMU encerrou. A escrita atingiu somente o overlay da VM. O ensaio não mede a taxa de sucesso do modelo nem valida login dentro do Live.

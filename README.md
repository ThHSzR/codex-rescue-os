# Lazarus OS

O objetivo do Lazarus OS é substituir o WinPE personalizado na bancada técnica com um sistema independente baseado em Debian Live. O diagnóstico e a recuperação de instalações Windows devem rodar a partir do Linux, sem exigir WinPE.

**Bancada técnica** · Digite `/bancada` no chat ou use a opção 7 do menu. [Sondas, relatório, oficina de cópias, BootNext e limites](audit/v1/25-bancada.md) · [Recuperação de perfis e 23 utilitários](audit/v1/26-recuperacao.md) · [Boot e laboratório GPT/MBR](audit/v1/27-laboratorio.md) · [Escopo da issue 1](https://github.com/ThHSzR/lazarus-os/issues/1)

[Recuperação de arquivos de boot, volumes e rede local](audit/v1/28-boot.md) · [Triagem, quarentena e SSH](audit/v1/29-triagem.md)

[Primeiro uso](#4-primeira-sessão) · [Comandos](#5-comandos-e-teclado) · [Código](src/rescue_os/) · [Construção](#12-construção-da-imagem) · [Auditoria V1](audit/v1/README.md) · [Protocolo do TCC](docs/experiments/protocol.md)

![Lazarus OS — ambiente portátil de diagnóstico e recuperação](docs/assets/rescue.svg)

O **Lazarus OS** inicia um Linux pelo USB para investigar uma máquina mesmo quando o sistema instalado não consegue dar boot. O operador descreve o sintoma em português, acompanha as verificações e decide se autoriza uma mudança. A V1 também opera sem conta e sem internet, com inventário local, regras de diagnóstico e ferramentas de terminal.

**V1 experimental · Debian Live 13.8.0 Standard · amd64 · console PT-BR / ABNT2.** [BIOS Legacy e UEFI validados em QEMU/KVM](audit/v1/22-firmware.md) pelo mesmo Kingston DataTraveler 2.0 de 16 GB físico. A [etapa 21](audit/v1/21-lazarus.md) documenta a migração para Lazarus OS. O Kingston abre o chat sem seleção no carregador. [Boot direto e Secure Boot](audit/v1/24-direct.md). Codex é o agente de IA.

> [!IMPORTANT]
> **Para usar o Kingston preparado**, inicie pela entrada normal do USB e digite `/local`. **Para conhecer o projeto sem gravar um pendrive**, siga o [ensaio local](#11-laboratório-local). O Git contém os fontes, os testes e as evidências. A ISO, o executável do Codex, os backups e as credenciais ficam fora do repositório. Gravar apenas a ISO base não reproduz a sessão completa das fotos.

[![Console de diagnóstico aberto automaticamente no Kingston físico em QEMU](audit/v1/evidence/phoenix-chat.png)](audit/v1/evidence/phoenix-chat.png)

*O prompt `Você >` já aceita comandos locais. O login do Codex é opcional e feito no próprio Live. [Ver todas as telas](docs/galeria.md) · [Guia da V1](docs/v1.md) · [Política de segurança](SECURITY.md).*

## Sumário

1. [Escopo, versões e evidências](#1-escopo-versões-e-evidências)
2. [Arquitetura e fluxo de decisão](#2-arquitetura-e-fluxo-de-decisão)
3. [Pendrive e sequência de boot](#3-pendrive-e-sequência-de-boot)
4. [Primeira sessão](#4-primeira-sessão)
5. [Comandos e teclado](#5-comandos-e-teclado)
6. [Diagnóstico local e sondas](#6-diagnóstico-local-e-sondas)
7. [Login, rede e privacidade](#7-login-rede-e-privacidade)
8. [Planejamento iterativo](#8-planejamento-iterativo)
9. [Reparo, autorização e reversão](#9-reparo-autorização-e-reversão)
10. [Persistência, arquivos e auditoria](#10-persistência-arquivos-e-auditoria)
11. [Laboratório local](#11-laboratório-local)
12. [Construção da imagem](#12-construção-da-imagem)
13. [Instalação e manutenção do Kingston](#13-instalação-e-manutenção-do-kingston)
14. [Validação em máquina virtual](#14-validação-em-máquina-virtual)
15. [Diagnóstico de falhas](#15-diagnóstico-de-falhas)
16. [Pesquisa, histórico e referências](#16-pesquisa-histórico-e-referências)

## 1 Escopo, versões e evidências

A primeira pergunta de um atendimento é **qual sistema está apresentando o problema?** Ao iniciar pelo USB, o kernel em execução, a rede, o diário e a raiz `/` pertencem ao Live. O Linux do cliente pode estar desligado, criptografado ou sequer montado. Uma falha observada em um ambiente não se transfere automaticamente ao outro.

| Componente | O que existe na V1 | Limite da evidência |
|---|---|---|
| Base inicializável | Debian Live, SquashFS e CLI Python | A [imagem de laboratório](audit/v1/03-build-v1.md) é construída separadamente dos arquivos persistentes. |
| Pendrive de referência | USB físico apresentado ao QEMU com camada de escrita descartável | [Revisão inicial](audit/v1/06-kingston-real.md) e [Lazarus OS em SeaBIOS e OVMF](audit/v1/22-firmware.md). Os ensaios não certificam o firmware de cada placa-mãe. |
| Interface | Chat em terminal, menu numérico, teclado e shell de manutenção | O perfil inicia a interface no primeiro console local. Não há desktop gráfico na configuração de referência. |
| Diagnóstico | CLI de inventário, regras locais e 11 sondas para planejamento | As informações dependem dos comandos, permissões, sensores e dispositivos visíveis. |
| Integração online | Codex CLI executado dentro do convidado | [Login e conversa](audit/v1/15-login-live.md) foram testados separadamente da sessão de boot sem rede da etapa 20. |
| Reparo | Duas operações de resolução de nomes, cada uma com dois alvos possíveis | O [ensaio de reversão](audit/v1/14-teclado.md) cobre `localhost` no Live. O restante do catálogo tem cobertura diferente. |
| Segurança | Catálogo fechado, revisão humana, verificação, checkpoint e registro | O operador com sudo e o próprio Live são confiáveis. Não há bloqueador físico de escrita. |

O número `0.1.0` em [pyproject.toml](pyproject.toml) identifica o pacote Python. **V1** identifica o protótipo, **13.8.0** identifica a distribuição de origem e **01–22** identificam etapas da auditoria. Para repetir um resultado, anote também o commit e os hashes dos artefatos.

A oficina trabalha em cópias de configuração GRUB, tabelas GPT e MBR e volumes ext, FAT e exFAT. BootNext altera uma escolha UEFI no Live mediante autorização. Não há reparo geral de firmware ou discos físicos. Também não oferece recuperação automática de Windows, serviço SSH previamente provisionado, PXE ou gestão de uma frota. O [roteiro](ROADMAP.md) separa evolução prevista de funcionalidade demonstrada.

## 2 Arquitetura e fluxo de decisão

O operador controla a sessão. O orquestrador decide o que uma solicitação pode acionar. O planejador oferece ao modelo uma lista de sondas disponíveis e recebe uma decisão estruturada. O executor local conhece os arquivos e as operações permitidas. A saída textual do modelo nunca é interpretada como comando de shell pelo fluxo de reparo.

```mermaid
flowchart TD
    A["Relato e identificação do alvo"] --> B{"Modo da sessão"}
    B -->|Local| C["Inventário e regras"]
    B -->|Online| D["Planejador oferece sondas e resultados"]
    D --> E{"Decisão válida?"}
    E -->|Sonda disponível| F["Python coleta evidência local"]
    F --> D
    E -->|Inválida ou sem suporte| G["Inconclusivo"]
    E -->|Hipótese com fontes| H["Conclusão e eventual proposta"]
    C --> I["Operador escolhe ação manual"]
    H -->|Aplicar| J["Revalidar alvo, conteúdo e risco"]
    I --> J
    J --> K{"Código local confirmado?"}
    K -->|Não| L["Cancelar sem modificar o alvo"]
    K -->|Sim| M["Salvar e conferir checkpoint"]
    M --> N["Trocar arquivo e verificar"]
    N -->|Passou| O["Registrar resultado"]
    N -->|Falhou| P["Restaurar se seguro ou informar conflito"]
    P --> O
```

O diagrama mostra a rota de uma possível escrita. A maior parte das consultas termina na análise. A auditoria também recebe eventos durante a coleta, a seleção de sondas e o cancelamento.

| Fonte | Entrada | Saída ou responsabilidade |
|---|---|---|
| [cli.py](src/rescue_os/cli.py) | Subcomandos do terminal | JSON por achado, verificação de log e recusa de escrita bruta |
| [core.py](src/rescue_os/core.py) | Consultas locais fixas | Achados, eventos JSONL e validação estrutural |
| [menu.py](src/rescue_os/menu.py) | Escolha numérica | Encaminhamento para chat, terminal, teclado ou diagnóstico |
| [console_ui.py](src/rescue_os/console_ui.py) | Terminal, preferência e dimensões | Cabeçalho, cores, mapa de teclado e QR público |
| [investigation.py](src/rescue_os/investigation.py) | Texto e resumo local | Investigação por palavras-chave e medições determinísticas |
| [orchestrator.py](src/rescue_os/orchestrator.py) | Entrada do operador | Sessão, login, histórico, chamada do provedor e revisão de propostas |
| [planner.py](src/rescue_os/planner.py) | Estado do caso e decisão JSON | Sonda, hipótese, proposta ou encerramento inconclusivo |
| [repair.py](src/rescue_os/repair.py) | Alvo, operação, referência e confirmação | Checkpoint, escrita, verificação e recuperação |
| [scripts/console/](scripts/console/) | Imagem e configuração persistente | Serviço de boas-vindas, carregamento antecipado e atualização específica do USB |

### Quem tem permissão para quê

| Identidade | Permissão efetiva no fluxo normal |
|---|---|
| Operador no Live | Usa o console como `user`, escolhe o alvo, confirma a operação e pode abrir o shell. Quem alcança fisicamente a sessão automática tem acesso à interface. |
| Processo do Codex | Trabalha em diretório temporário. Recebe texto e resultados selecionados. A integração desabilita ferramentas de execução, plugins, busca web e multiagentes. |
| Orquestrador | Valida o contrato, escolhe entre funções já implementadas e confere o hash do executor. |
| Executor de reparo | Recebe elevação local via sudo para a rotina revisada. Exige terminal, ambiente Live e confirmação por operação. |
| Instaladores no computador de preparação | Podem gravar mídia e dependem de autorização administrativa separada. Não fazem parte do catálogo da IA. |

O hash do executor detecta divergências entre arquivos distribuídos juntos. Quem comprometer o usuário e puder modificar também o orquestrador poderá modificar essa comparação. Para uso com terceiros, trate o USB como material administrativo, mantenha custódia física e valide sua origem. Consulte os [limites de confiança](docs/architecture.md).

## 3 Pendrive e sequência de boot

### Geometria observada

Kingston DataTraveler 2.0, **15.483.273.216 bytes**. O fabricante identifica o dispositivo como 16 GB. O sistema mostra aproximadamente 14,4 GiB. Os setores desta tabela têm 512 bytes. Os números descrevem a unidade do ensaio e não servem como receita de particionamento para outra mídia.

| Região | Primeiro setor | Tamanho em bytes | Função |
|---|---:|---:|---|
| MBR | 0 | 512 | Código e entradas da tabela híbrida |
| Partição 1 | 64 | 2.022.080.512 | Área inicializável da imagem híbrida |
| Partição 2 | 4.384 | 3.407.872 | EFI incluída no intervalo da imagem |
| Partição 3 | 3.983.360 | 13.443.792.896 | ext4 com rótulo `RESCUE-PERSIST` |

A entrada EFI está **dentro** da faixa descrita pela primeira partição. Somar os tamanhos duplica parte da capacidade. Esse detalhe explica por que o atualizador confere os intervalos permitidos mesmo quando abre somente a partição 1. O MBR do pendrive contém a entrada extra da persistência.

### Do firmware até o prompt

1. Escolha o Kingston no firmware da máquina. No USB, o GRUB em UEFI usa a entrada zero com menu oculto e tempo zero. Em Legacy, o ISOLINUX chama diretamente o rótulo `live-amd64`.
2. Aguarde a leitura do kernel e do initramfs, sem pressionar Enter. Pode ocorrer uma transição preta antes da primeira tela da fênix.
3. Na entrada normal, `boot=live` e `splash` habilitam a arte em `/dev/tty1`. O script escreve uma linha ao iniciar, após `init-top`, após `init-premount` e depois de `mountroot`. Os segmentos mostram etapas reais. Não há espera artificial nem previsão de tempo restante.
4. O Live lê `filesystem.module`, monta a base `filesystem.squashfs` e o módulo `rescue-os.squashfs`. A configuração `/ union` de `persistence.conf` permite sobrepor as alterações da partição persistente.
5. O serviço `rescue-welcome.service` mostra a fênix durante a inicialização do systemd. A configuração do primeiro console verifica se o gerador do Live permitiu o login automático de `user`. Se não houver essa autorização, a rotina recorre ao login convencional.
6. O [perfil de entrada](scripts/menu-login.sh) verifica tty1, usuário sem privilégios de root e ausência de sessão SSH. O menu tenta aplicar o teclado e abre o chat. Se o executável necessário estiver ausente, a interface pode cair no menu local.

| Carregamento inicial | Sistema Live montado |
|---|---|
| [![Primeiras etapas](audit/v1/evidence/phoenix-start.png)](audit/v1/evidence/phoenix-start.png) | [![Indicadores de montagem concluída](audit/v1/evidence/phoenix-loading.png)](audit/v1/evidence/phoenix-loading.png) |

**Leitura da etapa 20** · Após Enter, a captura ainda mostrava o GRUB aos 0,153 s. Houve tela preta aos 10,533 s e um quadro distorcido aos 11,533 s. A arte ficou legível aos 12,637 s, a montagem aparecia concluída aos 23,092 s e o chat estava aberto aos 42,993 s. Esses valores são instantes de captura de uma execução limitada a 50% de CPU. Não representam duração de cada etapa, média ou garantia de desempenho.

[Entrada no console](audit/v1/18-console.md) · [Construção do carregamento](audit/v1/19-loading.md) · [Conferência da mídia](audit/v1/20-loading-kingston.md)

## 4 Primeira sessão

### Antes de iniciar

- Confirme que você tem autorização para examinar a máquina. Identifique o disco do cliente e o USB de resgate antes de qualquer montagem.
- Para uma coleta sem provedor remoto, deixe a rede desconectada. Para autenticar o Codex, prefira uma conexão cabeada com DHCP disponível e separe um celular ou navegador confiável.
- Use o seletor temporário de boot. Para Secure Boot, escolha a entrada UEFI do Kingston. Para Legacy, escolha a entrada USB convencional. Aguarde o chat. O teste cobre o perfil OVMF com chaves Microsoft da [etapa 23](audit/v1/23-secure-boot.md). A política de confiança de outras máquinas pode variar.
- Se o dispositivo estiver em uma VM, confira se a lista de discos do convidado contém somente as mídias previstas no ensaio.

### Um primeiro atendimento sem escrita no sistema do cliente

No prompt `Você >`, envie uma linha de cada vez. As linhas abaixo são entradas de exemplo. As respostas dependem da máquina.

```text
/dados
/local
O Linux instalado parou de iniciar após uma queda de energia. O SSD aparece? Em qual modo o Live iniciou?
/sondas
menu
```

1. Em `/dados`, confira a arquitetura, o kernel, a raiz atual, a presença de discos e a rota padrão.
2. Em `/local`, leia os alertas de regras. Se não houver alerta, continue investigando o sintoma. A cobertura das regras é limitada.
3. Antes do login, o relato aciona investigação local por tema. Depois do login, o mesmo relato pode iniciar um caso online.
4. No menu, use `2` para comparar tamanho, tipo e montagem. Um dispositivo ausente no Live exige outra investigação antes de qualquer tentativa de reparar arquivos.
5. Use `5` para iniciar outra conversa. Ao fechar o chat, o histórico mantido em memória e a sessão temporária daquele chat deixam de estar disponíveis pelo fluxo normal.

**Exemplo de escopo.** “O navegador do sistema instalado não abre sites” e “o Live não consegue autenticar o Codex” são incidentes distintos. A rota padrão do Live ajuda a explicar o segundo. Para o primeiro, a configuração do Linux instalado precisa ser observada separadamente.

## 5 Comandos e teclado

### No prompt do chat

| Entrada | Efeito | Atenção |
|---|---|---|
| Texto livre | Abre uma investigação local ou um caso com o Codex | Nomeie o alvo e o sintoma. Remova dados pessoais. |
| `/dados` | Mostra o resumo técnico local em JSON | Não é uma prévia completa do próximo envio online. |
| `/local` | Executa regras fixas, inclusive durante uma sessão online | Não encerra a autenticação. |
| `/sondas` | Lista identificadores e descrições do catálogo | A listagem não dispara todas as medições. |
| `/versao` | Consulta a versão do executável instalado | Anote-a antes de comparar ensaios. |
| `qr` ou `/qr` | Mostra a prévia do endereço de autorização | Não cria código de acesso. |
| `/login` | Mostra o QR e inicia a autenticação após Enter | Requer rede e autorização no navegador. |
| `/retomar` | Retoma um caso interrompido pelo provedor | Exige a mesma sessão online e um caso recente. |
| `/aplicar` | Abre a revisão da oferta mais recente | O operador ainda precisa confirmar localmente. |
| `/cancelar` | Descarta a oferta pendente | Não reverte uma mudança já concluída. |
| `/reparar` | Mostra a sintaxe do reparo manual quando usado sozinho | Com alvo e ação válidos, abre a revisão. |
| `/desfazer ALVO AÇÃO ID` | Solicita a recuperação de um checkpoint | Exige identidade e conteúdo compatíveis. |
| `teclado` ou `/teclado` | Abre o seletor de mapas | Útil quando a tecla de barra está em posição inesperada. |
| `menu`, `/menu`, `/sair` ou `0` | Sai da conversa e exibe as ferramentas | Não desliga a máquina. |

**Uma oferta vale para a próxima entrada não vazia.** Se quiser revisá-la, use `/aplicar` imediatamente. Até uma consulta como `/dados` pode consumir a oferta anterior. A validade temporal máxima é de cinco minutos.

### No menu de ferramentas

| Tecla | Função | O que observar |
|---|---|---|
| `1` | Diagnóstico local | Estado dos coletores, espaço e caminho do registro |
| `2` | Discos e partições | Nome, tamanho, tipo, sistema de arquivos, somente leitura e montagens |
| `3` | Rede e rotas | Endereços resumidos e rotas da máquina em execução |
| `4` | Validar auditoria | Estrutura e contagem de eventos do arquivo padrão |
| `5` | Conversar com Codex | Nova sessão de diagnóstico |
| `6` | Teclado | PT-BR / ABNT2, US / ANSI, US Internacional ou Português de Portugal |
| `0` | Terminal | Para voltar, digite `rescue-menu` no shell que carregou o perfil. |

| Ferramentas no Kingston | Seletor de teclado |
|---|---|
| [![Menu do ensaio físico](audit/v1/evidence/direct-uefi-console-tools.png)](audit/v1/evidence/direct-uefi-console-tools.png) | [![Teclados do Lazarus OS](audit/v1/evidence/phoenix-keyboard.png)](audit/v1/evidence/phoenix-keyboard.png) |

O teclado brasileiro é o padrão quando não existe preferência válida. A escolha fica em `~/.config/rescue-os/keyboard`. O programa usa o mapa do console Linux no Live e exige tty1 para aplicá-lo. A mudança alcança os consoles virtuais locais. Firmware, GRUB, cliente SSH e teclado do Linux instalado têm configurações próprias. Se aparecer “Teclado não confirmado”, teste `ç`, `Ç`, `/` e `?` antes de digitar caminhos ou códigos.

[Voltar ao sumário](#sumário)

## 6 Diagnóstico local e sondas

### Três maneiras de coletar evidências

| Caminho | Quem escolhe a coleta | Rede e efeito local |
|---|---|---|
| `rescue-os diagnose` ou opção `1` | Sequência fixa em [core.py](src/rescue_os/core.py) | Lê estado do sistema e acrescenta um evento ao log. Não precisa consultar o provedor. |
| Relato antes do login | Regras em [investigation.py](src/rescue_os/investigation.py) | Selecionam temas por palavras-chave. O tema de rede pode consultar um nome externo se houver link e rota. |
| Relato após login | Planejador com decisões do Codex | Envia o relato ao provedor e coleta as sondas permitidas uma por rodada. |

**Sem IA** e **sem tráfego externo** são requisitos diferentes. Para operar em isolamento, mantenha a rede desconectada. A consulta de nomes usa a configuração de resolução do sistema e pode gerar tráfego mesmo quando nenhum modelo é chamado.

### O inventário fixo

O comando executa as consultas com listas de argumentos, sem shell intermediário. As ferramentas externas têm limite padrão de cinco segundos. As duas primeiras medições vêm do Python.

| Campo `check` | Origem | Interpretação |
|---|---|---|
| `platform` | Plataforma, versão do kernel, arquitetura, Python e UID | Identifica o ambiente que executou a coleta. |
| `filesystem` | Uso da raiz consultada | Total, usado e livre em bytes. O padrão é `/`. |
| `block_devices` | `lsblk` em JSON | Árvore de dispositivos, partições, sistemas de arquivos e pontos de montagem. |
| `mounts` | `findmnt -J` | Contagem das entradas de primeiro nível recebidas. |
| `ip_addresses` | `ip -j address show` | Estado e endereçamento das interfaces locais. |
| `routes` | `ip -j route show` | Rotas visíveis na consulta padrão do Live. |

A CLI pode exibir caminhos, endereços e identificadores locais. O resumo do chat reduz esses dados a arquitetura, kernel, espaço livre em MiB, até 32 discos resumidos, presença de rota IPv4 padrão e contagem de links ativos. `unavailable` indica coleta indisponível. Um retorno vazio, um valor ausente e uma medição igual a zero exigem interpretações distintas.

As regras de `/local` sinalizam ausência de rota padrão IPv4, lista vazia de discos e menos de 512 MiB disponíveis na raiz atual. Esse limite é uma regra do protótipo. Um alerta de espaço no Live não demonstra falta de espaço na instalação do cliente.

### Catálogo completo do planejador

Os nomes a seguir correspondem a [CATALOG e collect](src/rescue_os/planner.py). Use `/sondas` para conferir a versão disponível na sessão. Digitar o nome de uma sonda como texto livre não força sua execução.

| Sonda | Como mede | O que a resposta permite concluir |
|---|---|---|
| `links` | Lê interfaces sem loopback, `LOWER_UP` e endereços IPv4 | Quantas interfaces existem, quantas têm portadora e quantas têm IPv4. As contagens não garantem que seja a mesma interface. |
| `rotas` | Consulta rotas padrão IPv4 e IPv6 separadamente | Presença de caminhos padrão. Não testa o próximo salto. |
| `resolver` | Busca diretiva `nameserver` e a forma esperada de `127.0.0.1 localhost` | Retorna indicadores. Outras formas válidas de mapeamento exigem revisão. |
| `dns` | Com portadora e rota IPv4, chama `getent ahostsv4 chatgpt.com` | Testa a resolução pelo NSS do Live. Não isola um servidor DNS específico. |
| `linux_offline` | Examina os arquivos elegíveis de uma raiz montada em `/mnt/rescue-target` | `false` sinaliza ausência elegível. `null` também pode significar arquivo protegido ou inacessível. |
| `boot` | Verifica `/sys/firmware/efi` e tipos de partição em `lsblk` | Modo do Live e quantidade de possíveis partições EFI. Não comprova que um carregador funcione. |
| `discos` | Consulta tamanho, remoção, somente leitura e sistemas de arquivos | Até 32 discos, com até 32 filhos por disco. Não mede saúde SMART. |
| `io` | Procura `I/O error` e `blk_update_request` em até 100 mensagens de erro do kernel deste boot | Conta ocorrências acessíveis. Falta de acesso ao diário não prova ausência de falha. |
| `espaco` | Consulta `statvfs("/")` | MiB disponíveis e inodes livres na raiz do Live. |
| `memoria` | Lê `/proc/meminfo`, carga de um minuto e CPUs | RAM total e disponível, swap total e livre em MiB. A carga não é percentual de CPU. |
| `temperatura` | Busca zonas térmicas do tipo `x86_pkg_temp` | Maior leitura disponível em °C. Uma VM pode não expor o sensor. |

### Como interpretar uma falha de rede

1. **Sem portadora** — confira o cabo, o adaptador ou a associação à rede. Um novo DNS não cria enlace.
2. **Portadora sem IPv4** — verifique a obtenção de endereço. Não deduza que o roteador falhou apenas pela contagem de interfaces.
3. **IPv4 sem rota padrão** — confira a configuração de gateway. Uma rede isolada pode funcionar exatamente assim por projeto.
4. **Rota presente e resolução falhando** — compare a configuração do resolvedor com o resultado de `getent`. Verifique se o arquivo pertence a um gerenciador.
5. **Nome resolvido e login falhando** — investigue relógio, TLS, política de rede e conta. O sucesso de uma consulta de nomes não valida uma sessão HTTPS.

## 7 Login, rede e privacidade

### Autorizar pelo celular

[![QR público para a página de autorização por dispositivo](docs/assets/codex-device.png)](https://auth.openai.com/codex/device)

1. Confira a conectividade do Live e use `/versao`. Para testar apenas a legibilidade do desenho, digite `qr`.
2. Digite `/login`. Escaneie o QR ou abra [auth.openai.com/codex/device](https://auth.openai.com/codex/device) em um navegador confiável. Confira o domínio.
3. Pressione Enter no Live para limpar a prévia e iniciar o fluxo de dispositivo. O código temporário aparece no console.
4. Informe o código somente na página oficial e aprove a conta pretendida. O comando aguarda por até 900 segundos. O provedor pode expirar o código antes desse limite.
5. Aguarde a confirmação no Live. Para uma primeira prova, pergunte “Quanta memória está disponível neste Live? Cite a medição usada e o que você não conseguiu observar.”
6. Use `/sair` quando terminar. Em equipamento compartilhado, confira o encerramento da sessão e não deixe o terminal acessível.

O **QR contém apenas o endereço público**. Ele pode ser publicado no manual. O código seguinte é privado e deve ficar fora de fotos, logs, transmissões de tela e commits. No ensaio da [etapa 17](audit/v1/17-qr-kingston.md), a primeira tentativa de leitura falhou. A revisão ampliou os módulos para terminais com pelo menos 77 colunas e 42 linhas. O ZBar confirmou a URL nas duas prévias em 1280 × 800. A autenticação completa foi demonstrada na [etapa 15](audit/v1/15-login-live.md).

### O que sai da máquina

| Dado | Tratamento pela implementação |
|---|---|
| Relato | O planejador online recebe até 3.000 caracteres da pergunta. Um segredo escrito pelo operador pode entrar nesse texto. |
| Conversa | Até quatro pares anteriores. O histórico em memória limita cada resposta guardada a 2.000 caracteres. |
| Estado do caso | Resultados das sondas, decisões anteriores, opções disponíveis, reparos elegíveis e orçamento restante de sondas. |
| Dados de rede | As sondas resumem informações. O serviço de resolução configurado pode receber consultas e o provedor online recebe a conexão da máquina. |
| Credenciais | O Live chama o executável com `HOME` e `CODEX_HOME` em diretório temporário sob `/dev/shm`. O encerramento normal remove esse diretório. A limpeza local não equivale a revogação da conta. |
| Auditoria | O programa grava eventos locais. Saída do terminal e registros auxiliares podem conter mais dados que o JSONL. |

O processo de inferência usa `codex exec` com configuração do usuário ignorada, sessão efêmera e modo de leitura. O contrato JSON é gravado em diretório temporário. A pergunta entra pela entrada padrão e a resposta é lida de um arquivo temporário. O modelo e o consumo efetivamente usados devem ser anotados por ensaio. A V1 não promete gratuidade, conectividade ou disponibilidade de cota.

## 8 Planejamento iterativo

O [planejador](src/rescue_os/planner.py) recebe uma função de decisão e uma função de leitura. Essa separação permite testar o comportamento com respostas controladas sem autenticar uma conta. O provedor conectado na interface da V1 é o Codex. Trocar de provedor exigiria implementar e validar outro adaptador.

### Contrato de uma rodada

| Campo | Conteúdo permitido |
|---|---|
| `acao` | Nome de sonda ainda disponível, `hipotese` ou `inconclusivo` |
| `analise` | Texto não vazio de até 2.200 caracteres |
| `fontes` | Lista de chaves de observações que já existem no caso |
| `reparo` | `nenhum` ou opção elegível vinculada à hipótese e à fonte exigida |

Exemplo didático de uma decisão intermediária, sem dados de cliente e sem alegação de execução real.

```json
{
  "acao": "resolver",
  "analise": "Vou conferir a configuração local antes de atribuir a falha ao servidor de nomes.",
  "fontes": [],
  "reparo": "nenhum"
}
```

A rotina executa a leitura permitida, exibe o resultado, registra se ele estava disponível e envia o novo estado na rodada seguinte. A escolha anterior sai do catálogo. Uma hipótese exige pelo menos uma fonte observável. O verificador recusa ações fora do catálogo, referências inexistentes e propostas sem a evidência correspondente. Essa validação estrutural não prova que a explicação causal do modelo esteja correta.

| Limite | Valor | Quando termina |
|---|---:|---|
| Sondas por caso | 5 | Depois da quinta observação restam as decisões de encerramento. |
| Orçamento por chamada do planejador | 180 s | Verificado entre rodadas. Uma retomada inicia outra chamada preservando as medições. |
| Chamada ao provedor por rodada | Até 90 s | Usa o menor valor entre esse teto e o orçamento restante. |
| Retomada | 300 s | Contados da criação do caso. Só existe para interrupção recuperável mantida na sessão. |
| Oferta | 300 s | Contados da proposta. Também se perde na próxima interação não vazia. |
| Código de ação | 120 s | Gerado no terminal para uma revisão específica. |

**Se a conexão cair**, tente `/retomar` na mesma conversa. Se a resposta for inválida ou o caso já tiver terminado como inconclusivo, descreva o sintoma de novo. Para trabalhar sem o provedor, use `/local`. Esses limites regulam tempo e quantidade de sondas. Não representam um teto monetário nem um limite de tokens imposto pelo projeto.

## 9 Reparo, autorização e reversão

### Escolha o alvo antes da operação

| Alvo | Raiz | Como é validado |
|---|---|---|
| `live` | `/` do Debian Live | Releitura exata e, no reparo direto, teste funcional IPv4. A persistência pode conservar a mudança. |
| `linux` | `/mnt/rescue-target` | Exige outra montagem, caminho real, `etc` no mesmo dispositivo da raiz montada e presença de `etc/os-release`. A verificação é estática. |

Para o alvo instalado, o operador identifica e monta a raiz. A aplicação não escolhe uma partição automaticamente. Comece a investigação em leitura quando o sistema de arquivos e o procedimento permitirem. Uma alteração autorizada exige que o alvo seja gravável. Confira a origem antes de prosseguir.

```sh
lsblk -o NAME,TYPE,SIZE,FSTYPE,RO,RM,MOUNTPOINTS
findmnt -M /mnt/rescue-target -o SOURCE,TARGET,FSTYPE,OPTIONS
```

Se a origem for ambígua, o volume estiver degradado ou o backup não tiver sido verificado, encerre a etapa de escrita. A confirmação `BACKUP` é uma declaração do operador. O executor não verifica a existência de uma cópia externa.

### Catálogo de alterações

| Entrada manual no chat | Arquivo relativo à raiz | Mudança permitida |
|---|---|---|
| `/reparar live localhost` | `etc/hosts` | Acrescenta `127.0.0.1 localhost` ao Live quando falta o nome. |
| `/reparar linux localhost` | `etc/hosts` | Mesma inclusão na instalação montada. |
| `/reparar live dns` | `etc/resolv.conf` | Acrescenta uma diretiva `nameserver` no Live com o endereço escolhido pelo operador. |
| `/reparar linux dns` | `etc/resolv.conf` | Mesma inclusão no Linux montado. |

A IA só pode propor `live_localhost`, `linux_localhost`, `live_dns` ou `linux_dns`. Para o Live, a fonte de configuração é `resolver`. Para o Linux montado, é `linux_offline`. Uma proposta de DNS no Live exige ausência da diretiva, portadora, IPv4, rota padrão e falha de resolução observada. Ao aplicar, o orquestrador consulta novamente as condições de rede. A rota manual dispensa uma proposta do modelo e continua sujeita às verificações do executor.

O DNS é informado no terminal. O código rejeita endereços de loopback, multicast, não especificados, link-local, reservados ou com identificador de escopo. A aceitação sintática não garante confiança no servidor. Use um resolvedor autorizado para aquela rede.

### O que bloqueia uma escrita

- Caminho com link simbólico, arquivo que é ponto de montagem separado, arquivo não regular ou com mais de um link físico.
- Proprietário incompatível, diretório de configuração gravável por grupo ou outros, bits especiais, permissões de escrita excessivas ou atributos estendidos no arquivo.
- Proposta sobre arquivo acima de 65.500 bytes. Na transação, entrada e resultado devem caber em 65.536 bytes.
- Mapeamento de `localhost` já existente ou qualquer diretiva `nameserver` na operação correspondente. O executor não substitui configurações existentes.
- Dispositivo, inode ou SHA-256 diferente do capturado na oferta. Durante a confirmação, a rotina também confere o instante de alteração de metadados e os bytes.
- Executor divergente do valor `REPAIR_HASH`, ausência de terminal interativo, falta das condições do Debian Live ou cofre de checkpoints inseguro.

Um `resolv.conf` gerenciado por link simbólico é um caso comum de recusa. Investigue o serviço responsável. Não remova o link para convencer o executor a aceitar o arquivo.

### Exemplo acompanhado de localhost

1. Relate que o próprio Live deixou de resolver `localhost`. Observe a sonda usada e a hipótese. Se a evidência não sustentar o plano, pare aqui.
2. Caso a interface ofereça a inclusão, digite `/aplicar`. Confira o caminho, a linha proposta, o risco, o SHA-256 anterior e o previsto.
3. Pressione Enter sem código para cancelar. Para autorizar somente aquela operação, digite o código local de oito caracteres hexadecimais dentro da validade.
4. O executor relê o alvo, cria a cópia `.bak`, confere seus bytes e grava metadados `.json`. Anote o ID de 16 caracteres hexadecimais exibido em `Checkpoint`.
5. A rotina escreve um arquivo temporário no mesmo diretório, preserva dono, grupo e modo do alvo, sincroniza o arquivo, usa `os.replace` e sincroniza o diretório.
6. O verificador compara os bytes e procura a entrada esperada. No Live, consulta `getent ahostsv4 localhost` com limite de oito segundos e exige retornos de loopback. Em seguida, relê o arquivo.
7. Teste novamente o aplicativo afetado. Para desfazer, use `/desfazer live localhost ID`, substituindo `ID` pelo identificador real. Confira a nova revisão antes de autorizar.

No reparo de DNS do Live, a consulta funcional usa `chatgpt.com` e exige endereços IPv4 globais. Esse teste pode falhar em uma rede intencionalmente isolada. Um resultado positivo pelo NSS também pode depender de cache ou outra fonte local. No alvo offline e na reversão, a validação é do arquivo. O teste do serviço instalado deve ocorrer depois da inicialização daquele sistema.

| Resultado | Código do executor | Consequência |
|---|---:|---|
| `verified` | 0 | A validação prevista para a operação terminou. |
| `cancelled` | 3 | O operador não confirmou a etapa requerida. |
| `rolled_back` | 4 | A validação falhou e a rotina confirmou a restauração dos bytes anteriores. |
| `failed` | Outro | Examine a mensagem e o checkpoint. Não suponha que o arquivo foi restaurado. |

**Em conflito externo**, a reversão automática só tenta repor a cópia quando o conteúdo ainda corresponde exatamente à escrita da rotina. Se outro processo o alterou, preserve o arquivo e o checkpoint para investigação. O desfazer manual exige a mesma identidade do alvo, o hash posterior esperado e a integridade do backup. A própria restauração cria um novo checkpoint.

[Propostas e replay](audit/v1/11-propostas.md) · [Falha no OverlayFS](audit/v1/12-laboratorio-usb.md) · [Correção por identidade de montagem](audit/v1/13-kingston-overlay.md) · [Repetição com verificação independente](audit/v1/14-teclado.md)

## 10 Persistência, arquivos e auditoria

A base SquashFS permanece somente leitura durante a operação normal. A camada gravável pode alterar a visão que o usuário tem da raiz. Portanto, um arquivo salvo em `/etc` no Live pode reaparecer no boot seguinte. A escrita descartável de um ensaio QEMU pertence a outra camada, fora do convidado.

| Caminho | Responsável e ciclo de vida |
|---|---|
| `/usr/local/bin/rescue-os` | Lançador da CLI incluído na imagem. |
| `/usr/lib/rescue-os/rescue_os/` | Pacote Python do módulo SquashFS. Pode corresponder a uma revisão anterior aos módulos da persistência. |
| `/etc/rescue-welcome.ansi` | Arte exibida pelo serviço de boas-vindas. |
| `/etc/systemd/system/rescue-welcome.service` | Serviço inicial, ligado a `sysinit.target.wants`. |
| `/etc/systemd/system/getty@tty1.service.d/zz-rescue-console.conf` | Ajuste específico do primeiro console. |
| `~/.profile`, `~/.profile.pre-rescue`, `~/.hushlogin` | Entrada automática, cópia anterior do perfil e supressão das mensagens de login respeitadas pela conta. |
| `~/.rescue-menu.py` | Ponto de entrada da interface. |
| `~/.rescue/` | Módulos do chat, planejador, investigação, console e executor. |
| `~/.rescue/bin/codex` | Executável local validado pelo instalador do menu. |
| `~/.config/rescue-os/keyboard` | Preferência de teclado da conta. |
| `~/.local/state/rescue-os/audit.jsonl` | Registro padrão do operador. |
| `/var/lib/rescue-checkpoints/` | Cofre do executor com pares `ID.bak` e `ID.json`. Pode conter configurações privadas. |
| `/dev/shm/rescue-*` | Diretório temporário da conversa. Não deve ser copiado para a persistência. |

Quando o pendrive está montado no computador de manutenção, os arquivos da camada superior aparecem sob `rw/` na partição persistente. Por exemplo, `/home/user/.rescue-menu.py` no convidado corresponde a `rw/home/user/.rescue-menu.py` nessa montagem. Não edite simultaneamente a mesma mídia pelo host e por uma VM.

### Três registros com funções distintas

1. **Execução** — o JSONL local informa quando uma ação foi solicitada, qual componente atuou e o resultado registrado. O diagnóstico da CLI grava a contagem de achados. A saída detalhada vai para o terminal.
2. **Recuperação** — o checkpoint guarda o conteúdo anterior e metadados como identidade, ação, tempo, hashes anterior e posterior e referência de desfazer. Um checkpoint de arquivo não recupera uma partição perdida.
3. **Pesquisa** — [eventos da V1](audit/v1/eventos.jsonl), relatórios, capturas sanitizadas e [manifesto de integridade](audit/v1/SHA256SUMS) documentam os ensaios. Não copie o log privado inteiro para esse conjunto.

Exemplo sintético do formato de um evento local. O horário foi zerado intencionalmente.

```json
{"time_unix":0,"actor":"1000","action":"diagnose","result":"completed","evidence":{"finding_count":6}}
```

O validador exige os cinco campos, tempo numérico e evidência em objeto. Um resultado `valid` com zero eventos pode representar um arquivo vazio. A verificação não comprova autoria, ordem cronológica, ausência de remoção de linhas nem sucesso funcional de um reparo. A variável `RESCUE_OS_AUDIT` altera o destino da CLI. O chat e a opção de validação do menu usam o caminho padrão.

[Voltar ao sumário](#sumário)

## 11 Laboratório local

### Requisitos por tarefa

| Tarefa | Ambiente e ferramentas |
|---|---|
| Ler o código, testar e executar a CLI | Linux, Git, Python 3.11 ou posterior, Bash, Make. O pacote usa a biblioteca padrão. |
| Inventariar com todos os coletores | `lsblk`, `findmnt`, `ip`, `getent` e acesso aos recursos consultados. `lsusb` complementa o inventário. |
| Construir a ISO a partir da base oficial | `xorriso`, `mksquashfs`, `sha512sum`, `sha256sum` e espaço de trabalho separado. |
| Reproduzir o carregamento antecipado | A base exata da etapa 19, Python 3.11+, `dash` e `zstd`. O ensaio usou zstd 1.5.5. |
| Testar boot e persistência | QEMU x86_64, KVM acessível, `qemu-img`, OVMF para UEFI, ferramentas de particionamento e ext4 para discos de teste. |
| Ler o USB na VM | Python do sistema com Gio, UDisks2, ImageMagick e uma sessão capaz de autorizar a leitura. |
| Testar login e leitura de QR | Rede NAT, conta do operador, TigerVNC, ZBar e os requisitos do [roteiro de login](audit/v1/15-login-live.md). |
| Preparar a camada de chat | Primeiro perfil do Live já criado, partição persistente montada e executável `codex` compatível com o hash do instalador. |

### Obter a revisão

Com acesso ao repositório, use um diretório novo. Para quem já está na raiz do clone, basta conferir o estado e o commit. Guarde a identificação junto da evidência de cada ensaio.

```bash
git clone https://github.com/ThHSzR/lazarus-os.git
cd lazarus-os
git status -sb
git rev-parse HEAD
```

### Primeiro teste sem pendrive, sudo ou conta

Execute em Bash, na raiz do clone. O diretório de teste é privado e o log fica separado dos atendimentos reais.

```bash
python3 --version
make test
make audit
```

`make test` valida a sintaxe do inventário, executa [tests/audit.sh](tests/audit.sh) e descobre os testes Python em [tests/](tests/). `make audit` mostra dispositivos e topologia USB no terminal. A saída pode identificar a máquina. Revise-a antes de compartilhar.

```bash
(
  set -eu
  umask 077
  caso=$(mktemp -d)
  export PYTHONPATH="$PWD/src"
  export RESCUE_OS_AUDIT="$caso/audit.jsonl"
  python3 -m rescue_os.cli diagnose > "$caso/achados.jsonl"
  python3 -m rescue_os.cli audit "$RESCUE_OS_AUDIT"
  printf 'Arquivos privados em %s\n' "$caso"
)
```

O arquivo `achados.jsonl` tem uma linha por achado. O arquivo `audit.jsonl` recebe um evento de diagnóstico. Em um log novo, a resposta esperada é `{"events": 1, "valid": true}`. Um código de saída zero indica que a CLI terminou e registrou o evento. Abra o arquivo de achados localmente para verificar quais consultas retornaram `unavailable`.

### Prova negativa sem dispositivo real

O nome abaixo é fictício. O subcomando de bloqueio valida a política sem abrir o dispositivo. O teste espera saída 2 mesmo com confirmação explícita.

```bash
(
  set -eu
  umask 077
  export PYTHONPATH="$PWD/src"
  export RESCUE_OS_AUDIT="$(mktemp)"
  status=0
  python3 -m rescue_os.cli device-write /dev/rescue-fixture --confirm || status=$?
  test "$status" -eq 2
  python3 -m rescue_os.cli audit "$RESCUE_OS_AUDIT"
)
```

A recusa de escrita bruta pertence à CLI. A manutenção do Kingston tem outro processo, outras permissões e riscos próprios.

### Testes específicos

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_planner.py' -v
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_proposals.py' -v
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_repair.py' -v
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_kingston_loading.py' -v
(cd audit/v1 && sha256sum --quiet -c SHA256SUMS)
```

Para o teste adicional de OverlayFS, leia [test-overlay.sh](scripts/test-overlay.sh). Ele cria namespaces de usuário e montagem, usa uma área temporária e depende de suporte local a `unshare`. Se o host bloquear namespaces, registre essa limitação. Não transforme o ensaio em uma montagem sobre o `/etc` real do hospedeiro.

## 12 Construção da imagem

### Quatro artefatos que cumprem funções diferentes

| Artefato | Origem e finalidade |
|---|---|
| `work/debian-live-13.8.0-amd64-standard.iso` | Entrada Debian Standard utilizada no laboratório, 2.024.095.744 bytes. |
| `outputs/rescue-os-debian-13.8.0-amd64.iso` | Imagem personalizada com CLI. A revisão usada como base do carregamento tinha 2.022.440.960 bytes. |
| `outputs/lazarus-phoenix.iso` | Cópia experimental com a interface antecipada do initramfs e manifestos internos atualizados. |
| `outputs/lazarus-direct.iso` | ISO de referência com a fênix e boot direto nos dois modos. O chat ainda exige a persistência configurada. |
| Kingston preparado | Conteúdo inicializável, tabela de partições ajustada e persistência ext4 com o perfil e os componentes do chat. |

**Antes de construir**, use uma árvore de trabalho limpa, com espaço para a entrada, saída e intermediários. O construtor local reutiliza `work/local-live-stage` e remove uma saída anterior de mesmo nome. Preserve fora desse diretório qualquer imagem de referência necessária para a etapa de carregamento.

### Etapa A · Conferir a origem

Obtenha a base da revisão indicada e seu manifesto por uma fonte Debian confiável. A [página de imagens Live](https://www.debian.org/CD/live/) identifica a distribuição. A versão oferecida atualmente pode ser diferente. Guarde a procedência, confira a assinatura do manifesto quando disponível e compare com os [insumos registrados](audit/v1/01-origem-e-integridade.md). A verificação automática do script é por checksum. Ela não autentica por si só quem publicou o manifesto.

```bash
mkdir -p work outputs
(
  set -eo pipefail
  cd work
  grep 'debian-live-13\.8\.0-amd64-standard\.iso$' SHA512SUMS | sha512sum -c -
)
```

[Manifesto SHA-512 do ensaio](audit/v1/inputs/SHA512SUMS) · [Pacotes da base e versões](audit/v1/inputs/filesystem.packages)

### Etapa B · Montar o módulo do projeto

```bash
bash scripts/build-local-live-iso.sh
sha256sum -c outputs/rescue-os-debian-13.8.0-amd64.iso.sha256
```

O [construtor local](scripts/build-local-live-iso.sh) aceita `SOURCE_ISO` e `SOURCE_SHA512SUMS` como caminhos alternativos. A sequência aplicada à **nova imagem de saída** é a seguinte.

1. Valida o SHA-512 da entrada e prepara o pacote Python em `/usr/lib/rescue-os`.
2. Gera o lançador em `/usr/local/bin`, remove caches Python da área de montagem e cria SquashFS com XZ, blocos de 1 MiB e um processador.
3. Define a ordem dos módulos em `/live/filesystem.module`.
4. Ajusta as entradas de boot da cópia para o nome do projeto, persistência e parâmetros de teclado. Essa etapa de construção é distinta da atualização da mídia em uso, que preservou o GRUB já instalado.
5. Usa `xorriso` para reproduzir os dados de boot híbrido, inspeciona El Torito e a área de sistema e grava o SHA-256 externo.

A alternativa [build-live.sh](scripts/build-live.sh) usa `live-build` e as árvores [debian/](debian/) e [config/](config/). Ela exige diretório de construção novo e possui controles próprios para execução administrativa. O método validado nos ensaios da V1 foi o reaproveitamento da ISO oficial.

### Etapa C · Adicionar o carregamento antecipado

> [!CAUTION]
> O [gerador de carregamento](scripts/console/loading.py) conhece uma revisão binária específica. Um novo build da etapa B pode mudar código, datas, compressão e posições. Mesmo com o mesmo nome de arquivo, **confira o SHA-256 antes de prosseguir**. Não substitua o hash esperado para forçar a aceitação de uma ISO diferente.

| Artefatos das etapas 19 a 24 | SHA-256 |
|---|---|
| Base personalizada aceita | `1ec64e011196808fd7422403830125fdf3927e1b3c6e11210680937a69477621` |
| Saída histórica com carregamento | `d3077151ee34dbeffe4f03bede75bc0cee3146d365400a3f2dac3be21f4f129b` |
| Etapa 21 | `b4935e132171f768550f8a82afc3b54d1dee73e02bd1f4282f31338886b35c01` |
| Fênix intermediária | `f3dc9a15307ed0b9d61b011f469cf15d905bccce7a90081581c3baf4bebe2370` |
| Boot direto | `4862fae15387f55358ec78cc511cb766ea00440b1cfca6a816c8524efceb2066` |

Com a entrada exata e um nome de saída ainda inexistente, execute na raiz do clone.

```bash
python3 scripts/console/loading.py outputs/rescue-os-debian-13.8.0-amd64.iso outputs/lazarus-phoenix.iso
python3 scripts/console/direct.py
sha256sum outputs/lazarus-direct.iso
```

O gerador preserva os dois primeiros arquivos CPIO, altera o registro `init` no arquivo principal, verifica a sintaxe com `dash` e recomprime com uma thread. O nível 5 excedeu o espaço reservado em 2.860.029 bytes. O nível 15 coube. A conferência final admite mudança no initramfs e nos manifestos internos MD5 e SHA-256. A segunda geração da [etapa 19](audit/v1/19-loading.md) foi idêntica à primeira com aquela entrada. Isso não demonstra reprodução binária de toda a distribuição a partir de qualquer clone.

## 13 Instalação e manutenção do Kingston

> [!WARNING]
> **O instalador integral apaga o destino.** Quem já tem o Kingston da etapa 20 deve pular a instalação integral. Os caminhos publicados usam `SERIAL_LOCAL` no lugar do identificador privado. Um nome como `/dev/sdb` pode apontar para outro dispositivo depois de uma reconexão.

### Identificação antes da intervenção

1. Faça inventário antes e depois de conectar a unidade. Confirme com o proprietário quais dados precisam ser preservados.
2. Cruze o caminho estável em `/dev/disk/by-id/` com modelo, serial, transporte USB, capacidade em bytes e indicador removível. Confira também a identidade das partições.
3. Verifique montagens do hospedeiro, processos e VMs que possam estar usando a mídia. Não execute dois caminhos de manutenção ao mesmo tempo.
4. Guarde uma cópia externa validada dos dados relevantes. Defina o procedimento de retorno antes de qualquer gravação.
5. Faça a configuração de identificação somente em cópia privada revisada. Não publique os logs locais de instalação nem os arquivos com o serial preenchido.

```bash
make audit
lsblk -b -o NAME,TYPE,SIZE,MODEL,TRAN,RM,RO,FSTYPE,LABEL,MOUNTPOINTS
ls -l /dev/disk/by-id/usb-*
```

### Qual script corresponde a cada situação

| Situação | Script | Efeito e pré-condições |
|---|---|---|
| Mídia destinada a ser apagada | [install-usb.sh](scripts/install-usb.sh) | Exige root, ISO e arquivo de hash. Confere identidade e capacidade, desmonta partições, grava a imagem inteira, compara, acrescenta a entrada 3, cria ext4 e escreve `/ union`. |
| Instalação histórica interrompida antes da partição 3 | [finish-usb-persistence.sh](scripts/finish-usb-persistence.sh) | Exige correspondência com a ISO e com as duas entradas originais. É uma recuperação daquele estado específico. Não é uma atualização rotineira. |
| Perfil do usuário Live já criado | [install-menu.sh](scripts/install-menu.sh) | Atua no diretório persistente do usuário. Verifica o executável, copia a interface e módulos e acrescenta o bloco de entrada ao perfil se ausente. |
| Fênix e entrada no tty1 | [console/install.py](scripts/console/install.py) | Instala arquivos em `rw/etc` e o vínculo do serviço. Recusa caminhos incompatíveis e conteúdo divergente. |
| Carregamento inicial na revisão física de referência | [console/kingston_loading.py](scripts/console/kingston_loading.py) | Confere identidade, layout, imagens, backup e os seis intervalos permitidos. Usa a primeira partição em modo exclusivo para gravar. |

Os instaladores integrais também registram informações em `audit/v1/evidence/install-usb.log`. Trabalhe em cópia separada. Uma execução local pode alterar um arquivo rastreado e introduzir inventário privado. Revise o diff e preserve as evidências históricas.

### Da persistência vazia até o chat

1. Depois de criar a persistência, inicialize o Live normalmente para gerar o usuário e o perfil. Encerre o Live de forma limpa.
2. No computador de preparação, monte somente a partição persistente e confira `persistence.conf`, `rw/home/user/.profile` e o proprietário dessa pasta. O instalador do menu exige que o operador local seja o proprietário.
3. Confira `command -v codex` e o SHA-256 do executável. A revisão do instalador exige `046cfe6da4cb02263537141873d63f8a7b457062aabc4a47d99a08c37ccec51b`. Uma versão diferente precisa de revisão de procedência e compatibilidade.
4. Na cópia privada configurada, execute `bash scripts/install-menu.sh` com a conta correspondente. O script verifica o binário temporário antes da troca, salva o perfil inicial e confere a sintaxe de shell.
5. Para o serviço de console, confira a [etapa 18](audit/v1/18-console.md). A chamada administrativa é `pkexec /usr/bin/python3 -I "$PWD/scripts/console/install.py" install`. O modo `remove` retira os arquivos gerenciados que ainda correspondem ao conteúdo previsto.
6. Desmonte a partição, remonte em leitura e compare os módulos instalados com a revisão de origem. Desmonte novamente antes de iniciar a VM.

Ao atualizar `repair.py`, revise a alteração, compare o hash com `REPAIR_HASH` no orquestrador e teste os dois componentes juntos. Alterar só um deles deve impedir o reparo. Para desfazer somente a entrada automática, remova o bloco identificado no perfil depois de comparar com a cópia original. Não substitua edições posteriores do usuário. Retire `.hushlogin` apenas se foi criado para esta instalação.

### O que mudou na etapa 20

| Intervalo da imagem | Posição absoluta em bytes | Comprimento |
|---|---:|---:|
| initramfs | 1.419.730.944 | 114.076.087 |
| md5sum.txt | 1.545.981.952 | 78.531 |
| sha256sum.txt | 2.021.175.296 | 107.235 |

O caminho de manutenção específico segue `backup` → `install` → `verify`. O backup histórico da etapa 20 em `work/kingston-loading-backup` inclui MBR, EFI e as três áreas originais. O modo `restore` exige uma instalação completa reconhecida e o backup íntegro. Uma gravação parcial requer análise separada. Os deslocamentos da tabela são evidência de uma revisão específica e não devem ser usados manualmente em outra unidade.

A EFI do Kingston já diferia da ISO em seis setores **antes** desta intervenção. A comparação da EFI física antes e depois da instalação confirmou o mesmo SHA-256. A contagem de setores escritos da partição 3 permaneceu em 2.056. Não houve cálculo de hash de todos os dados pessoais persistentes. Consulte [procedimento, hashes e limites da verificação](audit/v1/20-loading-kingston.md).

### Boot direto da etapa 24

O [segundo gerador](scripts/console/direct.py) usa a ISO intermediária, ajusta três arquivos de configuração na cópia e atualiza as linhas correspondentes nos manifestos. Requer `grub-script-check`. A mídia da etapa 21 usa `--from-stage21` nos dois migradores. Confira [pré-requisitos, hashes, backup e retorno](audit/v1/24-direct.md) antes de qualquer alteração. O carregador do computador de preparação fica fora desse processo.

### Histórico da etapa 21

Para uma unidade com o carregamento da etapa 20, a opção `--from-stage20` escolhe a ISO anterior como origem e separa o backup em `work/lazarus-backup`. Sem a opção, a ferramenta espera a imagem base original e usa `work/lazarus-base-backup`. Confira a revisão antes de escolher. O [migrador do console](scripts/console/migrate.py) atende à transição da etapa 20 e exige os arquivos anteriores conhecidos. Consulte a [sequência de instalação e retorno](audit/v1/21-lazarus.md).

A CLI continua disponível como `rescue-os`. O nome do pacote Python, o rótulo da persistência e os diretórios técnicos permanecem compatíveis. As capturas anteriores documentam a interface de cada revisão.

## 14 Validação em máquina virtual

### Escolha o ensaio pela pergunta

| Pergunta | Ensaio | O que ele não cobre |
|---|---|---|
| O kernel e a CLI da ISO iniciam? | [qemu-smoke.py](scripts/qemu-smoke.py) | Arquivos de uma persistência de usuário já preparada |
| Um marcador sobrevive a dois boots? | [qemu-persistence-test.py](scripts/qemu-persistence-test.py) | Escrita física no Kingston |
| O pendrive real inicia com a interface instalada? | [kingston-vm.py](scripts/kingston-vm.py) | Firmware de todas as máquinas físicas |
| O Codex dentro do Live consegue autenticar? | [live-login-vm.py](scripts/live-login-vm.py) | Autorização de um reparo em máquina de cliente |
| O reparo volta ao estado original quando a função falha? | [Laboratório USB](scripts/usb-lab/) e [etapa 14](audit/v1/14-teclado.md) | Avaliação de eficácia com participantes independentes |

### Imagem e persistência descartável

Execute uma VM por vez. Use uma área de trabalho sem resultados anteriores que precisem ser preservados. O primeiro comando usa o caminho padrão da ISO. O segundo seleciona UEFI. O terceiro conduz o teste separado de persistência.

```bash
mkdir -p work/qemu-smoke
python3 scripts/qemu-smoke.py
RESCUE_QEMU_UEFI=1 RESCUE_QEMU_SCREEN=work/qemu-smoke/uefi.ppm python3 scripts/qemu-smoke.py
python3 scripts/qemu-persistence-test.py
```

O teste de persistência usa disco virtual GPT/ext4, cria um marcador no primeiro boot, confere sua presença no segundo e verifica a estrutura com ferramentas externas. A mídia de referência usa tabela híbrida. Os dois testes respondem a perguntas diferentes.

### Boot diretamente pelo Kingston

Com o serial conferido na cópia privada, partições desmontadas e acesso a KVM, o ensaio abaixo usa o modo de captura do console e nenhuma placa de rede no convidado.

```bash
mkdir -p work
RESCUE_UEFI_ONLY=1 RESCUE_CONSOLE_TEST=1 systemd-run --user --scope -p CPUQuota=50% nice -n 15 /usr/bin/python3 -u scripts/kingston-vm.py
```

A versão publicada solicita o descritor por UDisks2. Na etapa 20, a abertura para leitura ocorreu antes de abandonar privilégios e o QEMU executou como usuário comum. O controlador conferiu o dispositivo, o modo de abertura e a assinatura. O caminho de dados foi **Kingston → descritor de leitura → base raw somente leitura → QCOW2 descartável → USB xHCI do convidado**. Nenhum disco interno do computador foi fornecido ao convidado.

O ensaio usou uma vCPU, 2 GiB de RAM e OVMF. O controlador envia Enter, coleta mudanças de tela por 100 segundos, digita `menu`, captura o resultado e pede desligamento por ACPI. Os nomes numéricos dos quadros em `work/console-*/` representam milissegundos desde a seleção. Verifique também `work/chat-uefi-console-tools.png`. Um processo que terminou sem erro não comprova o conteúdo das telas.

**Critérios de aceitação** — imagem de carregamento legível, progresso até montagem, prompt sem comando manual, abertura das ferramentas, identificação de UEFI e persistência, ausência de escritas físicas durante a VM e remoção da camada descartável. Não reutilize esse roteiro de capturas durante a autenticação.

### Como distinguir BIOS Legacy e UEFI

Use o [roteiro da etapa 22](audit/v1/22-firmware.md). Combine `RESCUE_FIRMWARE_TEST=1` e `RESCUE_CONSOLE_TEST=1` com somente um seletor por processo, `RESCUE_BIOS_ONLY=1` ou `RESCUE_UEFI_ONLY=1`. A coleta separa as capturas em pastas próprias e acrescenta o diagnóstico da opção 1. O firmware é reconhecido no convidado, além de ser configurado no QEMU. Acrescente `RESCUE_SECURE_BOOT=1 RESCUE_BRAND_TEST=1` ao ensaio UEFI para ler as variáveis EFI e conferir a interface. O modo firmware atual não envia Enter durante o boot.

| Legacy com SeaBIOS | UEFI com OVMF |
|---|---|
| [![Convidado com BIOS](audit/v1/evidence/direct-bios-console-tools.png)](audit/v1/evidence/direct-bios-local-diagnosis.png) | [![Convidado com UEFI](audit/v1/evidence/direct-uefi-console-tools.png)](audit/v1/evidence/direct-uefi-local-diagnosis.png) |

Clique na imagem de cada menu para abrir o diagnóstico do mesmo boot. A entrada do USB no firmware depende da máquina. Um computador exclusivamente UEFI pode não oferecer modo Legacy.

### Login e recuperação são experimentos separados

O teste online usou NAT, 2.560 MiB de RAM e um visualizador com socket Unix privado. O observador exportou eventos autorizados. Consulte os [pré-requisitos e sinais de sucesso](audit/v1/15-login-live.md) antes de usar o roteiro. O [extrato sanitizado](audit/v1/evidence/live-login.txt) preserva as etapas sem publicar a sessão.

No laboratório de recuperação, o controlador verificou os identificadores de montagem de `/`, `/etc` e `/etc/hosts`. O objetivo era evitar que uma cópia de `/etc` em outro sistema de arquivos mascarasse a falha do OverlayFS. O ensaio incluiu aplicação autorizada pelo simulador, desfazer por checkpoint e uma segunda execução com falha induzida de resolução. O controlador comparou os bytes restaurados e a auditoria.

[![Console do laboratório de reparo](audit/v1/evidence/usb-repair-results.png)](audit/v1/14-teclado.md)

Na etapa 14 o modelo estava no hospedeiro, a autorização era simulada e algumas decisões foram reutilizadas. A etapa 15 demonstrou a conversa dentro do Live. A etapa 20 demonstrou o boot da nova revisão. Essas três evidências não formam uma única tentativa online de reparo de ponta a ponta.

## 15 Diagnóstico de falhas

| Sintoma | Primeira conferência | Próxima decisão |
|---|---|---|
| USB não aparece no seletor | Compare porta, enumeração e modo do firmware. | Teste a leitura e a identidade em outro ambiente autorizado antes de pensar em regravação. |
| GRUB aparece e a tela escurece | Observe se a máquina chega ao primeiro quadro do initramfs. | A arte não cobre o carregamento do kernel. Se o boot travar, registre a última mensagem e a entrada selecionada. |
| Sistema chega a `user@debian` | Confirme tty1, montagem persistente e presença de `~/.rescue-menu.py`. | Teste `rescue-menu` se o perfil foi carregado, ou `python3 "$HOME/.rescue-menu.py"` como usuário do Live. |
| Menu aparece sem chat | Confira `~/.rescue/bin/codex`, módulos Python e `/dev/shm`. | Use as ferramentas locais até recuperar o componente ausente. |
| Teclado não corresponde às teclas | Digite `teclado` ou use a opção `6`. | Confira tty1, `ckbcomp`, `loadkeys` e a preferência salva. |
| A escolha de teclado some | Verifique o rótulo e `persistence.conf`. | Em uma VM descartável, perder mudanças ao remover o overlay é esperado. |
| QR não é reconhecido | Use `qr`, amplie a área útil e evite recortes. | Acesse a URL oficial manualmente e só depois gere o código. |
| Login não termina | Verifique enlace, rota, resolução, horário e acesso TLS. | Diferencie falha de autenticação, rede e limite da conta. Continue em `/local`. |
| Sonda de temperatura indisponível | Confira se o kernel expôs uma zona `x86_pkg_temp`. | Registre “indisponível”. Não atribua temperatura zero. |
| Sem investigação para retomar | Confira se houve interrupção recuperável na mesma conversa. | Reenvie o relato após expiração, encerramento ou troca de sessão. |
| Proposta sumiu | Confira o tempo e se outra entrada foi enviada. | Colete evidências novas. Não reutilize um código antigo. |
| Alvo offline não reconhecido | Confira montagem, origem, raiz, `etc/os-release` e dispositivo de `etc`. | Corrija a identificação do alvo antes de reabrir o plano. |
| Arquivo recusado | Inspecione link, permissões, atributos, tamanho e ID de montagem. | Identifique quem administra a configuração. Não enfraqueça as regras do executor. |
| Executor divergente do manifesto | Compare `sha256sum src/rescue_os/repair.py` com a revisão aprovada. | Restaure um par revisado de executor e orquestrador. |
| Validação funcional falhou | Procure `rolled_back`, `failed` e o ID do checkpoint. | Confirme os bytes atuais. Em conflito, preserve as duas versões e interrompa a escrita. |
| Log ausente ou vazio | Confira usuário, espaço, permissão e `RESCUE_OS_AUDIT`. | Valide o arquivo efetivamente usado e conte os eventos antes de encerrar. |
| Imagem rejeitada pelo carregamento | Compare o SHA-256 com a tabela da seção 12. | Recupere a entrada exata ou reprojete e teste o novo layout em laboratório. |

### Encerramento do atendimento

1. Registre o sintoma inicial, o alvo, as observações, as ações aprovadas e recusadas e a prova funcional. Diferencie hipótese de causa confirmada.
2. Anote os checkpoints que ainda podem ser necessários. Mantenha as cópias privadas sob controle do responsável pelo atendimento.
3. Saia do chat. Encerre os programas que usam os volumes montados e desmonte os alvos de recuperação de forma limpa.
4. Desligue o Live antes de retirar a mídia. Se o alvo era offline, agende ou execute com autorização a prova no sistema instalado.
5. Para publicar evidências, use cópias sanitizadas. Confira imagens, metadados, caminhos, seriais, nomes, endereços e conteúdo de terminal. Não publique o cofre de checkpoints.

## 16 Pesquisa, histórico e referências

**Título de trabalho do TCC** — Desenvolvimento de um ambiente computacional portátil para diagnóstico e recuperação automatizada de sistemas utilizando agentes de inteligência artificial.

**Pergunta de pesquisa** — Em que medida agentes de IA integrados ao ambiente portátil podem reduzir o tempo de diagnóstico, a intervenção humana e os erros de manutenção?

A contribuição a avaliar inclui a integração do Live, coleta de evidências, planejamento iterativo, separação entre proposta e execução, autorização, verificação e recuperação. A V1 demonstra viabilidade técnica em cenários delimitados. A comparação experimental e a revisão bibliográfica continuam necessárias para discutir eficácia e originalidade.

### Desenho do experimento

| Condição | Quem decide o próximo passo | Controles comuns |
|---|---|---|
| Manual | Operador | Mesmo estado inicial, permissões, catálogo de ações e prova final |
| Script | Regras determinísticas | Mesmos recursos e critérios de parada |
| Agente | Modelo escolhe sondas e eventualmente propõe ação | Mesma exigência de autorização e verificação independente |

A unidade de análise é uma tentativa a partir de um snapshot limpo. Mantenha a causa real separada do relato, sorteie a ordem, balanceie a experiência dos participantes e separe cenários de desenvolvimento dos de avaliação. Registre versão do sistema, commit, imagem, firmware, CPU, memória, modelo, configuração, orçamento de tokens e condições de rede. Repetições com resposta em cache não contam como novas decisões independentes do modelo.

| Indicador | Como registrar |
|---|---|
| Tempo de diagnóstico | Do início do sintoma à primeira identificação correta. Marque se não foi alcançada. |
| Tempo de recuperação e MTTR | Até o verificador confirmar a função. Informe população, dispersão e falhas além da média dos casos recuperados. |
| Sucesso | Tentativas validadas divididas por todas as iniciadas, inclusive timeouts. |
| Intervenção e erro | Ajuda, autorizações, diagnósticos incorretos e ações indevidas propostas, bloqueadas ou executadas. |
| Recuperabilidade | Restauração dos dados e retorno funcional verificados separadamente. |
| Recursos | CPU, pico de RAM, tokens, custo, duração e origem da medição. Valores indisponíveis ficam identificados. |

Os cenários propostos incluem falhas de boot Linux, GRUB e UEFI, sistemas de arquivos, DNS, rede, configuração e falhas simultâneas. Windows é uma expansão. Injetar falha de carregador em VM não implica que a V1 já automatize sua correção. Veja o [protocolo experimental](docs/experiments/protocol.md).

### Trilha das etapas de validação

| Etapas | O que consultar |
|---|---|
| 01–04 | [Origem](audit/v1/01-origem-e-integridade.md) · [Identidade do USB](audit/v1/02-preflight-host.md) · [Imagem](audit/v1/03-build-v1.md) · [Primeira validação](audit/v1/04-validacao.md) |
| 05–08 | [Reconstrução virtual](audit/v1/05-boot-usb-virtual.md) · [USB físico](audit/v1/06-kingston-real.md) · [Perfil](audit/v1/07-menu.md) · [Chat offline](audit/v1/08-chat.md) |
| 09–12 | [Reparos](audit/v1/09-autonomia.md) · [Planejamento](audit/v1/10-planejamento.md) · [Propostas](audit/v1/11-propostas.md) · [Falha reproduzida](audit/v1/12-laboratorio-usb.md) |
| 13–16 | [OverlayFS](audit/v1/13-kingston-overlay.md) · [Teclado e reversão](audit/v1/14-teclado.md) · [Login no convidado](audit/v1/15-login-live.md) · [QR](audit/v1/16-login-qr.md) |
| 17–20 | [Leitura no console](audit/v1/17-qr-kingston.md) · [Entrada automática](audit/v1/18-console.md) · [Carregamento](audit/v1/19-loading.md) · [Instalação e prova no Kingston](audit/v1/20-loading-kingston.md) |
| 21 | [Lazarus OS no GitHub, initramfs, console e Kingston](audit/v1/21-lazarus.md) |
| 22 | [BIOS Legacy e UEFI pelo Kingston físico, com diagnóstico e verificação de escrita](audit/v1/22-firmware.md) |
| 23 | [Secure Boot no Live](audit/v1/23-secure-boot.md) |
| 24 | [Fênix e boot direto nos dois firmwares](audit/v1/24-direct.md) |

### Onde continuar no repositório

[Instalação do ambiente](docs/installation.md) · [Requisitos](docs/requirements.md) · [Arquitetura](docs/architecture.md) · [Decisões](docs/decisions/) · [Diário de desenvolvimento](docs/development-log/) · [Mudanças](CHANGELOG.md) · [Próximas etapas](ROADMAP.md) · [Segurança](SECURITY.md)

[Voltar ao sumário](#sumário)

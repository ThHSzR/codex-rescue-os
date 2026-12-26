![Codex Rescue OS — ambiente portátil de diagnóstico e recuperação](docs/assets/rescue.svg)

<p align="center">
  <a href="docs/galeria.md"><b>Ver o console</b></a> ·
  <a href="docs/v1.md">Guia da V1</a> ·
  <a href="docs/architecture.md">Arquitetura</a> ·
  <a href="audit/v1/README.md">Auditoria</a> ·
  <a href="docs/experiments/protocol.md">Pesquisa</a> ·
  <a href="SECURITY.md">Segurança</a>
</p>

# Codex Rescue OS

Um pendrive para investigar falhas mesmo quando o Linux instalado não inicia. O Debian Live abre um console em português, com diagnóstico local sem internet e investigação assistida pelo Codex após login. O operador revisa cada proposta antes de autorizar qualquer reparo.

**V1 experimental** · Debian Live 13.8 amd64 · Kingston de 16 GB · BIOS e UEFI em QEMU/KVM · Teclado ABNT2

> [!IMPORTANT]
> O repositório contém código, configuração, testes e evidências. A ISO e a sessão autenticada ficam fora do Git. A imagem base oferece a CLI. O chat e o menu do Kingston dependem também da camada persistente preparada no laboratório.

## Por onde começar

| Quero… | Caminho |
|---|---|
| Usar o Kingston preparado | [Primeira sessão](#primeira-sessão) e [guia do operador](docs/v1.md) |
| Explorar sem conectar um pendrive | [Testes locais](#testes-locais) e [inventário no Ubuntu](docs/installation.md) |
| Entender como a IA propõe e o sistema executa | [Arquitetura e limites de confiança](docs/architecture.md) |
| Reproduzir um ensaio | [Laboratório QEMU](audit/v1/13-kingston-overlay.md) e [resultado da repetição](audit/v1/14-teclado.md) |
| Avaliar a proposta de TCC | [Protocolo experimental](docs/experiments/protocol.md), [requisitos](docs/requirements.md) e [próximas etapas](ROADMAP.md) |

## Primeira sessão

1. Inicie a máquina pelo USB preparado. No console local do Live, o chat abre automaticamente. Confira o layout indicado no cabeçalho.
2. Digite `teclado` para trocar o mapa ou `menu` para abrir as ferramentas. Esses atalhos funcionam mesmo quando a barra está em outra tecla.
3. Use `/local` para começar sem IA. Para investigar com o Codex, confira o que será compartilhado, use `/login` e descreva o sintoma. Identifique se ele afeta o Live ou o Linux instalado.
4. Leia as sondas e a hipótese. Se houver uma proposta, `/aplicar` abre a revisão e `/cancelar` descarta a oferta. **Confira o alvo, a linha e os hashes antes de digitar o código.** Enter sem código cancela.
5. Guarde o identificador do checkpoint. Confira a validação e teste novamente o aplicativo afetado.

[![Console da V1 no boot UEFI pelo Kingston, com atalhos e indicador ABNT2](audit/v1/evidence/ui-console.png)](docs/galeria.md)

*Captura do Kingston físico em QEMU/KVM. [Abrir a galeria com o menu, o seletor de teclado e os registros de recuperação.](docs/galeria.md)*

### Login direto no Live

O [ensaio online da etapa 15](audit/v1/15-login-live.md) confirmou uma conversa pelo executável do próprio Kingston. A VM usou rede NAT, o operador autorizou a conta no navegador e o chat investigou uma pergunta sobre memória. O [registro técnico](audit/v1/evidence/live-login.txt) confirma execução, seleção e observação de uma sonda, hipótese e conclusão. O computador hospedeiro não forneceu a sessão do Codex.

[![QR para abrir a página oficial de autorização](docs/assets/codex-device.png)](https://auth.openai.com/codex/device)

**No celular** — escaneie o QR ou abra [auth.openai.com/codex/device](https://auth.openai.com/codex/device). O QR contém apenas a URL. Na revisão com suporte a QR, digite `qr` no Live para ver a prévia.

Para usar, digite `/login`, escaneie o QR e pressione Enter no Live. Digite o código temporário no site oficial pelo celular. Aguarde a confirmação e faça a pergunta no próprio Live. Não compartilhe códigos ou capturas de autenticação. Use `/sair` para encerrar o chat.

## O que o sistema consegue reparar

| Situação | Ação disponível | Como conferir |
|---|---|---|
| Entrada de `localhost` ausente | Acrescentar `127.0.0.1 localhost` a um arquivo elegível | Reler o arquivo e, no Live, conferir retorno IPv4 de loopback |
| Nenhuma diretiva de DNS | Acrescentar um servidor informado pelo operador | Reler a diretiva e, no Live, consultar `chatgpt.com` via NSS |
| Arquivo gerenciado, alvo ambíguo ou mudança após a proposta | Interromper a ação | Rever a montagem e coletar novas evidências |
| Falha após a escrita | Tentar restaurar os bytes anteriores, desde que o conteúdo ainda corresponda à escrita | Conferir o arquivo restaurado e o resultado na auditoria |

O Linux offline precisa estar montado pelo operador em `/mnt/rescue-target`. A verificação nesse alvo é estática. Teste o serviço após iniciar o sistema instalado. O catálogo não inclui reparos de partições, firmware ou carregadores de inicialização.

<details>
<summary><b>Referência de comandos do console</b></summary>

| Comando | Uso |
|---|---|
| `menu` · `teclado` | Abrir ferramentas ou escolher entre ABNT2, US, US Internacional e Portugal |
| `/local` · `/dados` | Executar regras locais ou consultar o resumo técnico |
| `/login` · `/sondas` | Conectar o provedor ou ver as medições disponíveis |
| `/retomar` | Reutilizar um caso online interrompido dentro da janela de cinco minutos |
| `/aplicar` · `/cancelar` | Revisar ou descartar a última proposta |
| `/reparar` | Consultar a sintaxe das operações manuais |
| `/desfazer live localhost ID` | Exemplo de restauração com o alvo, a ação e o ID originais |
| `/sair` | Encerrar a conversa e voltar às ferramentas |

A oferta expira em cinco minutos e é consumida pela próxima interação. O código de autorização vale por 120 segundos. [Detalhes do executor](audit/v1/11-propostas.md).

</details>

## Um reparo acompanhado do início ao fim

No ensaio de `localhost`, o convidado iniciou pelo **Kingston físico em modo somente leitura**. O QEMU direcionou as escritas a uma camada temporária. O controlador confirmou que `/etc/hosts`, `/etc` e `/` pertenciam à mesma montagem, antes e depois do teste.

| Etapa | Evidência observada |
|---|---|
| Investigar | O Codex no host pediu a sonda `resolver` e propôs `live_localhost` |
| Aplicar e desfazer | O operador simulado autorizou a ação. O teste conferiu arquivo e resolução, depois comparou os bytes restaurados pelo checkpoint |
| Provocar uma falha | A segunda rodada reutilizou as decisões e induziu falha na resolução de nomes |
| Confirmar a reversão | O controlador verificou a auditoria, os módulos e o SHA-256 do conteúdo original |

[Extrato serial](audit/v1/evidence/ui-overlay-live.txt) · [Relatório do ensaio](audit/v1/14-teclado.md) · [Histórico do falso positivo em OverlayFS](audit/v1/12-laboratorio-usb.md)

Nesse ensaio de reparo da etapa 14, o login no convidado e a aprovação humana foram simulados. A etapa 15 validou o login separadamente. O teste demonstra o comportamento do fluxo nesse cenário. A comparação de tempo, erros e intervenções entre métodos ainda depende da coleta experimental.

## Testes locais

Na raiz do clone, em Linux com Python 3.11+, Bash e Make, execute sem sudo.

```sh
make test
PYTHONPATH=src python3 -m rescue_os.cli diagnose
PYTHONPATH=src python3 -m rescue_os.cli audit "$HOME/.local/state/rescue-os/audit.jsonl"
```

O diagnóstico grava em `~/.local/state/rescue-os/audit.jsonl` por padrão. Se definir `RESCUE_OS_AUDIT`, valide o arquivo indicado por essa variável. Mantenha registros brutos fora do Git. Para inventariar USB, execute `make audit` antes e depois de conectar o dispositivo. Compare os resultados localmente. O teste separado `bash scripts/test-overlay.sh` exige suporte a namespaces de usuário e montagem.

| Verificação | Registro |
|---|---|
| 48 testes Python da etapa 14 | [Saída detalhada](audit/v1/evidence/keyboard-tests.txt) |
| Boot UEFI e BIOS pelo dispositivo físico em VM | [Procedimento, limitações e marcador de persistência](audit/v1/06-kingston-real.md) |
| Integridade do conjunto de evidências | [Manifesto SHA-256](audit/v1/SHA256SUMS) |

## Projeto de pesquisa

**Em que medida um agente de IA integrado a um ambiente portátil pode reduzir o tempo de diagnóstico, as intervenções humanas e os erros de manutenção?** A contribuição em avaliação reúne o ambiente Live, o planejamento por sondas, a autorização local, a verificação independente e a recuperação por checkpoint.

O [protocolo](docs/experiments/protocol.md) distingue o desenvolvimento da avaliação. O [diário técnico](docs/development-log/) registra decisões e tentativas. Para rastrear uma afirmação até a evidência original, comece pelo [índice da auditoria V1](audit/v1/README.md).

> [!WARNING]
> A publicação substitui o serial por `SERIAL_LOCAL`. Não execute scripts de instalação com um alvo presumido. Mantenha backup externo e confira modelo, capacidade, transporte e identidade estável. Leia [Segurança](SECURITY.md) antes de operar em equipamentos reais.

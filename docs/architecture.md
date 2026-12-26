[Início](../README.md) · [Guia da V1](v1.md) · [Segurança](../SECURITY.md)

# Arquitetura da V1

O sistema separa a coleta de evidências, a decisão do agente e a autorização de escrita. Um relato pode terminar em hipótese, resultado inconclusivo ou proposta de reparo. O operador pode encerrar a investigação em qualquer etapa.

```mermaid
flowchart TD
    A["Debian Live · tty1"] --> B["Chat e ferramentas"]
    B --> C{"Modo de investigação"}
    C -->|Offline| D["Regras e sondas locais"]
    C -->|Com login| E["Codex seleciona uma sonda"]
    E --> F["Coleta local com argumentos fixos"]
    F -->|Resultado resumido| E
    E --> G["Hipótese ou caso inconclusivo"]
    D --> H["Revisão pelo operador"]
    G -->|Proposta elegível| H
    H -->|Cancelar| Z["Sem alteração do alvo"]
    H -->|Aprovar código| I["Conferir alvo e criar checkpoint"]
    I --> J["Troca atômica e validação"]
    J -->|Sucesso| K["Registrar verificação"]
    J -->|Falha| L{"Conteúdo ainda é o gravado?"}
    L -->|Sim| M["Restaurar e conferir bytes"]
    L -->|Não| N["Preservar conflito e indicar checkpoint"]
```

## Camadas de execução

| Camada | Responsabilidade | Implementação |
|---|---|---|
| Imagem | Base Debian Live e módulo da CLI em SquashFS | [Construtor](../scripts/build-local-live-iso.sh) |
| Persistência | Volume ext4 `RESCUE-PERSIST` e perfil que chama o menu no tty1 | [Instalação do menu](../scripts/install-menu.sh) e [perfil](../scripts/menu-login.sh) |
| Interface | Desenhos ASCII, teclado, diagnóstico local e ferramentas | [Menu](../src/rescue_os/menu.py) e [console](../src/rescue_os/console_ui.py) |
| Coleta | Inventário e medições permitidas | [Núcleo](../src/rescue_os/core.py) e [investigação](../src/rescue_os/investigation.py) |
| Planejamento | Permitir apenas sondas e reparos do catálogo apoiados por evidências | [Planejador](../src/rescue_os/planner.py) |
| Orquestração | Gerenciar conversa, provedor, validade da proposta e auditoria | [Orquestrador](../src/rescue_os/orchestrator.py) |
| Execução | Conferir a autorização, preservar o original, escrever e verificar | [Auxiliar de reparo](../src/rescue_os/repair.py) |

## Limites da automação

**Decisão.** O modelo recebe resultados resumidos e seleciona identificadores de um catálogo. Cada caso admite até cinco sondas distintas e uma síntese. O planejador rejeita identificadores indevidos e propostas sem referência compatível. Uma referência válida ainda pode sustentar uma hipótese errada.

**Permissão.** O chat roda sem root. A proposta é vinculada ao arquivo observado por dispositivo, inode e SHA-256. O auxiliar verifica se o alvo mudou. No Live o operador precisa confirmar em terminal e o auxiliar usa sudo. O usuário local com sudo e a integridade da mídia fazem parte da base de confiança. O hash embutido detecta divergências entre versões e não autentica a mídia.

**Montagens.** O OverlayFS pode apresentar dispositivos diferentes para o arquivo e seu diretório. A V1 compara os identificadores de montagem informados pelo kernel em `/proc/self/fdinfo`. Assim distingue a transição entre camadas de uma montagem individual de arquivo. Veja o [teste isolado](../scripts/test-overlay.sh) e o [ensaio pelo Kingston](../audit/v1/14-teclado.md).

**Recuperação.** O auxiliar salva o original e metadados em `/var/lib/rescue-checkpoints`, faz a troca atômica e relê o conteúdo. No Live, consulta também a resolução IPv4. No Linux offline, só é possível validar o arquivo. Uma alteração concorrente impede a restauração automática por cima do conteúdo divergente.

## Onde ficam os dados

| Dado | Local ou destino | Cuidado |
|---|---|---|
| Relato, histórico e observações | Provedor quando o modo online é usado | Excluir credenciais e dados identificáveis antes de enviar |
| Login do chat | Diretório temporário em `/dev/shm` | Encerrar a sessão ao terminar |
| Eventos JSONL | `~/.local/state/rescue-os/audit.jsonl` | Guardar separadamente dos dados em recuperação |
| Checkpoints | `/var/lib/rescue-checkpoints` no Live | Proteger os arquivos e manter backup externo |
| Layout escolhido | `~/.config/rescue-os/keyboard` | Retenção condicionada à persistência |

A V1 usa persistência de raiz em união. Não presuma que somente preferências e checkpoints sobrevivam ao desligamento. No ensaio QEMU o disco temporário capturou as escritas da VM. Em uma partida direta no hardware, a camada persistente pode receber alterações reais.

## Evolução

O [ADR inicial](decisions/001.md) registra as metas de projeto. A implementação atual usa o Codex CLI. Outros provedores, gerenciamento remoto e integração MCP ainda precisam de implementação ou validação específica. Consulte o [roteiro](../ROADMAP.md).

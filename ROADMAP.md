[Início](README.md) · [Requisitos](docs/requirements.md) · [Diário](docs/development-log/)

# Roteiro do Lazarus OS

A bancada deve substituir o WinPE com ferramentas executadas no Lazarus OS. O Windows instalado é um possível alvo de recuperação offline.

## V1 · Demonstrado em laboratório

- [x] Construir uma [imagem Debian Live personalizada](audit/v1/03-build-v1.md) a partir da base oficial.
- [x] Iniciar pelo [Kingston físico em QEMU/KVM](audit/v1/06-kingston-real.md) em BIOS e UEFI e observar um marcador entre sessões com overlay compartilhado.
- [x] Abrir o [console com ABNT2](audit/v1/14-teclado.md) e oferecer [diagnóstico offline](audit/v1/08-chat.md).
- [x] Investigar por [sondas iterativas](audit/v1/10-planejamento.md) e conferir [propostas vinculadas a evidências](audit/v1/11-propostas.md).
- [x] Demonstrar reparo de localhost, desfazer e reversão automática no [OverlayFS original do convidado](audit/v1/evidence/ui-overlay-live.txt).

- [x] Autenticar e concluir uma [consulta pelo próprio Live](audit/v1/15-login-live.md) com rede NAT.

- [x] Exercitar a bancada pelo Kingston e testar a [recuperação da GPT em cópias](audit/v1/27-laboratorio.md).

- [x] Verificar a execução do [carregador EFI restaurado](audit/v1/28-boot.md) em OVMF isolado.

## Próxima validação

| Prioridade | Trabalho | Como encerrar |
|---|---|---|
| 1 | Partida direta em hardware | Registrar firmware, chegada ao chat, layout físico e retenção da preferência após reinício |
| 2 | Persistência e modo limpo | Comparar marcadores e arquivos sensíveis antes e depois de cada modo |
| 3 | Fim da sessão online | Verificar descarte após saída, interrupção e reinício sem credenciais remanescentes |
| 4 | Reparos em distribuição Linux completa após [ensaio com initramfs sintético](audit/v1/29-triagem.md) | Reiniciar o alvo, verificar o serviço e comparar hashes de controle |
| 5 | Acesso remoto | Testar SSH por chave em rede isolada, recusa de senha, queda e reconexão |
| 6 | Desempenho | Medir duas portas USB, RAM em repouso e tempo de partida com o [mesmo protocolo](docs/decisions/001.md) |

## Avaliação acadêmica

Congelar uma revisão, reservar casos inéditos e aplicar o [protocolo comparativo](docs/experiments/protocol.md). Relatar também falhas, interrupções e resultados inconclusivos.

## Extensões em estudo

Outros provedores, MCP, interface gráfica, diagnóstico ampliado de Windows, PXE/iPXE, KVM sobre IP e gestão de múltiplas máquinas permanecem fora do conjunto demonstrado na V1.

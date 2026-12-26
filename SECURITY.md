# Segurança operacional

A auditoria não monta volumes nem escreve em dispositivos. Isso não impede montagem automática pelo sistema hospedeiro. Não há bloqueador de escrita implementado.
Antes de reparos, confirme autorização, modelo, série e capacidade localmente. Mostre o plano, valide backup externo e obtenha aprovação antes de modificar discos ou firmware. Pare se a identidade do alvo mudar.
Mantenha chaves, tokens, dados de clientes e inventários brutos fora do Git e da imagem. Use dados sintéticos nos testes.

## Controles e limites da V1

- A CLI de inventário bloqueia escrita em dispositivo de bloco. Os scripts de instalação têm outra finalidade e podem destruir dados. Não os execute como parte do inventário.
- A aprovação do operador vale para uma ação e um alvo. O modelo não recebe um shell administrativo. O usuário do Live com sudo continua sendo uma entidade confiável.
- O login é temporário. Relatos, histórico e medições podem sair da máquina no modo online. Um servidor DNS escolhido pelo operador pode observar consultas.
- O checkpoint protege o arquivo tratado. Queda de energia, alteração concorrente e comprometimento do Live exigem análise separada. Se o conteúdo divergir, preserve o checkpoint e não force a restauração.
- Não envie backups, JSONL bruto, códigos de login, seriais, tokens ou conteúdo de arquivos de clientes para issues, commits ou capturas públicas.

[Arquitetura e fluxo de dados](docs/architecture.md) · [Operação e reversão](docs/v1.md)

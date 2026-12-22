# Segurança operacional

A auditoria não monta volumes nem escreve em dispositivos. Isso não impede montagem automática pelo sistema hospedeiro. Não há bloqueador de escrita implementado.
Para reparos futuros, confirme autorização, modelo, série e capacidade localmente. Mostre o plano, valide backup externo e obtenha aprovação antes de modificar discos ou firmware. Pare se a identidade do alvo mudar.
Mantenha chaves, tokens, dados de clientes e inventários brutos fora do Git e da imagem. Use dados sintéticos nos testes.

# Requisitos e critérios de aceitação

| ID | Requisito | Como avaliar | Estado |
|---|---|---|---|
| R01 | Consultar discos e USB sem sudo | Comparar duas coletas e conferir se o disco removível aparece | Testado com simulação |
| R02 | Interromper a coleta em falha de lsblk | Simular retorno não zero e verificar a saída do processo | Testado com simulação |
| R03 | Iniciar sem sistema instalado | Inicializar o ISO em QEMU com firmware UEFI e sem disco interno | [Verificado em QEMU](../audit/v1/06-kingston-real.md) |
| R04 | Preservar os discos do computador | Comparar as imagens de teste antes e depois de uma sessão de diagnóstico | Discos internos ausentes na VM. Comparação de integridade ainda pendente |
| R05 | Reter apenas o estado autorizado | Reiniciar com persistência e em modo limpo, comparando arquivos marcadores | [Marcador em overlay compartilhado](../audit/v1/06-kingston-real.md). Modo limpo pendente |
| R06 | Operar localmente sem rede | Fazer inventário com interface de rede desconectada | [Verificado sem rede na VM](../audit/v1/08-chat.md) |
| R07 | Permitir controle remoto | Testar SSH por chave e reconexão após reinício | Planejado |
| R08 | Controlar reparos assistidos por IA | Rejeitar operação sem autorização e validar o estado após reparo aprovado em VM | [Localhost em VM com aprovação simulada](../audit/v1/14-teclado.md). Avaliação humana pendente |

As metas de tamanho, memória e tempo de boot estão no [ADR 001](decisions/001.md). O primeiro alvo é um pendrive de 16 GB. As metas de desempenho ainda precisam de medições controladas em hardware.

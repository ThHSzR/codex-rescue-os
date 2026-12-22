# Requisitos e critérios de aceitação

| ID | Requisito | Como avaliar | Estado |
|---|---|---|---|
| R01 | Consultar discos e USB sem sudo | Comparar duas coletas e conferir se o disco removível aparece | Testado com simulação |
| R02 | Interromper a coleta em falha de lsblk | Simular retorno não zero e verificar a saída do processo | Testado com simulação |
| R03 | Iniciar sem sistema instalado | Inicializar o ISO em QEMU com firmware UEFI e sem disco interno | Planejado |
| R04 | Preservar os discos do computador | Comparar as imagens de teste antes e depois de uma sessão de diagnóstico | Planejado |
| R05 | Reter apenas o estado autorizado | Reiniciar com persistência e em modo limpo, comparando arquivos marcadores | Planejado |
| R06 | Operar localmente sem rede | Fazer inventário com interface de rede desconectada | Planejado |
| R07 | Permitir controle remoto | Testar SSH por chave e reconexão após reinício | Planejado |
| R08 | Controlar reparos assistidos por IA | Rejeitar operação sem autorização e validar o estado após reparo aprovado em VM | Planejado |

As metas de tamanho, memória e tempo de boot estão no [ADR 001](decisions/001.md). O primeiro alvo é um pendrive de 16 GB. A versão USB ainda precisa ser medida.

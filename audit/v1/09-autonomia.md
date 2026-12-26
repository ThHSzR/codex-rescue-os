# Investigação por sintoma e reparo controlado

25/12/2026, America/Sao_Paulo. Hipótese de engenharia: um catálogo fixo permite investigar relatos compostos e testar intervenções sem delegar comandos de sistema ao modelo.

O chat chama investigate antes da análise. Rotas e links condicionam a consulta DNS. O auxiliar recebe ações validadas e exige uma segunda confirmação local vinculada ao plano. O backup é sincronizado e relido antes da troca. Dados dos arquivos e perguntas não entram no JSONL de eventos.

A primeira rodada com umask 0002 gerou fixtures graváveis pelo grupo e a guarda recusou a operação. Os testes passaram com arquivos 0644 e há regressão explícita para 0664. Executamos testes em diretórios temporários sem sudo. Cobertura de DNS e hosts, confirmação incorreta, troca concorrente, backup corrompido, link simbólico, reversão manual, falha de verificação injetada, conteúdo malicioso e sondas condicionais. Ver evidence/repair-tests.txt.

O adaptador ask autenticado no Note recebeu somente dados sintéticos de rede sem links e sem rota, DNS não testado e erros de I/O desconhecidos. A resposta distinguiu indisponibilidade de evidência de ausência de erro e não inferiu relação causal. Não constitui medição de eficácia experimental. O agente não recebeu acesso administrativo.

Instalação com bash scripts/install-menu.sh na persistência e cmp dos módulos investigation.py, repair.py e orchestrator.py. Nenhum reparo em sistemas reais foi autorizado individualmente ou executado. A comprovação funcional de acesso à rede após intervenção permanece fora deste ensaio.

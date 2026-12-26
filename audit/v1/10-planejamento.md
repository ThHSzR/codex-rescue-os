# Planejamento iterativo pelo Codex — 26/12/2026

Hipótese de engenharia: ao receber uma única medição por rodada, o modelo consegue adaptar o próximo pedido aos resultados. O controlador fornece somente nomes de sondas disponíveis, resultados, justificativas breves anteriores, relato e contexto recente. O CLI 0.180.0 recebe um JSON Schema por --output-schema. O controlador revalida o JSON e rejeita argumentos, ações fora do catálogo, referências inventadas e repetições. A interpretação causal continua sendo uma hipótese. A existência da fonte é verificada, mas a relação causal não é demonstrada pelo validador.

## Experimento controlado

Comando no Note autenticado: PYTHONPATH=src python3 -u scripts/planner-lab.py. Entrada sintética com portadora e endereço IPv4, sem rota padrão, resolvedor configurado. A pergunta pede ao menos duas evidências, sem fixar a ordem. As sondas são simuladas. O Codex é real, com o modelo padrão da sessão e sem identificação de versão do modelo capturada. Tokens e custos não medidos. Não há dados de cliente nos cenários.

- Ensaio 1. Codex pediu links, rotas e resolver. A quarta chamada falhou, sem causa determinada. Ver evidence/planner-interrupted.txt. O traceback com caminho local foi omitido. A versão seguinte classifica erros conhecidos sem exibir stderr e permite retomada manual.
- Ensaio 2. Codex pediu links e usou a constatação de portadora e IPv4 para decidir verificar rotas. Identificou a ausência de rota padrão como evidência, manteve gateway e DHCP como hipóteses e deixou DNS em aberto. Ver evidence/planner-codex.txt. A repetição começou uma investigação nova. A retomada propriamente dita foi testada com provedor simulado.
- make test na árvore integrada. Suíte Bash e 26 testes Python, inclusive ramificação por evidência, recusa de comandos, ausência de fonte, expiração, repetição, limite e retomada pelo chat. Ver evidence/planner-tests.txt.

## Instalação

bash scripts/install-menu.sh seguido de cmp na persistência do Kingston. SHA-256 do planner.py 6f29700f98582f0fb76e17aa59b6e710c71b70422f385def8171b09895819850 e do orchestrator.py 8ea4ebfb8d4f583f1af3310f68709ffde2a59446edd43f6fe1cac6a9cde39fdf. Para reverter no mesmo USB com Live desligado, restaure .rescue/orchestrator-before-planner.py sobre .rescue/orchestrator.py no perfil persistente. O planejamento online não autoriza mutações. A execução de reparos continua no fluxo separado da etapa 09.

## Ensaios adicionais

RESCUE_UEFI_ONLY=1 nice -n 15 /usr/bin/python3 scripts/kingston-vm.py terminou com código 0. O processo QEMU abriu o dispositivo físico Kingston em leitura nos descritores 5 e 9, com escrita em QCOW2 temporário. A captura evidence/planner-uefi.png mostra tty1, chat e catálogo de dez sondas após /sondas. A VM sem rede não autenticou o ChatGPT. Não houve boot BIOS nesta revisão nem reinício do Note.

Em outro ensaio, o adaptador online autenticado no Note recebeu a pergunta sobre pressão de memória e aquecimento. O leitor permitiu apenas memoria e temperatura e usou planner.collect de verdade. O modelo escolheu memoria e depois temperatura. Encontrou 6642 MiB disponíveis de 11700 MiB e 55 °C no instante da segunda coleta. Ressalvou amostragem pontual. O prompt do produto pressupõe Live, portanto a resposta não identificou corretamente o contexto do host de teste. A origem foi o Note, com QEMU em execução, sem controle de carga. Não é benchmark nem avaliação de estabilidade. Nenhum reparo foi executado.

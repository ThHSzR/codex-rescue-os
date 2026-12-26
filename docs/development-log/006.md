# 11 — Propostas de reparo com autorização local

Em 26/12/2026 testamos a hipótese de que o Codex consegue escolher um reparo compatível com as sondas e que o executor consegue recusar alterações sem aprovação e recuperar o conteúdo após uma falha.

O planejador restringe a resposta a um catálogo condicionado às observações e às fontes citadas. O chat confere a elegibilidade local e associa a proposta ao arquivo e ao caso. O auxiliar confere o estado antes de solicitar o código, cria checkpoint antes da troca e relê o resultado. O código de saída 4 indica restauração conferida. Divergência externa bloqueia a sobrescrita.

- PASSOU — `PYTHONPATH=src python3 scripts/proposal-lab.py` usou Codex autenticado com um relato dirigido e dados sintéticos. Selecionou linux_offline e propôs linux_localhost. Nenhuma escrita foi oferecida ao modelo. Registro em evidence/proposal-codex.txt.
- PASSOU — `PYTHONPATH=src python3 -m unittest discover -s tests -v` executou 40 testes. Em diretórios descartáveis, o timeout injetado após a gravação restaurou o original. Outro teste preservou uma edição concorrente. Também houve recusa de código incorreto, proposta expirada, alvo divergente e comando injetado. Registro em evidence/proposal-tests.txt.
- PASSOU — `bash scripts/install-menu.sh`, sync e cmp dos módulos planner, orchestrator e repair na persistência do Kingston identificado por by-id. Cópia anterior local em work/pre-proposal. A ISO base permanece inalterada.

O ensaio dirigido não mede acurácia, MTTR nem custo. A aprovação nos testes é simulada. Nenhum reparo em sistema instalado ou no host foi autorizado ou executado. NSS no Live não atesta a recuperação do aplicativo. No alvo offline a verificação é estática.

O teste integrado substitui sudo por um adaptador para diretório temporário e simula a confirmação. Confere os argumentos, a restauração e o evento rolled_back com ID do caso. A primeira execução falhou porque o mock marcava inclusive o arquivo temporário como ponto de montagem. A correção limitou o mock a /run/live/medium e manteve a guarda de produção intacta.

- FALHOU antes de iniciar a VM — `RESCUE_UEFI_ONLY=1 nice -n 15 /usr/bin/python3 -u scripts/kingston-vm.py`. UDisks OpenForBackup expirou em 120 segundos. O boot anterior não comprova esta revisão.
- PASSOU — remontagem da persistência em leitura, cmp dos quatro módulos e cópia para work/readback/rescue_os. Com core e inicializador locais, confirme os caminhos de importação antes de executar `PYTHONPATH=work/readback:src python3 -B -m unittest discover -s tests -p test_proposals.py -v`. Os 14 testes passaram com módulos relidos do USB (evidence/proposal-readback.txt). Pendentes boot atualizado e ensaio online dentro do Live.

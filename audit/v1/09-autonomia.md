# Investigação por sintoma e reparo controlado

25/12/2026, America/Sao_Paulo. Hipótese de engenharia: um catálogo fixo permite investigar relatos compostos e testar intervenções sem delegar comandos de sistema ao modelo.

O chat chama investigate antes da análise. Rotas e links condicionam a consulta DNS. O auxiliar recebe ações validadas e exige uma segunda confirmação local vinculada ao plano. O backup é sincronizado e relido antes da troca. Dados dos arquivos e perguntas não entram no JSONL de eventos.

A primeira rodada com umask 0002 gerou fixtures graváveis pelo grupo e a guarda recusou a operação. Os testes passaram com arquivos 0644 e há regressão explícita para 0664. Executamos testes em diretórios temporários sem sudo. Cobertura de DNS e hosts, confirmação incorreta, troca concorrente, backup corrompido, link simbólico, reversão manual, falha de verificação injetada, conteúdo malicioso e sondas condicionais. Ver evidence/repair-tests.txt.

O adaptador ask autenticado no Note recebeu somente dados sintéticos de rede sem links e sem rota, DNS não testado e erros de I/O desconhecidos. A resposta distinguiu indisponibilidade de evidência de ausência de erro e não inferiu relação causal. Não constitui medição de eficácia experimental. O agente não recebeu acesso administrativo.

Instalação com bash scripts/install-menu.sh na persistência e cmp dos módulos investigation.py, repair.py e orchestrator.py. Nenhum reparo em sistemas reais foi autorizado individualmente ou executado. A comprovação funcional de acesso à rede após intervenção permanece fora deste ensaio.

## Boot UEFI direto e correção posterior

RESCUE_UEFI_ONLY=1 /usr/bin/python3 scripts/kingston-vm.py abriu o Kingston real pelo UDisks em leitura. O processo QEMU tinha os descritores 5 e 9 no dispositivo USB. O guest, com overlay QCOW2 descartável e sem rede, recebeu “sem internet e disco lento”. A análise ativou rede, armazenamento e recursos, detectou falta de rota IPv4 e não tentou DNS externo. O comando /reparar live localhost chegou ao auxiliar, que recusou link ou montagem. Não houve autorização nem escrita de reparo. Capturas em evidence/chat-uefi-investigation.png e evidence/chat-uefi-guard.png.

O ensaio mostrou que a sugestão genérica de reparo era inadequada. A revisão posterior remove sugestões em links, montagens e arquivos já configurados, evita propor DNS sem link e rota e compacta o resumo. Validada por teste de regressão e cmp no Kingston, sem segundo boot. make test passou na árvore integrada com 17 testes Python e testes Bash. A recusa em VM não valida escrita privilegiada. Somente os arquivos do laboratório sofreram alterações de reparo. Não houve boot BIOS desta revisão ou autenticação online no Live.

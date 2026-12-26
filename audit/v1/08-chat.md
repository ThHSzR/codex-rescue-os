# Chat de diagnóstico — 25/12/2026

Hipótese: a coleta da V1 pode fornecer ao Codex evidências limitadas sem entregar um shell ao agente. Integramos o executável estático do Note, o adaptador ask, o diálogo no login e o fallback offline. O hash do executável foi conferido no Kingston. O CLI do host informou autenticação ChatGPT. Nenhum arquivo de login do host foi copiado.

Comandos usados: codex --version, codex login status, bash scripts/install-menu.sh, /usr/bin/python3 scripts/kingston-vm.py e make test. A suíte Bash passou e sete testes Python passaram. O ensaio UEFI mostrou o prompt de chat, /versao e /local. A VM não tem placa de rede e a análise offline reconheceu a ausência de rota IPv4.

Na sessão autenticada do Note, ask recebeu somente a entrada sintética rota_padrao_ipv4=false e a pergunta “Teste sintético. Qual a evidência?”. O Codex distinguiu ausência de rota de ausência de internet e sugeriu consultar ip -4 route show default. A chamada não usou uma chave de API. O primeiro ensaio isolado do CLI reportou gpt-6.3-astra e 6865 tokens. Essa contagem não representa a chamada do adaptador nem uma média. Custo não medido.

Pendências: autenticação real no Live, conversa online iniciada pelo USB, coleta direcionada por hipótese e avaliação experimental controlada. Não há reparos automáticos. Consulte docs/v1.md para o uso.

As capturas evidence/chat-uefi-console.png e evidence/chat-uefi-offline.png mostram o boot direto do Kingston com overlay privado. A primeira sequência parou com status 143 antes da captura BIOS. A causa não foi identificada. O chat funciona em tty1 após o login do Debian, em modo usuário.

O orquestrador envia apenas o resumo das ferramentas pré-definidas e o texto da conversa. Não há interpretação de respostas como comandos. O login usa codex login --device-auth, HOME e CODEX_HOME temporários em memória. A integração não copia cadastro, token ou sessão do host. O hardware exibido pela VM é virtualizado.

A repetição com RESCUE_BIOS_ONLY=1 expirou no OpenForBackup do UDisks após 120 segundos. O teste BIOS de 07-menu.md é anterior ao chat.

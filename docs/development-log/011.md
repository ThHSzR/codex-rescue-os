# 15 — Autenticação direta no Debian Live

26/12/2026. Hipótese — o binário e o orquestrador no Kingston conseguem autenticar e responder a um relato sem usar um processo Codex ou a sessão do computador hospedeiro como provedor.

## O que muda em relação à etapa 14

A etapa 14 substituiu o login por um adaptador e executou o modelo no Note. Este roteiro inicia o menu original do pendrive pelo perfil da máquina virtual. Um volume auxiliar somente leitura inicia um observador e reabre o mesmo menu no tty1. O observador não substitui o provedor, não recebe solicitações de modelo e não tem comandos para aprovar ações. O acesso externo usa NAT do QEMU, sem encaminhamento de portas. O host continua fornecendo virtualização, rede e tela.

## Ambiente e reprodução

- Kingston validado por by-id, capacidade de 15.483.273.216 bytes, barramento USB e indicador removível. Partições desmontadas. UDisks OpenForBackup e verificação de descritor de leitura antes do QEMU. Overlay qcow2 privado e descartável.
- QEMU/KVM, UEFI/OVMF, uma CPU virtual, 2560 MiB, e1000, IPv4 NAT. A VM usa socket Unix privado para o TigerVNC, sem VNC TCP e sem compartilhamento da área de transferência. Não foram anexados discos internos, diretórios do host ou sessão do Codex do host.
- No Note, o QEMU disponível não tinha interface gráfica GTK. Foram baixados com APT os pacotes Ubuntu tigervnc-viewer, libfltk1.3t64 e libfltk-images1.3t64. Os SHA-256 foram comparados com os índices APT. Os arquivos foram extraídos com dpkg-deb em work/live-gui, sem instalação global. Ver evidence/live-viewer.sha256. Também é possível usar xtigervncviewer no PATH.
- Requer Python 3 com Gio, UDisks2, xorriso, QEMU/KVM, OVMF e sessão gráfica. Substitua SERIAL_LOCAL pelo identificador local conferido. Execute na raiz do clone, sem sudo.

```sh
mkdir -p work
systemd-run --user --scope -p CPUQuota=45% nice -n 15 /usr/bin/python3 -u scripts/live-login-vm.py
```

Autorize a leitura no diálogo do sistema. Aguarde a preparação automática antes de digitar. O roteiro pressupõe o menu do Kingston com layout ABNT2, boot em tty1 e as temporizações da máquina de laboratório. O observador verifica o SHA-256 do binário e a conexão TLS a auth.openai.com. Após /login, use o endereço e o código mostrados no convidado para autorizar a conta em um navegador confiável. Nunca compartilhe esse código. Ao aparecer a confirmação, envie um relato sem dados pessoais. O consumo online usa a franquia da conta.

## Critérios de avaliação

1. LIVE_CLI_OK e AUTH_TLS_OK demonstram a presença do executável esperado e a conexão TLS. Esses sinais sozinhos não comprovam autenticação.
2. DEVICE_LOGIN_STARTED identifica o processo de login do executável do Kingston. O chat só seleciona o provedor codex após o retorno bem-sucedido do login.
3. CODEX_STARTED e LIVE_EXEC_STARTED indicam seleção do provedor e execução local. PLAN_SELECTED e PLAN_OBSERVED indicam coleta pelo planejador. Para confirmar uma resposta útil, procurar PLAN_HIPOTESE seguido por CODEX_COMPLETED. Uma conclusão inconclusiva ou rejeitada deve ser relatada separadamente.
4. O operador pode digitar /sair para encerrar o chat. Para desligar a VM, usar o terminal do convidado e desligar somente o Debian Live. Fechar o visualizador não encerra necessariamente o QEMU.

O canal de auditoria exporta somente rótulos fixos. Não há captura de tela, prompt, resposta, código de dispositivo, arquivo de autenticação ou identificador da conta. O chat cria HOME e CODEX_HOME temporários em /dev/shm. A exclusão local ao encerrar uma sessão é distinta da revogação do acesso na conta.

## Execução observada

PASSOU — abertura de leitura do Kingston, boot, confirmação do binário, conexão TLS e início do login por dispositivo no convidado. O observador não recolhe credenciais. Esses eventos preliminares não estabelecem que houve conversa.

## Resultado da conversa direta

**PASSOU em 26/12/2026.** Após a autorização por dispositivo, Thiago confirmou que a tela mostrava a conexão e autorizou uma pergunta de teste. Uma solicitação sobre memória disponível foi digitada no chat do convidado pelo teclado virtual. Não foi usado o adaptador de IA do ensaio anterior. O Note enviou apenas eventos de teclado e forneceu a infraestrutura da VM. O binário autenticado no Live executou a consulta ao serviço online.

O extrato em evidence/live-login.txt foi limitado à primeira conversa concluída. LIVE_EXEC_STARTED e CODEX_STARTED foram seguidos por PLAN_SELECTED, PLAN_OBSERVED, PLAN_HIPOTESE e CODEX_COMPLETED. A ordem inicial dos dois primeiros eventos pode variar com o intervalo de leitura do observador. A hipótese requer referência a uma observação válida. O orquestrador imprime a resposta antes de registrar a conclusão.

O teste valida autenticação e uma interação real com planejamento e coleta. O observador não exporta o identificador da sonda nem o texto da resposta. O valor de memória e a exatidão da resposta não foram auditados. Não houve reparo nesse ensaio. A VM ficou disponível ao operador após a pergunta. O descarte da sessão após saída, a revogação e a repetição em hardware sem VM não foram testados nesta etapa.

Verificações adicionais — sintaxe Bash, compilação dos dois scripts Python, testes de inventário e 48 testes Python aprovados com make test. O repositório público de pacotes foi usado somente para obter o visualizador e suas bibliotecas. O repositório do projeto recebeu os scripts sanitizados e evidências técnicas.

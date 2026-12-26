# 17 — QR no console do Kingston

26/12/2026. Hipótese — o console do Debian Live renderiza um QR decodificável e o fluxo de código por dispositivo permite uma conversa no próprio convidado depois de reiniciar.

## Instalação

O desligamento por ACPI da VM anterior não concluiu em 40 segundos. O monitor do QEMU recebeu quit. A saída do processo e a remoção do overlay foram conferidas antes de montar o USB. Isso não comprova encerramento limpo no convidado nem revogação na conta.

Confirmamos transporte, modelo, capacidade, by-id e rótulo da persistência. Os dois arquivos anteriores foram comparados com a revisão anterior e preservados localmente em work/before-qr. Substituímos somente console_ui.py e orchestrator.py no diretório .rescue do usuário persistente. Após sync, desmontagem e remontagem em leitura, cmp e SHA-256 confirmaram os arquivos. Na raiz do projeto, confira com `(cd src/rescue_os && sha256sum -c ../../audit/v1/evidence/qr-kingston.sha256)`. Em caso de regressão, restaure o par anterior com modo 0600 na mesma persistência, com a VM desligada. O bootloader permaneceu intacto.

## Protocolo

Siga os pré-requisitos da [etapa 15](15-login-live.md). Para a leitura do QR use zbarimg no PATH ou extraído em work/qrtools com suas bibliotecas. No Note foram usados zbar-tools e libzbar0t64 do Ubuntu.

```sh
RESCUE_CHECK_QR=1 systemd-run --user --scope -p CPUQuota=40% nice -n 15 /usr/bin/python3 -u scripts/live-login-vm.py
```

Após verificar binário e TLS, o roteiro digita qr no console do Live. O QEMU envia a imagem da prévia pública a um arquivo temporário privado. ZBar tenta decodificá-la e o controlador compara o resultado com a URL pública exata. A prévia é apagada antes do comando /login. A tela que contém o código temporário não é capturada. O observador serial só exporta eventos permitidos. O modelo é executado pelo Codex no convidado com NAT, sem adaptador para o Codex do host.

## Primeira tentativa e correção

FALHOU — mesmo com a matriz ideal aprovada na etapa 16, o ZBar não reconheceu a prévia no console real do convidado. O operador confirmou que o desenho apareceu, mas o celular não conseguiu lê-lo. O processo de autorização chegou a iniciar. Não houve comprovação de login nessa tentativa. A causa exata da falha de leitura não foi isolada.

A VM de teste foi encerrada antes de atualizar o módulo visual. A segunda revisão usa duas células com fundo preto ou cinza claro por módulo, sem caracteres gráficos quando há pelo menos 77 × 42 células. Em /login, a tela permanece visível até Enter, que limpa o desenho antes de solicitar o código. O modo compacto permanece disponível para terminais menores. Atualizamos só console_ui.py na segunda gravação e repetimos a conferência dos dois arquivos. O manifesto qr-kingston.sha256 corresponde à versão final. As 53 verificações Python passaram, incluindo reconstrução da matriz grande e espera antes de iniciar a autenticação.

[Início](../README.md) · [Operação](v1.md) · [Auditoria](../audit/v1/README.md)

# Lazarus OS · Galeria do console

As capturas vêm de sessões QEMU/KVM. Os links abrem os arquivos originais da auditoria. A [etapa 24](../audit/v1/24-direct.md) mostra o Lazarus OS no Kingston. As comparações de teclado, diagnóstico offline e reparo preservam as telas históricas.

## 01 · Abertura e navegação

![Carregamento do Lazarus OS](../audit/v1/evidence/phoenix-loading.png)

[![Tela inicial com a fênix e os atalhos](../audit/v1/evidence/phoenix-chat.png)](../audit/v1/evidence/phoenix-chat.png)

O chat abre no primeiro console local. Para começar sem internet, use `/local`. Para consultar os discos sem entrar em uma conversa, digite `menu` e escolha **2**.

[![Menu de ferramentas com diagnóstico, discos, rede, auditoria, conversa, teclado e terminal](../audit/v1/evidence/direct-uefi-console-tools.png)](../audit/v1/evidence/direct-uefi-console-tools.png)

O cabeçalho permite verificar firmware, arquitetura, kernel e detecção da persistência antes de investigar a máquina. A opção **0** abre o terminal. Execute `rescue-menu` para voltar na sessão local iniciada pelo perfil.

## 02 · Teclado

[![Seletor com ABNT2, US, US Internacional e Português de Portugal](../audit/v1/evidence/phoenix-keyboard.png)](../audit/v1/evidence/phoenix-keyboard.png)

Digite `teclado` ou escolha **6**. O campo de teste permite conferir as teclas sem enviar o texto para o agente. Na VM, a troca de layout ficou no overlay descartável.

| ABNT2 no início da sessão | US após a troca |
|---|---|
| [![Teste com ç e Ç](../audit/v1/evidence/ui-br-keys.png)](../audit/v1/evidence/ui-br-keys.png) | [![Teste com ponto e vírgula](../audit/v1/evidence/ui-us-keys.png)](../audit/v1/evidence/ui-us-keys.png) |
| A tecla física gerou `ç`. | A mesma tecla gerou `;`. |

![Prévia pública do QR no Lazarus OS](../audit/v1/evidence/phoenix-qr.png)

## 03 · Uso sem rede

[![Diagnóstico por regras relatando ausência de rota IPv4](../audit/v1/evidence/chat-uefi-offline.png)](../audit/v1/evidence/chat-uefi-offline.png)

Registro histórico da [integração do chat](../audit/v1/08-chat.md). A VM estava sem placa de rede. A indicação de ausência de rota padrão IPv4 era esperada. A [investigação detalhada](../audit/v1/evidence/chat-uefi-investigation.png) também mostra por que a consulta DNS não foi executada.

## 04 · Como reconhecer uma reversão

[![Eventos de aplicação, restauração e reversão automática, seguidos do hash do arquivo](../audit/v1/evidence/usb-repair-results.png)](../audit/v1/evidence/usb-repair-results.png)

A captura é da [etapa 12](../audit/v1/12-laboratorio-usb.md), com cópia de `/etc` em RAM. Os dois eventos `verified` correspondem à aplicação e ao desfazer. O evento `rolled_back` identifica a reversão automática após falha. A última linha permite comparar o conteúdo com a referência.

Na [repetição da etapa 14](../audit/v1/evidence/ui-overlay-live.txt), o controlador exigiu o OverlayFS original e confirmou o hash restaurado. O registro serial é a evidência dessa repetição.

## Bancada no Kingston após a atualização dos lançadores

[![Bancada do Lazarus OS em Legacy](../audit/v1/evidence/bios27-bench.png)](../audit/v1/27-laboratorio.md)

O ensaio abriu o menu 7, consultou a placa virtual e voltou ao diagnóstico local. Sem volume offline anexado, o sistema informou a ausência do alvo. A [comparação no terminal](../audit/v1/evidence/bios27-toolkit-test.png) verificou a cópia com ddrescuelog e cmp.

[Erro antes da atualização](../audit/v1/evidence/bios27-before.png) · [Versões após o reparo](../audit/v1/evidence/bios27-toolkit.png) · [Secure Boot antes da atualização](../audit/v1/evidence/uefi27-secure.png)

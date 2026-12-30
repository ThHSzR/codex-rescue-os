[Início](../../README.md) · [Galeria](../../docs/galeria.md) · [Protocolo do TCC](../../docs/experiments/protocol.md)

# Auditoria V1

Registros de 24 a 28 de dezembro de 2026, no fuso America/Sao_Paulo. Cada etapa descreve a revisão testada naquele momento. Use a repetição mais recente para avaliar uma correção.

**Leitura rápida** · [Boot pelo USB real](06-kingston-real.md) · [Proposta da IA](11-propostas.md) · [Correção do OverlayFS](13-kingston-overlay.md) · [Resultado final do ensaio](14-teclado.md)

## Índice das evidências

| Etapa | Pergunta | Fonte |
|---|---|---|
| 01 | Como foi conferida a base Debian? | [Origem e integridade](01-origem-e-integridade.md) |
| 02 | Como distinguir o USB dos discos internos? | [Inventário inicial](02-preflight-host.md) |
| 03 | Como se construiu a imagem híbrida? | [Build da V1](03-build-v1.md) |
| 04 | O que passou nos testes iniciais? | [Primeira validação](04-validacao.md) |
| 05 | O layout virtual equivalente inicia? | [USB virtual](05-boot-usb-virtual.md) |
| 06 | A VM consegue iniciar pelo Kingston físico? | [BIOS, UEFI e errata da etapa 05](06-kingston-real.md) |
| 07 | Como o console entra no menu? | [Perfil persistente](07-menu.md) |
| 08 | Como o chat se comporta sem internet? | [Integração e modo offline](08-chat.md) |
| 09 | Como se limita a execução? | [Investigação e reparos](09-autonomia.md) |
| 10 | Como o agente escolhe a próxima sonda? | [Planejamento iterativo](10-planejamento.md) |
| 11 | O que vincula uma sugestão ao arquivo? | [Propostas e autorização](11-propostas.md) |
| 12 | Por que a primeira tentativa exigiu uma cópia em RAM? | [Falhas e adaptação do ensaio](12-laboratorio-usb.md) |
| 13 | Como foi instalada a correção? | [Identificação de montagem e releitura](13-kingston-overlay.md) |
| 14 | A repetição funcionou sobre a montagem original? | [Teclado, interface e reversão](14-teclado.md) |
| 15 | O Codex autentica e atende dentro do próprio Live? | [Ensaio online](15-login-live.md) |
| 16 | Como abrir a página oficial no celular? | [Login por QR](16-login-qr.md) |
| 17 | A prévia é legível no console do Kingston? | [Ensaio de QR no Live](17-qr-kingston.md) |
| 18 | Como o Live entra no chat após o GRUB? | [Console e mascote](18-console.md) |
| 19 | O que aparece antes da persistência? | [Carregamento no initramfs](19-loading.md) |
| 20 | O carregamento funciona no Kingston físico? | [Instalação e boot UEFI](20-loading-kingston.md) |
| 21 | Como o Lazarus OS foi aplicado no Kingston? | [Identidade e validação](21-lazarus.md) |
| 22 | A mesma revisão do Kingston inicia em BIOS e UEFI? | [SeaBIOS e OVMF](22-firmware.md) |
| 23 | Secure Boot permaneceu ativo no Linux? | [Variáveis EFI e lockdown](23-secure-boot.md) |
| 24 | O Kingston chega ao chat sem Enter? | [Fênix e boot direto](24-direct.md) |
| 25 | Quais operações da bancada já funcionam? | [Bancada e oficina](25-bancada.md) |
| 26 | Como recuperar perfis e retomar imagens? | [Recuperação nativa e ferramentas](26-recuperacao.md) |
| 27 | A bancada inicia pelo Kingston e as cópias resistem a falhas? | [Boot e laboratório de partições](27-laboratorio.md) |
| 28 | Como recuperar arquivos de boot e testar o retorno? | [Oficina, volumes e rede](28-boot.md) |
| 29 | Como isolar uma cópia e exportar um resumo por chave? | [Triagem e SSH](29-triagem.md) |
| 30 | A VM inicia após recuperar a partição EFI ausente? | [ESP e controle de dados](30-esp.md) |

## Como conferir

Na raiz do repositório execute `(cd audit/v1 && sha256sum -c SHA256SUMS)`. O [manifesto](SHA256SUMS) cobre os arquivos publicados desta pasta, exceto ele próprio. A conferência de integridade não comprova a validade científica dos ensaios.

- [Eventos JSONL](eventos.jsonl) registram a sequência resumida.
- [Entradas](inputs/) incluem o manifesto de pacotes e checksums da fonte.
- [Evidências](evidence/) contêm capturas e resultados de teste. O [extrato serial da etapa 14](evidence/ui-overlay-live.txt) registra os identificadores de decisão e a verificação do hash final.

A instalação e a manutenção da persistência envolveram gravações autorizadas no Kingston. Nos ensaios de boot direto em QEMU, o dispositivo foi aberto para leitura e as escritas ficaram em uma camada descartável. O inventário inicial, a gravação da mídia e a inicialização da VM são operações distintas.

**Login direto no Live** · Na [etapa 15](15-login-live.md), o Codex do próprio convidado autenticou e concluiu uma conversa. Veja a [sequência de eventos sanitizada](evidence/live-login.txt).

# Auditoria V1 — Codex Rescue OS

Registro reproduzível da origem, preflight, construção, verificações e limites observados para a V1. Data: 24/12/2026; fuso: `America/Sao_Paulo`.

## Documentos

- [`01-origem-e-integridade.md`](01-origem-e-integridade.md) — base Debian e checksums.
- [`02-preflight-host.md`](02-preflight-host.md) — ferramentas e identidade de mídia, estado de privilégio e preservação do host.
- [`03-build-v1.md`](03-build-v1.md) — processo e artefatos.
- [`04-validacao.md`](04-validacao.md) — resultados, evidências e validações pendentes.
- [`05-boot-usb-virtual.md`](05-boot-usb-virtual.md) — boot BIOS/UEFI do layout instalado em imagem equivalente e overlay descartável.
- [`eventos.jsonl`](eventos.jsonl) — cronologia curta de eventos observados.
- [`SHA256SUMS`](SHA256SUMS) — hashes dos arquivos de auditoria, entrada e evidência.

`inputs/` contém o SHA512SUMS oficial usado na checagem local e o manifesto de pacotes da imagem base. `evidence/` contém o log do build e capturas do console. As capturas não registram comandos nem dados pessoais além do terminal da VM.

## Critério de registro

`PASSOU` significa que o comando ou comportamento foi observado com sucesso. `NÃO EXECUTADO` identifica uma etapa sem execução real. Fatos observados e limites ficam separados de intenções e trabalho futuro. O material não declara resultado experimental acadêmico. Os dados físicos do pendrive foram consultados em leitura; nenhum comando de escrita foi direcionado a ele.

[Boot direto do Kingston em VM](06-kingston-real.md) — 25/12/2026.

[Menu automático no Kingston](07-menu.md)

[Integração do chat e testes](08-chat.md)

[Investigação e reparos](09-autonomia.md)

[Planejamento pelo Codex](10-planejamento.md)
- [11 — Propostas de reparo](11-propostas.md)
- [12 — Laboratório de reversão no Kingston](12-laboratorio-usb.md)
- [13 — Correção no Kingston e teste do OverlayFS original](13-kingston-overlay.md)
- [14 — Console ABNT2 e arte ASCII](14-teclado.md)

# Codex Rescue OS

Linux portátil para diagnóstico e recuperação assistida por IA. Protótipo para Debian Live amd64 em um Kingston de 16 GB. A V1 inicializa pelo Kingston com chat Codex e menu no console local. Consulte o [guia da V1](docs/v1.md) e a [auditoria](audit/v1/README.md).

## Primeiro uso no Ubuntu

Comece com o pendrive desconectado. Execute sem sudo na raiz do projeto e repita `make audit` após conectar o Kingston.

```sh
make test
make audit
```

A auditoria usa Bash, util-linux e, opcionalmente, usbutils. Compare a lista antes e depois de conectar o Kingston. Confira modelo, capacidade e transporte. Em caso de ambiguidade, retire outros dispositivos USB de armazenamento e repita. A topologia USB mostra a velocidade negociada. O desempenho real requer medição separada.

Registre resultados anonimizados no [diário](docs/development-log/001.md). Não publique saídas brutas de clientes.

[Arquitetura](docs/architecture.md) · [Decisões](docs/decisions/001.md) · [Testes](docs/experiments/protocol.md) · [Plano](ROADMAP.md) · [Segurança](SECURITY.md)

[Primeiro teste no Ubuntu](docs/installation.md) · [Requisitos e critérios de aceitação](docs/requirements.md)

A versão publicada substitui o serial do dispositivo por SERIAL_LOCAL nos scripts e registros. Confira o by-id local antes de adaptar os scripts. Os hashes da auditoria correspondem aos arquivos publicados. Os logs originais e a ISO permanecem no laboratório.

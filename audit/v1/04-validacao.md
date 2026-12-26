# Validação da V1

## Resultados

| Verificação | Estado | Evidência |
| --- | --- | --- |
| Integridade SHA-512 da base oficial | PASSOU | `01-origem-e-integridade.md`; saída `OK` observada |
| Construção e estrutura híbrida da ISO | PASSOU | `evidence/build-v1.log`; relatório xorriso com El Torito, MBR/isohybrid, GPT e APM |
| Boot BIOS em QEMU/KVM | PASSOU | `evidence/bios-smoke.png`; guest Debian Live chegou ao console e executou `rescue-os diagnose` |
| Diagnóstico read-only no guest | PASSOU | Saída JSON observada para plataforma, armazenamento e rede no console do guest |
| Detecção da partição persistente | PASSOU | O guest reportou `vda1`, ext4, montada em `/run/live/persistence/vda1` |
| Persistência entre duas inicializações | PASSOU | `evidence/persistence-session-1.png` e `persistence-session-2.png`; marcador `x` verificado em `/rw/home/user/x` via `debugfs` após cada sessão; `e2fsck -f -n` passou |
| Testes unitários Python | PASSOU | `PYTHONPATH=src python3 -m unittest discover -s tests -v` — quatro testes passaram |
| Boot UEFI/OVMF do layout instalado em imagem equivalente | PASSOU | USB virtual com overlay QCOW2; console Debian e `ls x` retornou `x`; ver `05-boot-usb-virtual.md` |
| Gravação física da ISO no Kingston | PASSOU | `dd` escreveu 2.022.440.960 bytes; comparação integral passou antes da partição e comparação posterior preservou o conteúdo ISO após o MBR |
| Partição e configuração persistente física | PASSOU | `/dev/sdb3` ext4 de 12,5 GB com label `RESCUE-PERSIST`; `e2fsck` passou; `persistence.conf` contém `/ union`, lido após montagem da mídia |
| Boot físico | NÃO EXECUTADO | Requer selecionar a mídia no firmware do Note; nenhum reinício foi feito |

O teste de persistência usa apenas imagem virtual descartável de 512 MiB criada pelo script. A verificação de integridade do ext4 foi feita fora do guest com ferramentas de filesystem; nenhuma partição real foi usada. Os screenshots são evidência auxiliar do console, não substituem a validação independente do marcador.

## Limites atuais

A ISO foi gravada e comparada byte a byte no pendrive físico. A partição física de persistência e sua configuração foram verificadas; a sobrevivência entre boots físicos ainda depende do boot real. O boot físico não foi executado. O boot direto de `/dev/sdb` em VM também não foi possível por falta de leitura bruta; a validação de boot usou uma imagem equivalente. A compatibilidade UEFI em VM depende do resultado OVMF pendente. O escopo da V1 é diagnóstico: não há reparos automáticos, integração real com Codex/provedor, SSH operacional configurado, GUI ou resultados de avaliação comparativa do TCC. Não há resultados de MTTR, taxa de sucesso ou consumo a alegar nesta etapa.

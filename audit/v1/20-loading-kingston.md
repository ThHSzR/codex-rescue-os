# 20 · Carregamento na mídia física

28/12/2026 · Hipótese — a imagem validada na etapa 19 permite instalar o carregamento antes da persistência sem substituir a imagem inteira nem alterar os carregadores existentes.

## Delimitação e backup

O Kingston USB removível de 15.483.273.216 bytes foi identificado por by-id, modelo, serial e geometria. As três partições estavam desmontadas. A primeira comparação parou na região da EFI antes de qualquer escrita. A EFI preexistente difere da ISO nos setores relativos 5, 10, 11, 6635, 6639 e 6643. A causa não foi determinada. O MBR contém a entrada adicional da persistência.

A verificação passou a comparar o MBR e a EFI com cópias físicas anteriores à escrita. O restante da área da ISO foi comparado com a imagem base e depois com a imagem da etapa 19. A partição 3 começa no setor 3983360 e ficou fora da área aberta para escrita. Não foi copiado o conteúdo do usuário.

O backup local protegido em work/kingston-loading-backup inclui MBR, EFI e os três intervalos originais. O instalador usa a primeira partição em modo exclusivo, subtrai 32.768 bytes dos deslocamentos absolutos e verifica os hashes de origem, destino e backup antes de escrever. Após fsync e descarte do cache, relê os três intervalos. Se a gravação ou conferência falhar com uma exceção, tenta restaurar os bytes anteriores. Isso não protege de uma interrupção de energia.

| Conteúdo | Deslocamento absoluto | Bytes |
|---|---:|---:|
| initramfs | 1419730944 | 114076087 |
| md5sum.txt | 1545981952 | 78531 |
| sha256sum.txt | 2021175296 | 107235 |

## Reprodução e retorno

A ferramenta scripts/console/kingston_loading.py é específica desta revisão e desta geometria. Na cópia local, configure SERIAL_LOCAL com o identificador conferido e mantenha as duas ISOs verificadas nas rotas do script. Execute na raiz do projeto com a mídia desmontada. O modo backup exige um destino novo. Nunca descarte o backup para repetir uma etapa.

```sh
sudo /usr/bin/python3 -I scripts/console/kingston_loading.py backup
sudo /usr/bin/python3 -I scripts/console/kingston_loading.py install
sudo /usr/bin/python3 -I scripts/console/kingston_loading.py verify
```

Para retornar à etapa 18 após instalação completa, use o modo restore no lugar de install. Ele exige as três áreas novas íntegras e o backup original. Interrompa em caso de divergência parcial e preserve os arquivos para recuperação. A reversão física não foi exercitada. Um teste em arquivo temporário induziu falha na releitura, conferiu o retorno aos dados originais e verificou os bytes vizinhos.

## Integridade física

A leitura da mídia, fora do MBR e da EFI na extensão da imagem, coincidiu byte a byte com a base antes e com a imagem de carregamento depois. Os hashes individuais dos intervalos gravados constam em scripts/console/kingston_loading.py e foram conferidos por releitura. O GRUB permaneceu na região inalterada. Os valores SHA-256 medidos antes e depois foram iguais para cada uma das áreas protegidas abaixo.

| Área | SHA-256 |
|---|---|
| MBR | `7ad0fe5398a2b9e62e77c7ca57c506fd578729d2380d58bad8a4c7457f8e931c` |
| EFI | `106535d1841350d5c9a10866c9541bd76df4b2ab4daae37e2ce9f85db678a86b` |

Os contadores de setores escritos em sysfs permaneceram em 4 na segunda partição e 2056 na terceira. A primeira passou de 0 para 223184. A proteção da persistência foi conferida pelo limite do descritor de escrita, pela ausência de montagem e pelos contadores. Nenhum hash do conteúdo completo da persistência foi calculado.

## Boot pelo dispositivo real

QEMU/KVM, OVMF, USB xHCI, 1 vCPU limitada a 50%, 2 GiB de RAM e rede desligada. A rotina RESCUE_CONSOLE_TEST da etapa 18 recebeu o descritor do dispositivo físico aberto apenas para leitura. A autenticação local permitiu abrir esse descritor antes de abandonar privilégios. QEMU executou como usuário comum com NoNewPrivs ativo. A base host_device e a camada raw eram somente leitura, com escritas redirecionadas a um QCOW2 temporário. Nenhuma ISO foi anexada.

| Segundos após Enter | Quadro observado |
|---:|---|
| 0,153 | Fundo do GRUB |
| 10,533 | Tela preta |
| 11,533 | Quadro distorcido na transição de vídeo |
| 12,637 | Mascote e barras legíveis |
| 23,092 | Sistema Live montado |
| 27,737 | Preparação do console |
| 42,993 | Chat aberto sem intervenção |

Amostras de uma execução. Os tempos indicam quando a captura mostrou cada estado, sem medir sua duração exata. O carregamento no initramfs não cobre a primeira troca de vídeo. Não há conclusão sobre desempenho em outras máquinas.

![Primeiras etapas](evidence/kingston-loading-start.png)
![Montagem concluída](evidence/kingston-loading.png)
![Chat automático](evidence/kingston-loading-chat.png)

O comando menu abriu Ferramentas com UEFI, PT-BR/ABNT2 e persistência detectada. Após a solicitação ACPI, a VM saiu sem timeout e o overlay foi removido. Nenhum dos contadores de escrita mudou durante o boot virtual. O Kingston ficou desmontado. O ensaio não incluiu Legacy, boot físico do notebook nem autenticação online.

![Menu do Kingston após o chat](evidence/kingston-loading-menu.png)

A suíte make test passou com 63 testes Python e verificações de auditoria. Os três casos novos exercitam limites das áreas permitidas, recusa de conteúdo divergente e recuperação de falha em arquivo temporário.

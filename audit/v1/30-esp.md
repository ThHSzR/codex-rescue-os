# Etapa 30 · Partição de sistema EFI ausente

## Hipótese

A [etapa 28](28-boot.md) exercitou o executável de fallback. Aqui a GPT já contém uma partição Linux e não contém uma ESP. Queremos testar se inserir uma partição EFI em espaço livre com um backup FAT32 conhecido permite executar o GRUB e preservar a partição vizinha. O experimento é restrito a dados sintéticos. Ele não recebe caminho externo e não oferece gravação bruta no menu.

## Reproduzir

Use uma conta comum com KVM, os binários QEMU e OVMF de 4 MiB, módulos GRUB x86_64-efi, grub-mkstandalone, util-linux com sfdisk, gdisk, dosfstools e mtools. A partir da raiz do repositório:

```bash
export PATH="/usr/sbin:/usr/bin:/sbin:/bin:$PATH"
systemd-run --user --scope -p CPUQuota=17% nice -n 18 python3 scripts/esp-lab.py
```

No Note faltava mtools. APT baixou mtools 4.0.43-1build1 amd64 do arquivo Ubuntu noble. O SHA-256 do pacote coincidiu com o índice local, `deb50411c17b001c2400dd8a0146f39d12070a2fe5e92d734b1c6d0e73119262`. A extração com dpkg-deb foi local. Para usar a mesma disposição, acrescente o diretório work/mtools30/tree/usr/bin no início do PATH. Não há instalação desse pacote no Note nem no Kingston.

## Limites do ensaio

- Um diretório temporário privado recebe o disco regular de 80 MiB, o checkpoint e uma partição FAT32 de 64 MiB preparada com um GRUB autônomo de laboratório. A partição Linux de 8 MiB começa em 68 MiB. O controlador conserva o identificador da GPT e a entrada da partição Linux.
- Primeiro o laboratório escreve um marcador de ocupação no início da faixa pretendida. A tentativa é recusada e o marcador permanece intacto. O próprio laboratório retira o marcador antes da segunda tentativa.
- Para a restauração, o script verifica FAT sem reparo, compara o executável do backup, exige 64 MiB zerados a partir de 1 MiB e trabalha em arquivo temporário. Usa sfdisk para criar a entrada de tipo ESP, compara todos os bytes da partição copiada e os 14 MiB seguintes com o estado anterior, e verifica a tabela com sfdisk e sgdisk. Só então substitui o arquivo descartável.
- Em cada partida a VM recebe uma cópia nova de variáveis OVMF, USB virtual somente leitura, uma vCPU, 384 MiB e rede desativada. O controlador lê a serial e encerra o processo da VM após o resultado. O sinal de encerramento enviado pelo controlador é esperado.

## Resultado de 30/12

[Eventos por partida](evidence/esp30.jsonl)

| Estado | Observação |
|---|---|
| Sem ESP | OVMF permaneceu no firmware |
| ESP recuperada | O GRUB executou e emitiu o marcador pela serial |
| Checkpoint restaurado | OVMF voltou ao firmware |

O controle de dados permaneceu íntegro nas três partidas. O retorno repõe a imagem com a falha original. Não há Secure Boot neste ensaio, sistema operacional de cliente, escrita em mídia física ou alteração de variáveis do firmware do computador.

## Regressão e falhas simultâneas

A suíte da árvore pública com a ISO disponível localmente confirmou 117 testes em 83,494 segundos, sem omissões. Como o controlador OVMF agora também aceita o disco GPT do laboratório, repetimos o [ensaio original com árvore FAT](evidence/efi30.jsonl). Seus três resultados foram preservados.

O cenário combinado usa `python3 scripts/linux-boot-lab.py --combined` com os [mesmos requisitos do ensaio Linux](29-triagem.md). A imagem contém um fstab com tipo de volume inexistente e um arquivo hosts sem mapeamento de localhost. O validador consulta separadamente a montagem, o HTTP por 127.0.0.1 e o HTTP por localhost. O controle de conteúdo é o mesmo para os dois endereços. O exercício não usa rede externa nem testa DNS público.

[Cinco partidas com falhas simultâneas](evidence/combined30.jsonl), com cota de CPU de 14%. O cenário começou com os três testes negativos. A restauração de fstab devolveu a montagem e o HTTP por IP, mas não o acesso por nome. O reparo de localhost devolveu o terceiro teste. Ao reverter hosts, somente o acesso por nome voltou a falhar. Ao reverter fstab, todos os sintomas iniciais foram reproduzidos. Os dois arquivos recuperaram os bytes da falha e o controle permaneceu íntegro.

## Kingston em 30/12

A nova chamada OpenForBackup expirou após 300 segundos antes de criar a VM. Não foi possível confirmar o boot físico virtualizado da etapa 29 nesta rodada. A montagem somente leitura da terceira partição foi permitida. Após conferir o dispositivo e a geometria, bench_update.py --from-stage28 verify confirmou 12 arquivos, e pack_install.py verify confirmou o manifesto de 70 arquivos. Os módulos da oficina e o pacote SSH foram comparados com as referências locais e copiados do Kingston para um diretório privado temporário. No host, com o núcleo Python local, bootlab.py confirmou recusa, reparo e reversão em quarentena, fstab e entrada. remote.py confirmou rejeição sem chave e duas transferências em loopback com o mesmo hash da etapa 29. A partição foi desmontada. Os contadores de setores escritos antes e depois foram 707660, 669568, 4 e 38088, respectivamente para o disco e suas três partições. Isso confirma o conteúdo, sem substituir o boot direto solicitado.

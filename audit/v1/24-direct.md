# 24 · Boot direto e identidade da fênix

28/12/2026 · Hipótese de trabalho. Os carregadores do Kingston podem iniciar a entrada Live sem interação e manter Secure Boot em UEFI. O GRUB do Thiago-Note, o firmware do computador, o MBR e a partição EFI do USB ficam fora do escopo de escrita.

## O que muda para o operador

Selecione o Kingston no firmware. Aguarde o chat. O carregador não pede Enter. A primeira ilustração aparece quando o initramfs já tem acesso ao tty1. É possível ver um intervalo preto antes disso. Use `menu` para conferir firmware, persistência e estado de Secure Boot. A leitura depende das duas variáveis EFI. Em caso de ausência, erro de acesso ou valores inesperados em UEFI, a interface informa estado indeterminado. Legacy indica que Secure Boot não se aplica.

A marca usa uma fênix com asas angulares, penas vermelhas e centro âmbar. O carregamento usa caracteres ASCII e cores ANSI. O console do Live usa blocos e mantém os atalhos textuais, inclusive com NO_COLOR. O QR codifica somente a URL pública. O banner do repositório é vetorial. Capturas históricas continuam intactas para preservar a sequência experimental.

| Initramfs | Serviço do console |
|---|---|
| ![Etapas concluídas](evidence/phoenix-loading.png) | ![Transição](evidence/phoenix-console.png) |

![Chat antes da primeira tecla](evidence/phoenix-chat.png)

## Reprodução em laboratório

Use a base com SHA-256 `1ec64e011196808fd7422403830125fdf3927e1b3c6e11210680937a69477621`. O gerador genérico de ISO pode mudar posições e datas. O atualizador binário só aceita a revisão exata. Reserve espaço para a intermediária, o arquivo temporário e a saída. Use nomes de destino ainda inexistentes.

```bash
python3 scripts/console/loading.py outputs/rescue-os-debian-13.8.0-amd64.iso outputs/lazarus-phoenix.iso
python3 scripts/console/direct.py
sha256sum outputs/lazarus-{phoenix,direct}.iso
PYTHONPATH=src python3 -m unittest discover -s tests
```

- Intermediária com initramfs e manifestos atualizados, SHA-256 `f3dc9a15307ed0b9d61b011f469cf15d905bccce7a90081581c3baf4bebe2370`.
- Saída para atualização, SHA-256 `4862fae15387f55358ec78cc511cb766ea00440b1cfca6a816c8524efceb2066`.
- O primeiro ensaio de construção detectou que a linha de grub.cfg no manifesto herdado divergia do conteúdo. A nova rotina exige a imagem de entrada pelo hash integral, localiza uma única linha de tamanho compatível por caminho e recalcula MD5 e SHA-256 das três configurações. Não foi feita certificação de todos os demais arquivos do Debian.
- GRUB usa entrada zero, timeout zero e menu oculto. A sintaxe foi verificada por grub-script-check. ISOLINUX usa default live-amd64, prompt 0 e include live.cfg. Não há pausa para selecionar o instalador ou o modo de emergência. Para voltar ao comportamento anterior use o backup.
- A primeira execução do teste de intervalos apontou ordenação incorreta na lista. Os seis intervalos já eram disjuntos. A gravação havia sido iniciada antes de eu identificar essa falha. A lista passou a ser ordenada por posição, com hashes de origem vinculados aos offsets. O teste de limites passou. A suíte local confirmou 70 testes, incluindo hashes da ISO, dos intervalos e dos três arquivos nos dois manifestos.

## Instalação e retorno

A mídia de partida foi a etapa 21, também usada nos ensaios 22 e 23. A cópia local conferiu o identificador estável privado no udev, modelo DataTraveler 2.0, transporte USB, removibilidade, capacidade 15483273216 e geometria das três partições. A origem coincidiu com `b4935e132171f768550f8a82afc3b54d1dee73e02bd1f4282f31338886b35c01` fora do MBR e da EFI. Os seis setores EFI divergentes da ISO de referência (5, 10, 11, 6635, 6639 e 6643) já existiam antes da intervenção.

1. No repositório público os identificadores são exemplos. Associe a cópia de laboratório apenas à unidade conferida. Com a unidade desmontada, use o modo `--from-stage21 backup` de scripts/console/kingston_loading.py com privilégios administrativos. O diretório protegido work/phoenix-backup precisa estar ausente. Nesta execução, o backup foi feito em duas leituras, primeiro o carregamento, MBR e EFI, depois os três arquivos do carregador quando o escopo foi esclarecido. A versão consolidada salva tudo na mesma operação.
2. No mesmo programa, use `--from-stage21 install` e depois `--from-stage21 verify`. A instalação abriu a primeira partição em modo exclusivo e releu as seis regiões. A verificação integral confirmou correspondência da nova imagem fora do MBR e da EFI. Os hashes das áreas preservadas antes e depois foram `7ad0fe5398a2b9e62e77c7ca57c506fd578729d2380d58bad8a4c7457f8e931c` (MBR) e `106535d1841350d5c9a10866c9541bd76df4b2ab4daae37e2ce9f85db678a86b` (EFI).
3. Monte somente a partição RESCUE-PERSIST pelo UDisks. Execute scripts/console/migrate.py com `--from-stage21 install`. O migrador conferiu a versão antiga e salvou cópias dos quatro arquivos antes de substituir a arte ANSI, menu, console_ui e orquestrador. O perfil e os dados de usuário foram preservados. Desmonte, remonte em leitura, use `--from-stage21 verify` e desmonte. Resultados observados no terminal foram `install 4 OK` e `verify 4 OK`.
4. Para desfazer, com a VM parada e o backup local íntegro, restaure primeiro os quatro arquivos pelo migrador na partição 3 montada para escrita. Desmonte e restaure as seis regiões com kingston_loading.py. Nos dois programas use `--from-stage21 restore`. Se houver divergência, interrompa e investigue. Confira o conteúdo restaurado contra as cópias anteriores. O teste de falha de releitura usou arquivo temporário. A restauração física não foi ensaiada nesta revisão.

## Teste independente

O controlador no modo firmware aguarda o chat antes de qualquer tecla. No ensaio local, o processo privilegiado apenas preparou o descritor de leitura e iniciou o processo sem privilégios com NoNewPrivs. Cada sessão usou uma camada descartável própria, sem rede e sem ISO. A mensagem do QEMU sobre ausência do recurso SVM do convidado não impediu o KVM do hospedeiro. Para repetir pelo UDisks, use os argumentos da etapa 23 para UEFI. Para Legacy execute separadamente.

```bash
RESCUE_BIOS_ONLY=1 RESCUE_FIRMWARE_TEST=1 RESCUE_CONSOLE_TEST=1 systemd-run --user --scope -p CPUQuota=35% nice -n 18 /usr/bin/python3 -u scripts/kingston-vm.py
```

**UEFI com Secure Boot · PASSOU.** O chat abriu automaticamente. A opção 1 retornou consultas locais. O menu detectou a persistência e indicou Secure Boot ativo. Leitura independente no shell confirmou SecureBoot 1, SetupMode 0 e lockdown em integrity. O QR foi decodificado por zbarimg como https://auth.openai.com/codex/device. A VM encerrou por ACPI com código 0.

![Variáveis confirmadas após a instalação](evidence/secure-direct.png)

## Construção pública e limites

O script genérico scripts/build-local-live-iso.sh do repositório publicado foi testado em diretório temporário separado, com a ISO Standard Debian Live 13.8.0 amd64 local e verificação SHA-512. O primeiro ensaio parou porque xorriso extraiu grub.cfg somente para leitura. A correção permite escrita ao proprietário apenas na cópia de trabalho. O segundo ensaio concluiu e a extração da saída confirmou as diretivas de boot direto nos dois arquivos. Hash SHA-256 desse ensaio `e5543d400f359c3ab1ae19d2f9e104eedecc0103c5a84fe1bc7ac7a25162d884`. A saída temporária foi descartada depois da conferência. Essa construção não foi inicializada. Os testes em VM usaram o Kingston atualizado pela sequência de layout fixo descrita acima.

No clone público, `make test` passou com 70 testes quando o artefato local foi disponibilizado. Sem o artefato, o teste de imagem é explicitamente omitido. Não houve boot nativo do computador de preparação, alteração de chaves, teste de revogação ou tentativa de iniciar um binário inválido. A detecção de persistência não testa durabilidade entre sessões. O ensaio não repetiu login nem reparos.

**BIOS Legacy · PASSOU.** SeaBIOS passou pelo ISOLINUX e chegou ao chat sem Enter. A tela indicou BIOS, persistência detectada e Secure Boot não aplicável. A opção 1 concluiu as consultas e a VM encerrou por ACPI com código 0.

| Legacy | UEFI com Secure Boot |
|---|---|
| ![Diagnóstico em BIOS](evidence/direct-bios-local-diagnosis.png) | ![Diagnóstico em UEFI](evidence/direct-uefi-local-diagnosis.png) |

Os contadores de setores escritos em sysfs após a instalação, entre as VMs e depois do segundo encerramento coincidiram. Foram 673332 no USB e 669568, 4 e 3760 nas respectivas partições. O delta zero se refere aos boots de teste. A instalação anterior gravou no Kingston.

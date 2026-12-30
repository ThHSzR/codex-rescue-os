# Etapa 29 · Triagem offline e exportação restrita via SSH

## Triagem e preservação

A hipótese é que uma correspondência exata com um indicador local possa ser tratada sem expor o conteúdo ao provedor e com retorno byte a byte. O escopo é uma amostra privada de trabalho de até 256 MiB. Não execute a amostra e não use uma cópia única. A bancada não toca no volume original.

1. Na oficina privada `~/.local/state/rescue-os/oficina` (0700), prepare `amostra.bin` e `indicadores.sha256` (0600). Cada linha da lista deve conter somente 64 caracteres hexadecimais, sem nome de arquivo. Limites de 1 MiB e 16 mil linhas. Use indicadores confiáveis obtidos independentemente da amostra. Não siga links.
2. No menu 7 digite **triagem**. A resposta informa quantidade de indicadores únicos e presença de correspondência exata. Nenhuma correspondência não significa ausência de malware. Esta triagem não analisa comportamento, variantes ou arquivos compactados.
3. Em **oficina**, escolha **quarentena**. Pelo agente, peça “verifique a triagem e proponha isolar a amostra na oficina se houver correspondência”. Revise a oferta com `/aplicar`. O código local vincula a ação à versão do arquivo e da lista. Enter cancela.
4. A cópia passa a conter um recibo. O conteúdo original fica no checkpoint privado .bak com modo 0600. Para desfazer, use `voltar quarentena ID` com o identificador do atendimento. O retorno restaura os bytes e mantém o arquivo sem permissão de execução. O checkpoint contém dados sensíveis, não é criptografado e precisa ser protegido. Não é uma sandbox. O log registra o ID da operação sem o conteúdo ou hash da amostra.

O teste com texto inerte verificou oferta por agente simulado, permissão do checkpoint, recusa, troca da lista durante a autorização, lista inválida, link simbólico, integridade do log e reversão. Nenhum arquivo malicioso foi executado.

## SSH de relatório

O Live da etapa 28 tem o cliente OpenSSH. Esta atualização adiciona um servidor Dropbear opcional, iniciado pelo técnico para uma exportação. Não há serviço no boot. A sessão não concede terminal ou execução de comandos administrativos.

- Use somente em LAN isolada, sem NAT de entrada ou redirecionamento externo. No menu 7, escolha **ssh**. Informe o IPv4 privado local, o IPv4 privado do técnico no mesmo enlace e a chave **pública** Ed25519 do cliente. Rotas por gateway e endereços fora dos três blocos RFC 1918 são recusados. O servidor escuta apenas no endereço informado e aceita somente o IP indicado.
- Digite **EXPORTAR** para permitir até três conexões por até 120 segundos em TCP 2222. Cada tentativa consome uma vaga. A janela expira inclusive sem conexão. O console exibe a entrada de known_hosts e o SHA-256 do relatório. A chave de host muda a cada sessão. Confira a entrada diretamente com o operador, use um arquivo privado separado e não desative a verificação do host.
- No cliente, configure as variáveis IP, USUARIO, IDENTIDADE e CONHECIDOS com os valores locais. CONHECIDOS deve conter a linha exibida pelo Live, a partir do primeiro colchete. Não compartilhe IDENTIDADE, que é o caminho local da chave privada. Use um diretório de atendimento novo.

```bash
umask 077
ssh -F /dev/null -T -p 2222 -o BatchMode=yes -o IdentitiesOnly=yes \
  -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$CONHECIDOS" \
  -o GlobalKnownHostsFile=/dev/null -i "$IDENTIDADE" "$USUARIO@$IP" > resumo.json &&
sha256sum resumo.json
```

Compare com o valor do console antes de usar o relatório. O comando é fixo e entrega somente o resumo de placa, energia, volumes e rede local. Senha, root e encaminhamentos são desabilitados. Não são enviadas amostras, chaves, nomes de cliente ou credenciais. A auditoria local distingue autorização, cancelamento e encerramento. Encerramento não significa entrega confirmada.

## Procedência e ensaio local

O índice Debian trixie amd64 da etapa 26 foi reconferido com gpgv (três assinaturas válidas) e SHA-256 de Packages.xz `be3d7d96a040eda0505c1808cccc67f183bbc05dff0842c50f88e6c396557412`. O arquivo scripts/console/remote.lock.json fixa dropbear-bin 2025.89-1~deb13u1, libtomcrypt1 1.18.2+dfsg-7+b2 e libtommath1 1.3.0-1. O construtor confere os hashes antes da extração e leva os arquivos de copyright junto com as bibliotecas. O servidor não foi instalado no sistema do Note.

No teste inicial o Dropbear recusou a árvore de autorização sob /dev/shm por causa da permissão do diretório pai. A correção usa um diretório privado temporário em /run/user/UID sem enfraquecer as verificações. [Teste local](evidence/ssh29.json) com chave efêmera e porta de loopback aleatória. Sem chave, houve recusa. Em duas sessões autenticadas o pedido uname -m recebeu exclusivamente os bytes esperados do relatório sintético. O cliente conferiu a chave de host e o conteúdo. Os testes unitários também cobriram rota por gateway, restrição de IPv4, formato de chave e cancelamento antes da abertura de porta.

## Implantação no Kingston

Antes da gravação foram comparadas as cópias de bench, planner, workshop e bootlab no Kingston com a revisão 8f72c96. As quatro coincidiram. Em 28/12, com a VM desligada, conferimos o identificador físico local, a geometria e o rótulo da terceira partição. Apenas a persistência foi montada em escrita. A atualização instalou 12 arquivos e preservou as versões substituídas em work/bench29-backup. Após desmontar e remontar em leitura, a conferência dos 12 arquivos e do manifesto de 70 arquivos da etapa 27 passou.

Para reproduzir com a cópia de desenvolvimento vinculada ao dispositivo, use `python3 scripts/console/remote_pack.py` com destino work/remote29/pack inexistente. O comando `python3 -I scripts/console/bench_update.py --from-stage28 install` exige os módulos da revisão anterior e a partição montada pelo proprietário. Substitua install por verify após remontagem em leitura. Para retornar, preserve a revisão que instalou, o pacote e o backup local, monte a persistência em escrita com a VM desligada e use restore. O retorno físico não foi executado. O serial não acompanha a árvore pública.

## Ensaio Linux com três partidas independentes

A hipótese é que a substituição de fstab pelo backup válido devolva a montagem e o serviço dependente. O script scripts/linux-boot-lab.py usa o kernel Debian 6.12.117 da imagem de referência da etapa 24. Confere o SHA-256 do kernel antes de iniciar o QEMU. O initramfs sintético contém BusyBox estático e uma cópia do fstab da oficina. Não são anexados discos do computador ou interfaces externas. A autorização é simulada somente no cenário gerado, sem entrada de caminhos externos.

```bash
systemd-run --user --scope -p CPUQuota=14% nice -n 18 python3 scripts/linux-boot-lab.py
```

Pré-requisitos locais incluem a ISO em outputs/lazarus-direct.iso, QEMU/KVM, xorriso, BusyBox estático com httpd, wget e mount, cpio e findmnt. O primeiro ensaio terminou sem marcadores. A sequência de init agora monta proc antes de instalar os atalhos do BusyBox e imprime o começo da serial em caso de erro. A VM observa /proc/mounts, tenta buscar por HTTP em 127.0.0.1 o arquivo servido de /srv e compara seu conteúdo com o controle. O controlador externo confere os marcadores da serial e o SHA-256 do controle em cada partida.

[Registros das três partidas](evidence/linux29.jsonl). Em 30/12 a montagem de /srv e a resposta HTTP falharam com tipo de sistema inválido. Após a restauração do fstab pelo executor da oficina, a segunda partida registrou montagem e HTTP corretos. A reversão recuperou os bytes da falha e a terceira partida voltou a reproduzir os dois sintomas. O controle foi preservado nas três. Não se trata de um serviço systemd nem de uma instalação completa de cliente.

**Regressão.** A suíte da árvore pública com a ISO de referência disponível localmente passou em 117 testes sem omissões nas duas execuções, em 67,095 s em 28/12 e 128,098 s em 30/12. Os limites de CPU e a concorrência diferiram. Os tempos não são um benchmark. A abertura de leitura do Kingston pelo UDisks em 28/12 expirou antes da VM. O ensaio Linux sintético e o SSH em loopback não demonstram o boot do Kingston com os módulos da etapa 29.

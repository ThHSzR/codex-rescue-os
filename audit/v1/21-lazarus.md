# 21 · Lazarus OS no Kingston e no GitHub

28/12/2026 · Hipótese — a marca pode mudar do initramfs ao console sem regravar o pendrive inteiro, substituir o GRUB, alterar a EFI ou recriar a persistência.

## Identidade e compatibilidade

O repositório passou a [ThHSzR/lazarus-os](https://github.com/ThHSzR/lazarus-os) com a mesma visibilidade pública. Codex identifica o agente e seu executável. A CLI rescue-os, o pacote rescue_os, os caminhos de dados e o rótulo RESCUE-PERSIST permanecem para preservar compatibilidade. O rótulo do GRUB, a linha que o gera e as evidências das revisões anteriores são históricos e foram preservados. Quem já possui um clone pode atualizar o endereço com `git remote set-url origin https://github.com/ThHSzR/lazarus-os.git`.

## Migração da revisão 20

Requer a geometria e os dados anteriores do ensaio 20. O nome da unidade publicado é anonimizado. Confira by-id, modelo, transporte, capacidade, partições, autorização, cópia externa e ausência de montagens. Trabalhe em cópia local privada com SERIAL_LOCAL configurado. Os comandos administrativos são específicos deste laboratório. Interrompa em caso de divergência.

1. Conserve a imagem anterior em outputs/rescue-os-loading.iso. Gere a nova com `python3 scripts/console/loading.py outputs/rescue-os-debian-13.8.0-amd64.iso outputs/lazarus-os-loading.iso`. O gerador limita a alteração ao initramfs e aos manifestos MD5 e SHA-256. O hash SHA-256 da saída foi `b4935e132171f768550f8a82afc3b54d1dee73e02bd1f4282f31338886b35c01`.
2. Com a unidade desmontada, os modos abaixo correspondem a backup, aplicação e releitura. O backup inicial foi executado com a rotina de leitura da revisão anterior parametrizada para a imagem 20, antes de incluir a opção equivalente no script publicado.

```bash
sudo /usr/bin/python3 -I scripts/console/kingston_loading.py --from-stage20 backup
sudo /usr/bin/python3 -I scripts/console/kingston_loading.py --from-stage20 install
sudo /usr/bin/python3 -I scripts/console/kingston_loading.py --from-stage20 verify
```

3. Monte somente a persistência e use `sudo /usr/bin/python3 -I scripts/console/migrate.py install`. A rotina exige as versões anteriores dos seis arquivos de programa e serviço e um único bloco de entrada reconhecido no perfil. Guarda os sete pares anterior e novo em work/lazarus-backup/console, fora do Git. O conteúdo modificado inclui a arte, a descrição do serviço, o menu, a interface, o orquestrador, o planejador e o comentário do perfil. O binário do agente e o executor de reparos não são substituídos.
4. Desmonte e remonte a persistência somente para leitura. Execute `sudo /usr/bin/python3 -I scripts/console/migrate.py verify` e confira a sintaxe do perfil. Desmonte novamente antes da VM.
5. Para retorno após migração completa, use o modo restore do migrador com a persistência montada e depois o modo `--from-stage20 restore` do atualizador de imagem com tudo desmontado. Não tente forçar a restauração sobre arquivos divergentes. A reversão física desta migração não foi exercitada.

## Verificação

A comparação da área da ISO fora de MBR e EFI coincidiu com a versão 20 antes e com a nova imagem depois. A EFI manteve os mesmos seis setores divergentes da ISO de referência. Os hashes abaixo coincidiram antes e depois da atualização da imagem.

| Região | SHA-256 |
|---|---|
| MBR | `7ad0fe5398a2b9e62e77c7ca57c506fd578729d2380d58bad8a4c7457f8e931c` |
| EFI | `106535d1841350d5c9a10866c9541bd76df4b2ab4daae37e2ce9f85db678a86b` |
| Novo initramfs | `69d69b3d9fc05737325e62a3859d2a48629d2c76b35708698f4ddc5ecc32ddbf` |

Os sete arquivos persistentes passaram na releitura. O perfil passou em bash -n e continha um único marcador da nova marca. A conferência do executor repair.py manteve o hash previsto pelo orquestrador.

Uma amostra térmica do host atingiu 96 °C antes do ensaio virtual e recuou para 61 °C. A VM usou cota de CPU de 32%, uma vCPU, 2 GiB, UEFI/OVMF, KVM, USB xHCI e rede desativada. O dispositivo físico foi aberto para leitura pelo identificador estável antes de abandonar privilégios. O QEMU rodou sem root com NoNewPrivs e overlay QCOW2 descartável, sem ISO local conectada.

Para repetir a coleta com o acesso por UDisks2 do roteiro publicado, configure o serial local e execute com a mídia desmontada e a pasta work disponível.

```bash
RESCUE_UEFI_ONLY=1 RESCUE_CONSOLE_TEST=1 RESCUE_BRAND_TEST=1 systemd-run --user --scope -p CPUQuota=32% nice -n 18 /usr/bin/python3 -u scripts/kingston-vm.py
```

O parâmetro RESCUE_BRAND_TEST acrescenta a captura do chat e envia teclado, 0, qr e menu. O roteiro não solicita código de autenticação. A leitura ZBar retornou exatamente https://auth.openai.com/codex/device. A sessão não repetiu o login online, o reparo, o boot Legacy ou a inicialização física do notebook.

| Captura após Enter | Estado observado |
|---|---|
| 16,337 s | Tela preta após o fundo original do carregador |
| 17,538 a 20,239 s | Quadros distorcidos durante a transição de vídeo |
| 21,740 s | Carregamento com a marca Lazarus OS legível |
| 40,943 s | Etapa de montagem concluída |
| 48,543 s | Serviço de boas-vindas |
| 89,002 s | Chat aberto automaticamente |

Os tempos são amostras de uma única execução. A cota difere da etapa 20. O monitor registrou outra amostra de 96 °C durante o ensaio e 52 °C ao final, sem atribuição de causa. A VM respondeu ao pedido ACPI e os contadores de setores escritos nas partições 1, 2 e 3 continuaram em 446368, 4 e 3088 durante o teste com overlay. O Kingston ficou desmontado.

| Carregamento | Montagem |
|---|---|
| ![Primeiras etapas](evidence/lazarus-start.png) | ![Live montado](evidence/lazarus-loading.png) |
| ![Chat](evidence/lazarus-chat.png) | ![Menu](evidence/lazarus-menu.png) |
| ![Teclado](evidence/lazarus-keyboard.png) | ![Prévia pública do login](evidence/lazarus-qr.png) |

O novo teste de 60 colunas identificou quebra no indicador do teclado. A correção separou esse indicador em terminais estreitos. Os 67 testes Python e as verificações de inventário do Makefile passaram. A comparação do repositório publicado preserva referências literais ao nome anterior nos dois registros históricos do GRUB e na configuração original do carregador.

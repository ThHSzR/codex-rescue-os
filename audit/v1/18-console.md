# 18 · Entrada direta no tty1

Hipótese — a persistência pode desenhar o mascote antes do login e iniciar a sessão local de user sem passar pelo banner do Debian. A tela do carregador não faz parte desta alteração.

## Ensaio isolado de 28/12/2026

QEMU/KVM com OVMF, 1 vCPU, cota de CPU de 40%, 2 GiB de RAM e sem rede. A ISO da V1 foi aberta para leitura com overlay qcow2. O disco virtio ext4 de 256 MiB, criado com fakeroot e mke2fs -d, recebeu o rótulo RESCUE-PERSIST, persistence.conf com / union, o perfil e o menu do Kingston, .hushlogin e os módulos Python da V1. O instalador aplicou deploy na árvore rw antes da criação do disco. O teste não inclui autenticação nem chamadas de IA.

O monitor do QEMU enviou Enter e coletou quadros por 100 segundos. O fundo do GRUB continuou visível no primeiro quadro. A tela ficou preta e o primeiro quadro com o mascote surgiu aos 27,0 s. A amostragem descontínua não exclui mensagens mais curtas que o intervalo entre quadros. Os tempos descrevem este ensaio com CPU limitada.

![Mascote durante a carga](evidence/console-start.png)

## Falha reproduzida e correção

O primeiro boot exibiu o banner Debian GNU/Linux e a linha de login automático aos 75,4 s. A inspeção do live-config-getty-generator no SquashFS revelou que live-config_autologin.conf redefine ExecStart depois de 99-rescue-console.conf. A correção usa zz-rescue-console.conf apenas no tty1. O serviço inicial e o perfil têm funções separadas. O primeiro desenha a arte, o perfil chama a aplicação sem privilégios de administrador.

O instalador confere o dispositivo e recusa arquivos divergentes. O procedimento de instalação e reversão está no guia da V1. Para repetir a coleta no Kingston, configure o serial local também em scripts/kingston-vm.py, desmonte a mídia e execute na raiz do projeto com work/ disponível.

```sh
RESCUE_UEFI_ONLY=1 RESCUE_CONSOLE_TEST=1 systemd-run --user --scope -p CPUQuota=55% nice -n 15 /usr/bin/python3 -u scripts/kingston-vm.py
```

Inspecione os quadros em work/console-*/ e a resposta em work/chat-uefi-console-tools.png. O encerramento do script sozinho não valida a interface. Não publique capturas de autenticação.

## Retestes

Com cota de 55%, o segundo boot mostrou o mascote seguido das ferramentas locais. Faltava o executável do Codex na persistência de teste. O arquivo gerado por systemctl cat getty@tty1 no convidado confirmou que a configuração do projeto era a última. Para evitar habilitar o login automático se o Live o desativar, a versão final verifica se o gerador autorizou o autologin de user. Caso contrário, usa agetty convencional.

O terceiro ensaio usou um novo disco virtual de 768 MiB, sem o comando de inspeção no perfil, e o executável do Codex com SHA-256 `046cfe6da4cb02263537141873d63f8a7b457062aabc4a47d99a08c37ccec51b`. A VM não recebeu credenciais, diretórios do host nem conexão de rede.

Na terceira execução com cota de 55%, o mascote apareceu aos 19,5 s e o chat estava pronto aos 48,4 s. Não houve banner do Debian nas amostras da transição. As condições diferem entre os ensaios e não permitem inferir ganho de desempenho.

![Prompt do chat em PT-BR](evidence/console-chat.png)

O teste `make test` na árvore de publicação passou com 57 testes Python e as verificações de auditoria do Makefile. Os quatro casos de console cobrem reinstalação e remoção, conflito, link simbólico e ordem com verificação de autologin.

A terceira execução recebeu SIGTERM antes da prova de navegação. O quarto boot reutilizou o disco virtual anterior com snapshot descartável. O prompt do chat voltou a aparecer sozinho. O processo recebeu SIGTERM antes do envio de menu agendado para 75 s. A causa do sinal não foi confirmada.

Em teste separado com HOME apontando para a pasta de usuário do terceiro ensaio, `printf 'menu\n0\n' | PYTHONPATH=src /usr/bin/python3 "$HOME/.rescue-menu.py"` exibiu em ordem os prompts Você e Escolha e a instrução para voltar com rescue-menu. A navegação após o chat foi verificada localmente, sem confirmação desse comando dentro da VM.

No Kingston, somente .hushlogin foi criado nesta etapa. A instalação do serviço depende da autenticação local do Polkit. Boot da nova versão pela mídia física ainda não confirmado. Nenhuma mudança no GRUB.

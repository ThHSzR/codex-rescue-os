# 19 · Carregamento antes da persistência

28/12/2026 · Hipótese — o initramfs pode mostrar as etapas anteriores à montagem da persistência, quando o serviço do console ainda não existe.

![Carregamento no initramfs](evidence/loading-live.png)

## Reprodução

Use a ISO base já construída da V1 com SHA-256 `1ec64e011196808fd7422403830125fdf3927e1b3c6e11210680937a69477621`, Python 3.11 ou superior, dash e zstd 1.5.5. A ferramenta recusa qualquer outra base. O destino deve ser um novo arquivo. A ISO não inclui a persistência com o chat.

```sh
python3 scripts/console/loading.py outputs/rescue-os-debian-13.8.0-amd64.iso outputs/rescue-os-loading.iso
sha256sum outputs/rescue-os-loading.iso
make test
```

A ferramenta preserva os dois arquivos CPIO iniciais e altera somente o registro init do arquivo principal antes de recomprimir. O nível 5 excedeu a área disponível em 2.860.029 bytes. O nível 15 em uma thread coube. Os manifestos MD5 e SHA-256 receberam os novos valores das duas referências ao initrd. A comparação binária confirmou igualdade fora dessas três áreas, incluindo GRUB e EFI. Nenhuma partição foi movida.

## Ensaio UEFI

QEMU/KVM, OVMF, 1 vCPU limitada a 50%, 2 GiB e rede desligada. Foi usada a rotina de captura da etapa 18 com a nova ISO em leitura e um disco virtio descartável sobre a persistência de laboratório. A amostragem começou ao enviar Enter. A primeira captura preta foi aos 3,7 s, seguida por um quadro distorcido aos 4,9 s e pela arte legível aos 5,8 s. A montagem já aparecia concluída aos 15,6 s. O chat estava aberto aos 38,5 s. A tela não cobre firmware, carregador, descompressão nem a primeira troca de modo de vídeo. Tempos de uma execução, sem comparação de desempenho com mídia física.

As barras acompanham pontos reais do script de inicialização. Não há espera artificial, estimativa percentual ou processo em segundo plano. O caminho de recuperação sem splash, depuração e interrupção intencional não ativa a arte. Os testes de shell validam essas condições. Não houve ensaio Legacy nesta etapa.

Após a chegada ao chat, o processo recebeu SIGTERM antes da verificação adicional do menu e do desligamento ACPI. Não foi possível confirmar a causa. A rotina de navegação já foi validada na etapa 18 na versão anterior. A suíte da árvore de publicação passou com 60 testes Python e as verificações de auditoria.

O Kingston permaneceu na versão da etapa 18. Instalar a nova tela requer atualizar as três áreas na mídia após conferir identidade e conteúdo anterior, salvar cópia reversível e obter aprovação específica. Para desfazer o ensaio em arquivo, volte a usar a ISO original intacta.
A segunda geração passou na comparação integral com cmp contra a ISO que iniciou na VM. SHA-256 da saída experimental: `d3077151ee34dbeffe4f03bede75bc0cee3146d365400a3f2dac3be21f4f129b`.

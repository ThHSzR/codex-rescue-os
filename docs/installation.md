# Primeiro teste no Ubuntu

Este roteiro executa o inventário no sistema já instalado. Para a construção da imagem e a operação do Kingston, consulte o [guia da V1](v1.md).

1. Use uma sessão local do Ubuntu com acesso ao repositório privado. Abra um terminal na raiz do clone.
2. Confira as dependências com `command -v bash make lsblk lsusb`. No Ubuntu, os respectivos pacotes são bash, make, util-linux e usbutils. Sem lsusb, o inventário de discos continua disponível.
3. Com o Kingston desconectado, execute `make test` e depois `make audit`. Confira se o segundo comando lista os discos internos.
4. Conecte apenas o Kingston, aguarde o reconhecimento e repita `make audit`. Identifique a nova linha de disco com transporte USB e a nova entrada de armazenamento em massa na topologia.
5. Registre modelo, tamanho em bytes, porta e velocidade negociada. Se possível, repita em outra porta após ejetar o dispositivo com segurança. Não conclua a velocidade máxima do pendrive nem a taxa de leitura a partir desses valores.

## Quando interromper

Se o lsblk falhar, o inventário está incompleto. Confira se o Linux tem acesso a /sys/dev/block. Se houver dois dispositivos candidatos, registre a dúvida e repita o teste isoladamente. Nunca selecione um alvo apenas por seu nome /dev/sdX.

A auditoria não abre os discos para gravação. Verifique a política de montagem automática do Ubuntu antes de conectar mídias sensíveis. Não use este protótipo como ferramenta forense.

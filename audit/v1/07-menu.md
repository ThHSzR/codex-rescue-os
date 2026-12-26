# Menu no login local, 25/12/2026

Thiago confirmou que o boot físico anterior chegou a user@debian. A CLI exigia chamada manual. O perfil persistente foi copiado para .profile.pre-rescue e recebeu a chamada do menu em tty1. A ISO original não foi regravada.

PASSOU em QEMU/KVM com o Kingston real em leitura via UDisks2 e escrita descartável. Em UEFI e BIOS, após selecionar a entrada padrão, o menu apareceu sem comando no shell. A opção 1 mostrou diagnóstico e persistência. Ver evidence/menu-*.png. Os testes Bash de inventário e os quatro testes Python passaram com make test na árvore integrada.

A validação após a atualização ainda não incluiu reinicialização física do Note. A interface usa texto e a CLI local. Não há agente de IA conectado.

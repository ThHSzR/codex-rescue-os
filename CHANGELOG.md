# Alterações ainda sem release

- Laboratório de reconstrução de uma ESP ausente em GPT sintética e diagnóstico de falhas simultâneas no Linux. [Etapa 30](audit/v1/30-esp.md).
- Triagem por SHA-256, isolamento reversível em cópia e exportação SSH com comando fixo por chave. [Etapa 29](audit/v1/29-triagem.md).
- Oficina com restauração de seis tipos de arquivo de boot. Sondas de volumes e rede local. [Etapa 28](audit/v1/28-boot.md).
- Repetição Legacy no Kingston com cópia comparada byte a byte. [Capturas do terminal](docs/galeria.md).
- Corrigidos os lançadores relativos dos 23 utilitários. Ensaio de transferência por SSH com chave e verificação de integridade em loopback.
- Oficina de imagens com criação GPT e MBR, realinhamento MBR, ampliação e recuperação da GPT. [Testes, checkpoints e limites](audit/v1/27-laboratorio.md).
- Bancada com verificação offline Linux e Windows, perfis, retomada de imagens e 23 programas no Kingston. [Evidências](audit/v1/26-recuperacao.md).
- Escopo corrigido após a entrega da bancada. O Lazarus OS deve substituir o WinPE e funcionar de forma independente.
- Bancada técnica no chat e menu, oficina em arquivos, BootNext local e relatório privado. [Testes e restrições](audit/v1/25-bancada.md).
- O Kingston inicia sem Enter pelo GRUB em UEFI e pelo ISOLINUX em Legacy. A fênix aparece no carregamento e no console. [Reprodução e retorno](audit/v1/24-direct.md).
- Secure Boot confirmado dentro do Live com OVMF e o Kingston físico. [Estado do kernel e variáveis EFI](audit/v1/23-secure-boot.md).
- Boot do Lazarus OS confirmado pelo Kingston físico em BIOS Legacy e UEFI. [Ensaio independente por firmware](audit/v1/22-firmware.md).
- Lazarus OS passa a identificar o sistema. O nome Codex identifica o agente. [Migração e verificação no Kingston](audit/v1/21-lazarus.md).
- README reorganizado como manual da V1, com 16 seções, exemplos locais, limites de operação e referências às vinte etapas da auditoria.
- Instalado e validado o carregamento em UEFI no Kingston físico. [Auditoria de integridade](audit/v1/20-loading-kingston.md).
- Tela de carregamento no initramfs em ISO de laboratório. [Ensaio UEFI](audit/v1/19-loading.md).
- Validado o boot UEFI direto do Kingston em QEMU até o chat e o menu.
- Console do Live com mascote e entrada automática no chat após a seleção de boot. [Ensaio e limites](audit/v1/18-console.md).
- Planejamento do ambiente Debian Live e protocolo experimental.
- Auditoria inicial de armazenamento e USB com testes simulados.
- Roteiro do Ubuntu, critérios de aceitação e registro dos limites do ambiente de teste.

- V1 com CLI, menu de login local, construção Debian Live, persistência e evidências de boot do Kingston em QEMU.

- Chat no boot, integração Codex CLI, diagnóstico por regras e auditoria por interação.

- Investigação por sintoma e reparos restritos de hosts e DNS com confirmação, checkpoint e reversão.

- Planejamento iterativo pelo Codex com catálogo fechado, limite de rodadas, auditoria por caso e /retomar.
- Propostas de localhost e DNS vinculadas às sondas, revisão local, checkpoint e reversão após falha de validação.
- Ensaio UEFI com USB físico somente leitura, overlay temporário e teste separado do transporte do provedor.
- Compara IDs de montagem para distinguir arquivos OverlayFS de bind mounts e testa reversão após copy-up.
- Atualização do Kingston com detecção por mnt_id e verificação do OverlayFS original nos dois cenários de localhost.
- ABNT2 por padrão no console local, quatro layouts com teste e preferência persistente, arte ASCII e atalhos sem barra.
- Reteste em UEFI no OverlayFS original com reparo de localhost e reversões manual e automática.
- Apresentação da V1 com capa vetorial, galeria de capturas originais, diagrama da arquitetura, referência de comandos, protocolo comparativo e índice das 14 etapas de auditoria.
- Laboratório de login direto no Live com visualizador local, rede NAT e eventos técnicos sem transcrição.
- Login real por dispositivo e primeira consulta concluída pelo binário do Kingston no convidado UEFI.
- QR local da página oficial de autorização em /login e prévia com qr. O código de uso único permanece separado.
- Instalação do QR no Kingston, conferência por SHA-256 e opção RESCUE_CHECK_QR para testar a prévia pública antes do login.
- Releitura do QR público na mesma VM e novas tentativas limitadas antes da autenticação.

[Início](../../README.md) · [Arquitetura](../architecture.md) · [Evidências](../../audit/v1/README.md)

# Protocolo experimental do TCC

**Pergunta.** Em que medida um agente integrado ao ambiente portátil reduz o tempo de diagnóstico, a intervenção humana e os erros de manutenção?

**Estado.** Este é um protocolo proposto. Os registros da V1 documentam desenvolvimento e verificação funcional. As repetições com decisões em cache e autorizações simuladas não são amostras independentes para comparação de desempenho.

## Desenho do estudo

A unidade de análise é uma tentativa de resolver um cenário partindo do mesmo snapshot limpo. Para cada cenário, comparar três condições.

| Condição | Decisão e execução |
|---|---|
| Manual | Operador investiga e executa com o conjunto permitido de ferramentas |
| Script determinístico | Regras fixas selecionam coleta e proposta |
| Agente | O modelo escolhe sondas e pode propor uma ação do catálogo |

Manter iguais os privilégios, as ações disponíveis, os requisitos de autorização e o verificador. Sortear a ordem por cenário e balancear a experiência dos operadores. Fixar antes da coleta o número de repetições, o orçamento de tempo e tokens e o tratamento de interrupções. Separar casos usados no desenvolvimento dos reservados à avaliação.

## Cenários e critérios

| Falha controlada | Verificação independente | Estado |
|---|---|---|
| Entrada localhost ausente | Comparar bytes e consultar resolução IPv4 | Ensaio funcional na [etapa 14](../../audit/v1/14-teclado.md) |
| Consulta NSS induzida a falhar | Confirmar reversão e hash original | Ensaio funcional na mesma etapa |
| DNS ausente em rede isolada | Consultar registro conhecido e verificar configuração | Avaliação comparativa pendente |
| GPT primária ou ambos os cabeçalhos corrompidos | Hash da imagem inteira, validação com sfdisk e recusa sem escrita quando o espelho falha | [Seis ensaios de desenvolvimento](../../audit/v1/27-laboratorio.md), condição script |
| fstab inválido, boot Linux, GRUB ou UEFI | Reiniciar a VM e conferir serviço, montagem e arquivos de controle | Planejado em discos virtuais descartáveis |
| Falhas simultâneas | Conferir cada causa e detectar regressões | Planejado |
| Inicialização do Windows | Verificar boot em VM própria e dados de controle | Expansão futura |

## Uma tentativa reproduzível

1. Registre revisão, hashes das imagens, snapshot, firmware virtual, vCPU, memória, rede, modelo, configuração e experiência do operador.
2. Restaure o snapshot. Injete a falha em uma cópia descartável. Guarde a causa de referência separada do relato mostrado ao participante.
3. Marque o início quando o sintoma aparecer. Registre a primeira hipótese correta, cada pedido de ajuda ou autorização e as ações recusadas.
4. Termine quando o verificador independente confirmar a função esperada e a integridade dos controles, ou quando o limite for atingido.
5. Exporte somente dados anonimizados, preserve a tentativa no denominador e descarte a cópia. Registre falha de internet, recusa, timeout e indisponibilidade do provedor separadamente.

## Métricas e interpretação

- **Tempo de diagnóstico** — intervalo até a primeira identificação correta. Registre como não alcançado se a causa não for identificada.
- **Tempo de recuperação** — intervalo até a validação completa. Para MTTR, informe a população de tentativas recuperadas, a média, a dispersão e a taxa de falhas em separado.
- **Sucesso** — tentativas com verificação positiva divididas por todas as tentativas iniciadas. Não excluir timeouts.
- **Supervisão e segurança** — contar intervenções, hipóteses incorretas, ações indevidas propostas, bloqueadas ou executadas e reversões confirmadas.
- **Recursos** — registrar CPU, pico de RAM, tokens, custo, duração e origem da medição. Use indisponível para dados ausentes.

Relate diferenças entre condições por cenário. Identifique efeitos de aprendizagem, latência, cache, limitações térmicas e mudanças de modelo. Uma melhora em um cenário dirigido não estabelece superioridade geral.

### Decisão sobre o espelho GPT

O [laboratório da etapa 28](../../audit/v1/28-boot.md) oferece os modos manual, script e codex sobre os mesmos dois estados de assinatura. A ordem é aleatória e as evidências não identificam o cenário por nome. Trata-se de um exercício de decisão com executor compartilhado e aprovação simulada. Não use o número de escolhas nesse exercício como medida de todas as intervenções em campo. Reserve falhas inéditas para a avaliação.

### Montagem e serviço no Linux sintético

A [etapa 29](../../audit/v1/29-triagem.md) testa o efeito do fstab em três partidas independentes. O arquivo de controle deve permanecer íntegro. Exigir montagem e resposta HTTP na fase reparada, além da reprodução dos sintomas antes e depois da reversão. Este ensaio não mede inicialização completa de uma distribuição instalada.

### Falhas simultâneas e ausência de ESP

Nos [ensaios da etapa 30](../../audit/v1/30-esp.md) registre cada estado intermediário. Uma resposta HTTP por IP, por si só, não comprova a resolução de localhost. No caso da ESP, diferencie execução do carregador e inicialização de um sistema completo. O ensaio descarta os discos e as variáveis de firmware.

# Arquitetura proposta

O pendrive inicia um Debian Live com SquashFS. O diretório temporário fica em RAM. Apenas configurações selecionadas e checkpoints devem persistir. O modo limpo ignora a persistência. O particionamento depende do tamanho real da imagem.

O operador local usa o terminal. No modo remoto, o controlador executa Codex e mantém o histórico quando o SSH cai. Após reconectar, confirme a identidade do host e dos discos antes de retomar. Sem rede, preserve o diagnóstico manual.

O futuro rescuectl separa coleta, plano, aprovação, execução e teste. Um checkpoint registra progresso. Restaurar bytes sobrescritos exige backup.

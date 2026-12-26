# 16 — Acesso à página de login pelo celular

26/12/2026. Hipótese — um QR estático reduz a digitação do endereço sem transportar credenciais. O Codex CLI instalado indicou https://auth.openai.com/codex/device em um teste isolado com diretório temporário. Nenhum código de dispositivo foi guardado. O [fluxo de autorização oficial](https://learn.chatgpt.com/docs/auth) continua exigindo a ação do titular no navegador.

O comando qr exibe a prévia sem iniciar login. /login mostra o QR quando há espaço e chama o fluxo original de autenticação por dispositivo. O QR não recebe entrada do modelo, do usuário ou do processo autenticador. Se o provedor mudar o endereço, compare com o link mostrado pelo CLI e atualize a matriz e o PNG juntos.

## Verificação

- PASSOU — 51 testes Python, incluindo reconstrução de módulos, saída sem TTY e prévia em 80 × 25. Veja evidence/qr-tests.txt.
- PASSOU — qrencode 4.1.1 gerou o mapa com margem de quatro módulos e correção M. ZBar decodificou o PNG e uma reconstrução dos glifos em duas linhas de pixels por célula. Ambos devolveram exatamente a URL acima.
- Limite — a reconstrução testa a matriz ideal. A fonte do console, o brilho e a câmera influenciam a leitura. A etapa 15 validou o login por código antes desta alteração.

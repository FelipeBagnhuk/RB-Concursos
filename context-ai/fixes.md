# Registro de Fixes

Este arquivo registra os ajustes solicitados para o site. Cada item deve descrever a solicitação, os arquivos alterados, os testes executados e eventuais pendências.

## Fix 001 - Nome e logo do site

- **Solicitação:** substituir a marca "Rota Pública" por "RB Concursos" e usar a nova logo PNG sem fundo de `frontend/imagens/logo.png`.
- **Alterações:** atualizar título, texto acessível e rodapé; exibir a logo no cabeçalho e rodapé; disponibilizar uma rota Flask para servir arquivos da pasta `frontend/imagens`.
- **Arquivos alterados:** `frontend/app.py`, `frontend/templates/index.html`, `frontend/static/styles.css`, `frontend/tests/test_app.py`.
- **Teste e resultado:** `python -m unittest discover -s tests -v` executado em `frontend/`; 7 testes passaram. Inclui verificação do nome na página e da rota `/imagens/logo.png` com conteúdo PNG e MIME `image/png`.
- **Pendências:** o link de contato ainda usa o endereço provisório `contato@rotapublica.com.br`; substituir quando o e-mail oficial for informado.

## Fix 002 - Ampliar logo sem aumentar o header

- **Solicitação:** aumentar a logo do header sem aumentar a altura do header.
- **Alterações:** largura da logo ajustada de 148 para 176 px no desktop e de 124 para 142 px em telas móveis; as alturas do header permanecem fixas em 82 px e 69 px, respectivamente.
- **Arquivos alterados:** `frontend/static/styles.css`.
- **Teste e resultado:** verificado no navegador em viewports de 1280 px e 375 px. O header mediu 82 px no desktop e 69 px no mobile; a logo mediu 176 px e 142 px de largura, respectivamente.
- **Pendências:** nenhuma para este ajuste.
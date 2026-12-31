# Progresso do Projeto

Este arquivo registra o andamento futuro das etapas definidas em `workflow.md`. Atualize-o após executar os testes de cada etapa; não marque uma etapa como concluída sem registrar os resultados e as pendências.

## Estado atual

- Etapas do workflow concluídas: etapa 4 (implementação do frontend demonstrativo).
- Testes executados: 23 testes automatizados passaram com `ResourceWarning` tratado como erro; CRUD, persistência, pedidos individuais, checkout demonstrativo, entrega protegida e contatos WhatsApp testados.
- Pendências: implementar login/autorização antes de qualquer publicação externa; liberar PDFs somente após confirmação de pagamento; definir checkout real, dados de produção e integração com o backend separado.

## Registro de execução - 2026-11-03

### Fix 001: Nome e logo do site

- **Implementação:** marca alterada para RB Concursos no título, cabeçalho e rodapé; logo PNG exibida e servida pela aplicação Flask.
- **Testes executados:** `python -m unittest discover -s tests -v` no diretório `frontend/`; 7 testes passaram. No navegador, as duas imagens carregaram corretamente (676 px de largura original).
- **Pendência:** substituir o endereço provisório de contato antigo quando o e-mail oficial for informado.

### Fix 002: Ampliar logo sem aumentar o header

- **Implementação:** largura da logo aumentada para 176 px no desktop e 142 px no mobile; alturas dos headers mantidas em 82 px e 69 px.
- **Teste executado:** verificação de dimensões no navegador em viewports de 1280 px e 375 px; valores observados corresponderam aos esperados.
- **Pendências:** nenhuma para este ajuste.

### Etapa 4: Implementação do frontend - Concluída para o protótipo

- **Implementação:** criada uma aplicação Flask em `frontend/app.py`, com classes para o modelo `Concurso`, serviço `CatalogoConcursos` e views HTTP. A página principal é renderizada por template e o catálogo é servido por `GET /api/concursos`, com filtros de busca e cidade. A interface inclui landing page responsiva, seis registros demonstrativos, estado sem resultados, mensagem de erro de rede, menu móvel e diálogo que informa que a compra ainda não está integrada.
- **Execução local:** instalar dependências com `python -m pip install -r requirements.txt` no diretório `frontend/` e iniciar com `python app.py`. O servidor de desenvolvimento foi iniciado em `http://127.0.0.1:8000`.
- **Testes automatizados:** `python -m unittest discover -s tests -v` executado em `frontend/`; resultado: 6 testes passaram. Cobertura dos testes: busca sem diferenciar maiúsculas, combinação de filtros, ausência de resultados, renderização da página e respostas de API.
- **Validação no navegador:** a página abriu em `http://127.0.0.1:8000/`; a busca por `Joinville` mostrou somente o concurso correspondente; o CTA abriu o diálogo demonstrativo. Em viewport móvel de 375 px, a largura do documento também foi 375 px, sem rolagem horizontal. A composição visual foi conferida na captura do navegador.
- **Diagnósticos:** nenhuma ocorrência reportada pelo VS Code para os arquivos do frontend.
- **Pendências:** dados e preços são fictícios; não há checkout, autenticação ou backend separado integrado. A API Flask atual é somente uma base demonstrativa e usa dados em memória. O servidor está rodando localmente em `127.0.0.1:8000` para avaliação.

## Registro de execução - 2026-11-12

### Tela de detalhes do material

- **Implementação:** o link “Ver material” agora abre uma página própria em `/materiais/<nome>`. A tela apresenta os dados já existentes no catálogo (órgão, cargo, localidade, status e formato PDF), preserva a identidade visual do site e contém uma área reservada para futuras opções de compra, sem iniciar checkout nem apresentar novas condições comerciais. Materiais inexistentes retornam 404. Os links dos cards renderizados inicialmente e dos cards criados após filtros apontam para essa rota.
- **Testes automatizados:** `python -m unittest discover -s tests` executado em `frontend/`; resultado: 9 testes passaram, incluindo a renderização dos detalhes e o retorno 404 para material inexistente.
- **Validação no navegador:** clique no primeiro card do catálogo abriu os detalhes de “Prefeitura de Quatro Barras”; a home e essa página responderam com HTTP 200.
- **Pendências:** conteúdo aprofundado e opções reais de compra serão definidos e implementados em etapa futura, junto ao checkout.

### Painel administrativo local

- **Implementação:** adicionado o botão “Painel administrativo” ao header. O painel permite cadastrar, listar, editar e excluir concursos, incluindo nome, cidade, UF, cargo, status e preço demonstrativo. O catálogo agora persiste em SQLite em `frontend/instance/concursos.sqlite3`; bancos novos recebem os registros de demonstração uma única vez. A pasta `frontend/instance/`, que contém o banco e os anexos, foi adicionada ao `.gitignore`.
- **Anexos PDF:** o formulário aceita PDF opcional de até 25 MB. O backend valida extensão e assinatura `%PDF-`, gera nome aleatório e armazena em `frontend/instance/private_pdfs/`, fora da pasta pública `static/`. A listagem informa se há anexo, mas não expõe o nome/caminho; não existe rota pública de download nem entrega pós-pagamento nesta etapa. Substituir ou excluir o concurso remove o anexo anterior.
- **Proteções provisórias:** rotas `/admin` aceitam somente conexões loopback e operações de escrita exigem token CSRF. Não há login, senha, varredura antivírus ou autorização de compra; essas proteções locais não tornam o painel apropriado para publicação em rede.
- **Testes automatizados:** `python -W error::ResourceWarning -m unittest discover -s tests -v` executado em `frontend/`; 18 testes passaram sem avisos. Cobertura adicional: persistência ao reabrir o banco, não resemeadura após exclusão de todos os registros, CRUD, duplicidade e campos inválidos, CSRF, bloqueio de IP remoto, assinatura/extensão inválidas, limite de upload, privacidade, substituição, preservação e remoção de anexos.
- **Validação no navegador:** botão do header abriu o painel; os seis concursos persistidos foram listados; formulário de cadastro abriu corretamente. Painel e formulário foram verificados em viewport móvel de 375 px, com largura do documento igual à largura útil do viewport e sem rolagem horizontal.
- **Execução local:** iniciar com `python app.py` em `frontend/`; painel em `http://127.0.0.1:8000/admin`.
- **Pendências:** implementar autenticação e autorização administrativa antes de expor a aplicação; adicionar rota de entrega protegida que confira o pagamento aprovado; definir checkout e proteção/backup dos arquivos para produção. O painel continua sem autenticação por requisito do protótipo local.

### Sistema de pagamento demonstrativo e contatos WhatsApp - 2026-11-19

- **Checkout por concurso:** cada material mantém seu próprio preço no SQLite e cria um pedido individual com `concurso_id`, e-mail, valor congelado no momento da compra, status e token privado de entrega. Antes do redirecionamento ao provedor, a única informação solicitada ao usuário é o e-mail.
- **Estado atual do pagamento:** o checkout local está ativo como demonstração, sem cobrança real. A tela de status permite simular uma aprovação local e é esta transição que libera o link protegido do PDF. O webhook PicPay retorna 501 com `not_configured`; o sistema não interpreta nem aprova pagamentos externos nesta fase.
- **Integração futura do PicPay:** criado o modelo `.env.local.example` na raiz do projeto e o carregador espera `.env.local`, ignorado pelo Git. As variáveis previstas são `PICPAY_ENABLED`, `PICPAY_TOKEN`, `PICPAY_SELLER_TOKEN`, `PICPAY_API_URL`, `PICPAY_CALLBACK_URL` e `DEMO_PAYMENT_APPROVAL`. Os valores devem ser preenchidos apenas fora do repositório.
- **Entrega do PDF:** o arquivo continua privado em `frontend/instance/private_pdfs/` e só é entregue pela rota `/entregas/<token>` a pedidos com status `aprovado`. Pedido pendente recebe 403. Como o PDF não está anexado ao primeiro concurso em ambiente real, a verificação visual da aprovação redirecionou corretamente para 404 por ausência de arquivo.
- **Fix WhatsApp:** substituído o contato e-mail no bloco final “Fale conosco” por dois links externos sem números visíveis no texto: `WhatsApp 1` direciona a `5541985061288` e `WhatsApp 2` direciona a `5541995029817`, ambos com abreviação `wa.me` e abertura em nova aba.
- **Testes:** suíte ampliada executada em modo estrito com `-W error::ResourceWarning`; 23 testes passaram. Cobertura nova: checkout com e-mail único, validação de e-mail, pedido com preço individual, bloqueio da entrega pendente, aprovação demonstrativa, entrega após aprovação, webhook não configurado e dois links WhatsApp corretos sem números como texto visível.
- **Validação no navegador:** checkout do primeiro concurso exibiu R$ 39,80 e criou pedido vinculado ao e-mail informado; status pendente apareceu com botão de simulação local. A aprovação direcionou à entrega que retornou 404 por ausência de PDF nesse registro real. Os dois WhatsApp foram confirmados no endereço `wa.me` e os layouts mobile e desktop não apresentaram overflow.
- **Pendências:** configurar credenciais PicPay, criar a chamada HTTP/autenticação do checkout real, validar assinatura do webhook e o status definitivo enviado pelo provedor, adicionar expiração/consulta de pedidos e impedir publicação de PDF sem aprovação. Implementar login/autorização administrativa antes de expor o painel.

## Registro de etapas

| Etapa | Estado | Implementação/decisões | Testes executados e resultados | Pendências | Data |
|---|---|---|---|---|---|
| 1. Levantamento e planejamento | Não iniciada | - | - | Registrar arquitetura e critérios de aceite | - |
| 2. Preparação da estrutura e ambiente | Não iniciada | - | - | Aguardando etapa 1 | - |
| 3. Implementação do backend | Não iniciada | - | - | Aguardando etapa 2 | - |
| 4. Implementação do frontend | Concluída para protótipo | Landing page Flask, catálogo, detalhes, painel local, checkout demonstrativo e links WhatsApp | 23 testes passaram; painel, checkout, status, entrega protegida e WhatsApp verificados no navegador; viewport móvel sem overflow horizontal | Implementar autenticação, PicPay real, webhook confiável e integração com dados/backend reais | 2026-11-19 |
| 5. Integração e validação ponta a ponta | Não iniciada | - | - | Aguardando etapas 3 e 4 | - |
| 6. Revisão, documentação e preparação de entrega | Não iniciada | - | - | Aguardando etapa 5 | - |

### Persistência e preparação para Render - 2026-11-24

- **Snapshot local versionado (plano original):** o banco `frontend/instance/concursos.sqlite3` e os PDFs `frontend/instance/private_pdfs/` foram separados do `.gitignore` para permitir commits. A decisão de publicação pública registrada em 2026-12-02 substitui esse plano: esses dados não serão enviados ao GitHub.
- **Persistência no Render:** adicionados `render.yaml` e `Procfile`, com diretório persistente `/var/data`, banco `/var/data/concursos.sqlite3` e PDFs `/var/data/private_pdfs`. O painel publicado grava nesse disco persistente.
- **Sincronização:** na inicialização, alterações locais presentes no snapshot Git são copiadas/atualizadas no disco persistente; exclusões locais pelo painel local são refletidas no Render. Recursos criados diretamente no Render permanecem no disco entre reinícios, mas não são exportados automaticamente para o GitHub.
- **Limitação importante:** para adicionar material pela edição local e fazê-lo chegar ao Render por commit, é necessário executar o cadastro/upload pelo `localhost:8000` e incluir o banco e os PDFs no commit. Para mudanças feitas no Render, o caminho correto é usar o disco persistente; não existe ainda exportação reversa automática Render -> GitHub.
- **Pendente:** autenticação administrativa e decisão sobre backup/exportação reversa antes da publicação externa.

## Preparação para publicação pública do código - 2026-12-02

- **Decisão de publicação:** o repositório público conterá somente código, configuração de exemplo e documentação. O banco SQLite, os PDFs privados, arquivos de ambiente e caches locais não serão versionados.
- **Proteção no Git:** `.gitignore` agora exclui `instance/`, `private_pdfs/`, bancos SQLite, arquivos `.env` (mantendo `.env.local.example`) e artefatos Python gerados.
- **Escopo:** publicar o código não significa implantar a aplicação. O painel ainda não tem autenticação e não deve ser exposto publicamente até essa pendência ser resolvida.
- **Validação:** `python -W error::ResourceWarning -m unittest discover -s tests -v`, executado em `frontend/`; 25 testes passaram.

## Deploy

Objetivo desta etapa: colocar o protótipo disponível no Render para uso e avaliação. Nesta primeira versão, o deploy não habilita pagamentos reais nem transforma o painel administrativo em uma área pública segura.

### Passos obrigatórios

- [ ] Confirmar que o repositório foi enviado ao GitHub com o código atual, o `render.yaml`, o `Procfile`, o `frontend/requirements.txt` e o novo `.gitignore`.
- [ ] Garantir que banco, PDFs privados, arquivos `.env` e credenciais não estejam versionados.
- [ ] Criar um novo Web Service no Render ligado ao repositório.
- [x] Deixar declarados no Blueprint o runtime Python e o comando de build `pip install -r frontend/requirements.txt`.
- [x] Deixar declarado o comando de inicialização `gunicorn --chdir frontend app:app --bind 0.0.0.0:$PORT`.
- [x] Deixar declarado o disco persistente em `/var/data`, com 1 GB, e os caminhos `DATABASE_PATH=/var/data/concursos.sqlite3` e `PRIVATE_PDF_FOLDER=/var/data/private_pdfs`.
- [x] Configurar `SECRET_KEY` com `generateValue: true` no Blueprint; o valor só será gerado pela conta Render ao criar/aplicar o serviço.
- [x] Declarar `PICPAY_ENABLED=false` e `DEMO_PAYMENT_APPROVAL=false` no Blueprint.
- [ ] Não configurar neste primeiro deploy credenciais reais de PicPay, SMTP ou Google Drive.
- [ ] Fazer o primeiro deploy e acompanhar os logs de build e inicialização.
- [ ] Confirmar que a página inicial abre por HTTPS no endereço fornecido pelo Render.
- [ ] Confirmar que os concorrentes demonstrativos são exibidos sem erros.
- [ ] Confirmar que o painel `/admin` fica bloqueado por acesso externo e não libera operações públicas.
- [x] Validar localmente o CRUD e os uploads; a aplicação sem banco versionado inicializa o catálogo demonstrativo automaticamente.
- [ ] Reiniciar o serviço no Render e verificar se os dados já preparados persistiram no disco.
- [ ] Confirmar o funcionamento de uma entrega protegida somente quando houver um PDF de teste preparado no ambiente publicado.
- [ ] Confirmar que o PDF não pode ser aberto por uma URL pública direta.
- [ ] Confirmar que o endereço público da página funciona em celular e desktop.
- [ ] Verificar os logs após a carga inicial e corrigir erros impeditivos de inicialização ou rota.

### Execução local - 2026-12-30

- **Preparação:** `render.yaml` agora declara explicitamente PicPay e aprovação demonstrativa desligados. A `SECRET_KEY` segue gerada pelo Render; nenhuma credencial de produção foi adicionada ao repositório.
- **Higiene do Git:** `.gitignore` cobre banco, `frontend/instance/`, ambientes locais e caches. O banco, o PDF privado e o bytecode foram removidos da árvore versionada e do histórico reescrito para esta publicação.
- **Estado remoto:** antes destas alterações, `main` local e `origin/main` apontavam para `4c55526`, que rastreava o banco, o PDF privado e caches. A publicação substitui esse histórico por um commit raiz sem esses arquivos; cópias, forks e clones antigos não são alterados por essa operação.
- **Testes executados:** após instalar as dependências declaradas, `python -W error::ResourceWarning -m unittest discover -s tests -v` em `frontend/`; 26 testes passaram. Inclui CRUD, upload, persistência SQLite, bloqueio remoto do painel, rota direta de PDF inexistente e novo teste confirmando que a configuração de produção rejeita a aprovação demonstrativa.
- **Validação do repositório:** `git check-ignore` confirmou as regras para banco, PDFs e caches; os arquivos locais foram preservados. `git diff --check` apontou apenas o marcador CRLF do checkout Windows nas linhas adicionadas; não foram encontrados espaços finais intencionais.
- **Limite da execução:** não foi possível criar/operar o Web Service, acessar logs/URL pública ou reiniciar o serviço porque não há sessão/credenciais do Render disponíveis.

### Correção do build no Render - 2026-12-31

- **Causa:** o log mostra que o serviço tentou executar `pip install -r requirements.txt` na raiz do repositório, mas as dependências estavam declaradas somente em `frontend/requirements.txt`. O `render.yaml` já define o comando compatível com a estrutura atual; serviços configurados manualmente no painel podem continuar usando o comando antigo.
- **Correção compatível:** adicionado um `requirements.txt` na raiz que inclui `frontend/requirements.txt`, mantendo uma única lista de dependências. Assim, tanto o comando antigo `pip install -r requirements.txt` quanto o comando declarado no Blueprint funcionam sem duplicar versões.
- **Após publicar:** executar novo deploy no Render. Se o painel ainda mostrar uma configuração diferente da declarada em `render.yaml`, sincronizar/aplicar o Blueprint e confirmar o Build Command como `pip install -r frontend/requirements.txt`; o Start Command é `gunicorn --chdir frontend app:app --bind 0.0.0.0:$PORT`.

### Compatibilidade do comando de inicialização no Render - 2026-12-31

- **Causa observada nos logs:** o build passou, mas o serviço iniciou com `gunicorn app:app` na raiz do repositório. O módulo principal está em `frontend/app.py`, então esse comando não encontrava o módulo `app`. O `render.yaml` e o `Procfile` já especificam `gunicorn --chdir frontend app:app --bind 0.0.0.0:$PORT`, indicando que o serviço Render ainda está usando um Start Command manual diferente do Blueprint.
- **Correção compatível:** adicionado um `app.py` na raiz que reexporta a mesma instância Flask de `frontend.app`. Isso resolve o erro de importação caso o serviço ainda execute `gunicorn app:app`, sem duplicar a aplicação.
- **Configuração necessária para servir tráfego:** sincronizar o serviço com o Blueprint ou definir no painel o Start Command `gunicorn --chdir frontend app:app --bind 0.0.0.0:$PORT`. O comando mostrado nos logs não especifica o bind/porta exigidos pela configuração do Render.

### Limitações conhecidas neste primeiro deploy

- O painel administrativo não possui login e pode permanecer visualmente como demonstrativo somente em cenário controlado.
- O checkout continua demonstrativo e não deve processar cobranças reais.
- O webhook do PicPay não está configurado e deve permanecer fora do fluxo ativo.
- O ambiente publicado não representa a versão final de segurança e entrega.
- O banco e os PDFs precisam de backup manual até implementar um procedimento automatizado.
- Alterações feitas diretamente no painel do Render podem não voltar automaticamente para o GitHub.

### Critério mínimo de conclusão

O deploy pode ser considerado funcional quando a página abre no Render, os concursos são exibidos, o catálogo pode ser usado, o `/admin` bloqueia acesso externo, o banco sobrevive a um reinício e os PDFs privados não possuem rota pública.
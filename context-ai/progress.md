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

## Upload de arquivos usando o "Google Drive Pessoal via credenciais **OAuth 2.0** no Google Cloud Console"

### Objetivo e decisão de escopo

Implementar o envio de PDFs pelo formulário administrativo para uma conta pessoal do Google Drive, sem depender de disco persistente no Render gratuito e sem implementar pagamentos reais. Ao salvar o formulário, o backend deve criar uma pasta privada para o concurso, enviar o PDF, persistir a associação concurso-arquivo e disponibilizar o concurso no catálogo. O cadastro não deve exigir sincronização manual posterior.

Como o sistema atual usa SQLite, que não é persistente no Render gratuito, o Drive também será a fonte persistente do catálogo pequeno: um arquivo privado `catalogo.json` guardará os dados dos concursos e os IDs das pastas e PDFs. A aplicação poderá reconstruir um banco SQLite local temporário a partir desse catálogo ao iniciar. O SQLite não será tratado como fonte de verdade. O manifesto e os PDFs serão criados pela própria aplicação no Drive; a implementação deve usar o escopo OAuth mais restrito adequado (`drive.file`) e não tornar arquivos públicos.

**Fora do escopo desta etapa:** checkout ou confirmação de pagamento reais, webhook, autenticação administrativa completa e migração para banco pago. Um botão de aprovação demonstrativa pode ser usado somente em desenvolvimento/teste para validar a leitura e entrega do PDF do Drive; deve continuar desativado em produção. O painel atual bloqueia conexões remotas por loopback: até existir uma forma segura de autorização administrativa, os testes de formulário devem ser locais. Não remover essa restrição nem expor as rotas administrativas sem proteção.

### Etapas da implementação pela IA agente

1. [x] **Definir e documentar o contrato de configuração OAuth.** Adicionar as dependências oficiais necessárias e usar `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET` e `GOOGLE_OAUTH_REFRESH_TOKEN`. Documentar nomes e exemplos vazios, sem inserir credenciais. O arquivo local com valores reais permanece ignorado pelo Git.
2. [x] **Implementar autorização OAuth Installed App para uso local.** Usar `InstalledAppFlow` com porta loopback dinâmica, proteção state/PKCE, escopo offline e consentimento; restringir o botão de conexão ao loopback e proteger o POST com CSRF. Guardar o refresh token localmente sem exibi-lo ou registrá-lo. Tratar falhas OAuth e tokens revogados/expirados explicitamente.
3. [ ] **Implementar armazenamento privado no Drive.** Criar a pasta raiz da aplicação e, para cada concurso, uma subpasta nomeada com o concurso; enviar o PDF usando upload resumível. Registrar IDs do Drive, não depender de nome editável para localizar arquivos. Não conceder permissão pública nem salvar URL pública de download.
4. [ ] **Persistir catálogo e associação no Drive.** Criar/atualizar `catalogo.json` com os campos do concurso e IDs da pasta/arquivo. Ao iniciar, carregar o manifesto e reconstruir o cache SQLite. Se o Drive estiver indisponível ou o manifesto não puder ser validado, informar erro e não substituir o catálogo por uma lista vazia nem resemear dados demonstrativos sobre os dados existentes.
5. [ ] **Ligar o formulário administrativo ao fluxo.** Validar os campos e o PDF; concluir upload e persistência do manifesto antes de informar sucesso e exibir o novo concurso. Tratar substituição e exclusão sem deixar referências quebradas; lidar com falha parcial (por exemplo, PDF enviado, mas manifesto não atualizado) com limpeza/recuperação e mensagem explícita.
6. [ ] **Testar a leitura/entrega sem pagamento real.** Adicionar ou adaptar uma simulação de aprovação disponível apenas em desenvolvimento/teste. Depois da simulação, o backend deve ler do Drive o ID associado ao concurso e transmitir o PDF pelo servidor, mantendo o arquivo privado. A configuração de produção continua com `DEMO_PAYMENT_APPROVAL=false`; nenhum pagamento real será criado ou confirmado.
7. [ ] **Validar e registrar resultados.** Criar testes automatizados para upload e falhas do adaptador, associação persistida após reiniciar a aplicação, reconstrução do catálogo, substituição/exclusão, falha OAuth/Drive, ausência de exposição pública e entrega simulada. Fazer também um teste manual controlado com a conta pessoal e o Drive reais; registrar comandos, resultados e pendências neste arquivo.

**Contrato de configuração:** as dependências declaradas em `frontend/requirements.txt` incluem `google-auth`, `google-auth-oauthlib`, `google-api-python-client`, `oauthlib` e `requests`. O modelo `.env.local.example` contém somente as variáveis vazias necessárias ao OAuth do Google: `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET` e `GOOGLE_OAUTH_REFRESH_TOKEN`. O arquivo real `.env.local` é ignorado pelo Git e não deve ser compartilhado.

**Verificação da etapa 1 (2027-01-02):** `python -m pip install -r frontend/requirements.txt` concluiu; `python -m unittest discover -s tests -v` executado em `frontend/` passou nos 26 testes existentes; `.env.local` foi confirmado como ignorado pelo Git. Nenhum segredo foi incluído no repositório.

**OAuth Web anterior (2027-01-02, substituído):** a primeira implementação usava callback Flask fixo em `/oauth/google/callback` e uma credencial OAuth Web. A aprovação no Google funcionou, mas a troca do código falhou com `invalid_grant`; esse fluxo e sua URI fixa foram removidos.

**OAuth Installed App implementado (2027-01-02):** o POST `/admin/google-drive/connect` continua protegido por CSRF e restrito ao loopback. Ele usa `InstalledAppFlow.run_local_server` com porta local dinâmica, PKCE, escopo `drive.file`, acesso offline e consentimento explícito; a biblioteca valida state e troca o código, sem callback Flask ou URI fixa. O navegador padrão é aberto durante o POST; depois da aprovação, o refresh token é salvo em `.env.local` e no ambiente do processo, sem ser exibido. As credenciais ainda são renovadas pelo serviço OAuth. O log do callback WSGI também tem sua query redigida para não registrar código/state. A conta autorizada continua sujeita às regras de testadores e ao modo Testing do projeto Google.

**Configuração do fluxo atual:** criar uma credencial do tipo **Desktop app** e substituir localmente o Client ID e Client Secret antigos pelos correspondentes a essa credencial. Reiniciar a aplicação após atualizar `.env.local`. `GOOGLE_OAUTH_REDIRECT_URI` não é mais lida pelo código; se existir no `.env.local`, pode ser removida. Não compartilhar `.env.local` nem valores de credenciais/tokens.

**Comparação com `segundo-projeto`:** `INSTRUCOES.md` descreve um utilitário local com OAuth instalado; o código-fonte desse utilitário não está presente aqui. O backend com conta de serviço é outro fluxo e não foi usado para esta integração com Meu Drive pessoal.

**Verificação do fluxo Web anterior (2027-01-02; substituído):** `python -m unittest discover -s tests -v` executado em `frontend/` passou nos 50 testes. Esses testes cobriam o callback Web que foi removido; a verificação do fluxo Installed App está registrada abaixo após a nova execução.

**Verificação Installed App (2027-01-02):** `python -W error::ResourceWarning -m unittest discover -s tests -v` executado em `frontend/`; 45 testes passaram. Inclui escopo restrito, credencial Desktop, URL com PKCE/offline, porta loopback dinâmica, persistência privada do refresh token, mensagens seguras, proteção CSRF/loopback e redação dos logs do callback local. A validação de sintaxe Pylance não encontrou erros nos módulos alterados. A autorização manual com a nova credencial Desktop ainda precisa ser feita; nenhum teste automatizado acessou a conta Google.

**Tentativa manual OAuth Web (2027-01-02; histórico):** o usuário passou pela tela de consentimento, mas o callback Web falhou ao trocar o código por tokens. Essa tentativa motivou a substituição pelo fluxo Installed App; não é necessário repeti-la.

**Diagnóstico do fluxo Web anterior (2027-01-02; histórico):** a URI do callback Web local e a URI cadastrada no Console foram confirmadas idênticas; a conta também estava na lista de testadores e o projeto em `External`/`Testing`. A troca do código retornou `invalid_grant`. Como esse fluxo foi substituído por Installed App, não é mais necessário repetir a tentativa Web nem usar sua URI de callback. Nenhum refresh token foi salvo nessa tentativa.

**Proteção dos logs OAuth:** a implementação Web anterior registrava a query no log Werkzeug; essa rota foi removida. O fluxo instalado usa servidor WSGI local próprio, então o logger `google_auth_oauthlib.flow` agora também redige a query de retorno. Qualquer código/state visto em logs antigos é temporário e não deve ser reutilizado.

### Etapas do administrador no Google Cloud Console

1. [x] **Criar ou escolher um projeto Google Cloud.** Acesse o [Google Cloud Console](https://console.cloud.google.com/), crie um projeto para RB Concursos e mantenha acesso ao projeto com a conta que administrará a integração.
2. [x] **Ativar a Google Drive API.** No projeto selecionado, abra APIs e serviços, procure **Google Drive API** e escolha **Ativar**.
3. [x] **Configurar a tela de consentimento OAuth.** Cadastre o nome do app, e-mail de suporte e contato. Para uma conta Gmail pessoal, configure a audiência externa e, enquanto estiver em teste, adicione o e-mail da conta proprietária do Drive como usuário de teste. Solicite somente o escopo `https://www.googleapis.com/auth/drive.file`; não conceda acesso amplo ao Drive inteiro. Antes de depender da integração continuamente, revisar o estado de publicação/verificação no Console: tokens de apps externos em modo de teste podem expirar e exigir nova autorização.
4. [ ] **Criar credencial OAuth do tipo Desktop app.** Em Google Auth Platform → Clients → Create client, selecione **Desktop app** e crie uma credencial para o uso local do RB Concursos. Não é necessário cadastrar URI de callback: o fluxo usa uma porta loopback dinâmica.
5. [ ] **Guardar as credenciais Desktop localmente.** Copiar o Client ID e Client Secret dessa credencial para `.env.local` nas variáveis `GOOGLE_OAUTH_CLIENT_ID` e `GOOGLE_OAUTH_CLIENT_SECRET`. Substituir os valores do cliente Web antigo. Não enviar esses valores no chat, não colocá-los em commits, capturas de tela ou logs. A variável `GOOGLE_OAUTH_REDIRECT_URI` não é mais necessária.
6. [ ] **Autorizar a conta proprietária do Drive.** Iniciar a aplicação local e clicar em **Conectar Google Drive** no painel. O navegador padrão será aberto; entrar na conta pessoal incluída como usuária de teste e aceitar o escopo `drive.file`. Ao terminar, voltar ao painel. O refresh token deve ser salvo localmente em `.env.local`; não é mostrado na tela. A criação da pasta no Drive ainda não foi implementada.
7. [ ] **Não configurar o OAuth no Render nesta etapa.** O fluxo implementado é explicitamente local, o painel publicado continua bloqueado por loopback e o token de teste pode expirar conforme o estado de publicação do app. Antes de usar o token em hospedagem, definir e validar separadamente o desenho de autenticação e credenciais para produção. Não copiar `.env.local` para o Render.
8. [ ] **Confirmar o plano de hospedagem.** No serviço gratuito, não depender do disco de `/var/data`; ele não é disponível como armazenamento persistente no plano Free. O SQLite local será descartável e reconstruído do `catalogo.json` no Drive. O espaço do Drive é o da conta pessoal e é compartilhado com outros serviços Google; verificar espaço disponível.

### Validação ponta a ponta e critérios de aceite

- [ ] Em ambiente local, cadastrar um concurso e PDF pelo formulário; verificar a subpasta e o arquivo privados no Drive, e confirmar que o concurso aparece no catálogo.
- [ ] Reiniciar a aplicação sem usar o SQLite anterior e confirmar que os concursos e vínculos são recuperados do `catalogo.json`.
- [ ] Substituir o PDF e confirmar que o concurso continua apontando para o arquivo novo; excluir um concurso e confirmar o comportamento documentado para sua pasta/arquivo.
- [ ] Simular aprovação somente no ambiente de teste e confirmar que o backend transmite o PDF do Drive associado ao concurso correto; uma requisição não aprovada não deve liberar o material.
- [ ] Confirmar que erros de OAuth, falta de espaço, falha de rede ou erro na gravação do catálogo aparecem como falha, sem cadastro apresentado como concluído e sem manifesto corrompido.
- [ ] Confirmar que o arquivo não tem compartilhamento público e que não existe URL estática direta de download.
- [ ] **Bloqueio para upload pelo painel publicado:** antes de permitir que o admin faça uploads no Render, resolver separadamente a proteção de acesso ao `/admin`; a restrição loopback atual deve permanecer até haver controle administrativo apropriado.
- [ ] Registrar nesta seção as contas/ambientes configurados sem registrar tokens, os testes realizados e o que faltar. Não marcar os passos como concluídos antes de observar o upload real na conta de teste.
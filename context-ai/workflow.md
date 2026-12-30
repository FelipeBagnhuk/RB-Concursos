# Workflow do Projeto

Este documento define a sequência de trabalho para a plataforma de materiais em PDF para concursos regionais. As etapas devem ser executadas na ordem indicada, adaptando os detalhes técnicos às decisões registradas durante o projeto. Mantenha o código de backend em `backend/` e o código de frontend em `frontend/`.

## Regras de execução

- Desenvolver seguindo orientação a objetos e as diretrizes de `projeto.md`.
- Para cada etapa, executar testes reais relacionados ao comportamento implementado antes de considerá-la concluída.
- Não considerar mocks ou análise estática, sozinhos, como validação funcional suficiente.
- Após os testes, registrar em `progress.md` o que foi realizado, os testes executados, seus resultados e as pendências.
- Marcar uma etapa como concluída somente quando seus critérios de conclusão forem atendidos e o registro correspondente estiver atualizado em `progress.md`.
- Registrar decisões e mudanças de escopo nos documentos desta pasta (`context-ai/`).

## Etapas

### 1. Levantamento e planejamento

- [ ] Revisar escopo, MVP, requisitos visuais e diretrizes de `projeto.md`.
- [ ] Identificar dúvidas, riscos, requisitos legais e integrações externas, incluindo checkout e canais de suporte.
- [ ] Definir a arquitetura, tecnologias, contratos entre frontend e backend e estratégia de testes, sem misturar responsabilidades.
- [ ] Registrar decisões e critérios de aceite em `progress.md`.

**Critério de conclusão:** escopo inicial, arquitetura e critérios de aceite registrados; dúvidas bloqueadoras resolvidas.

### 2. Preparação da estrutura e ambiente

- [ ] Preparar a estrutura do backend em `backend/` e do frontend em `frontend/`.
- [ ] Configurar dependências, execução local, variáveis de ambiente de exemplo e ferramentas de qualidade necessárias.
- [ ] Definir comandos para iniciar e testar cada parte do projeto.
- [ ] Executar uma verificação inicial do ambiente e registrar comandos e resultados em `progress.md`.

**Critério de conclusão:** frontend e backend iniciam no ambiente de desenvolvimento e os comandos básicos estão documentados.

### 3. Implementação do backend

- [ ] Definir os modelos de domínio e os serviços necessários para disponibilizar os materiais e concursos.
- [ ] Implementar as interfaces ou endpoints necessários ao MVP, com validação de dados e tratamento de erros.
- [ ] Manter a lógica organizada segundo orientação a objetos e separada da camada de transporte e persistência.
- [ ] Executar testes reais das regras de negócio e dos fluxos de API implementados.
- [ ] Corrigir falhas e registrar cobertura funcional, resultados e pendências em `progress.md`.

**Critério de conclusão:** fluxos de backend definidos para o MVP passam nos testes executados e suas interfaces estão documentadas.

### 4. Implementação do frontend

- [x] Construir a landing page responsiva com cabeçalho, apresentação, busca/filtros, cards de concursos e rodapé.
- [x] Integrar a interface à API de catálogo demonstrativa; manter o CTA de compra informativo até que o checkout seja definido.
- [x] Fazer com que “Ver material” abra uma tela própria com os dados disponíveis do item e uma área reservada para opções de compra, sem implementar checkout nesta etapa.
- [x] Criar painel administrativo local para cadastrar, listar, editar e excluir concursos, persistindo os dados em SQLite.
- [x] Permitir anexar PDF opcional ao concurso, com limite e validação básica, armazenamento fora da área pública e sem rota de download nesta etapa.
- [x] Restringir o painel ao loopback e proteger as operações de escrita com token CSRF; deixar explícito que login ainda não está implementado.
- [x] Implementar estados de carregamento, vazio, erro e sucesso, além de navegação acessível por teclado.
- [x] Executar testes reais nos fluxos principais, incluindo persistência, CRUD, detalhes, uploads/remoções de PDF e controles locais, e verificar a navegação no navegador.
- [x] Corrigir falhas e registrar resultados e pendências em `progress.md`.
- [x] Criar checkout individual por concurso, solicitando somente e-mail antes do provedor e persistindo pedido, valor e status no SQLite.
- [x] Disponibilizar uma aprovação local demonstrativa que libere o PDF apenas em pedidos aprovados e tokenizados.
- [x] Preparar webhook e arquivo `.env.local.example` para integração futura com PicPay; não aproximar cobrança real nesta etapa.
- [x] Substituir o contato final por dois links WhatsApp distintos sem exibir os números no texto da página.

**Critério de conclusão:** os principais fluxos do protótipo funcionam e a interface foi verificada em diferentes tamanhos de tela. Login/autorização, checkout, entrega de PDF condicionada à confirmação de pagamento, catálogo de produção e integração com o backend separado permanecem para etapas posteriores.

### 5. Integração e validação ponta a ponta

- [ ] Integrar frontend e backend no ambiente local ou de homologação.
- [ ] Validar busca/filtro, exibição de concursos e direcionamento ao processo de compra com dados representativos.
- [ ] Validar a entrega do PDF somente após confirmação confiável do pagamento; não disponibilizar anexos por URL pública.
- [ ] Testar erros de rede, dados inválidos, ausência de resultados e demais estados relevantes.
- [ ] Executar a suíte de testes aplicável e uma verificação manual dos fluxos críticos.
- [ ] Registrar ambiente, passos, resultados, defeitos encontrados e correções em `progress.md`.

**Critério de conclusão:** fluxos críticos passam em testes integrados executados e não há defeitos bloqueadores conhecidos.

### 6. Revisão, documentação e preparação de entrega

- [ ] Revisar segurança, acessibilidade, responsividade, desempenho e consistência com `projeto.md`.
- [ ] Implementar autenticação e autorização de administradores antes de permitir acesso fora do loopback ou publicar a aplicação.
- [ ] Definir política de validação/varredura, backup e retenção dos PDFs privados antes de uso em produção.
- [ ] Confirmar que instruções de instalação, configuração, execução e teste estão atualizadas.
- [ ] Executar novamente os testes relevantes após as correções finais.
- [ ] Atualizar `progress.md` com o estado final, evidências dos testes e pendências conhecidas.

**Critério de conclusão:** documentação de uso e desenvolvimento está atualizada, testes finais foram executados e pendências estão explicitadas.

### 7. Integração PicPay e entrega segura

- [ ] Preencher `.env.local` e implementar a chamada real ao PicPay, autenticação, redirecionamento e referência externa do pedido.
- [ ] Validar assinatura e estados definitivos do webhook do PicPay antes de aprovar pedidos e liberar arquivos.
- [ ] Validar a entrega do PDF somente após confirmação confiável do pagamento; não disponibilizar anexos por URL pública.

### 8. Deploy controlado no Render

- [ ] Confirmar que apenas código e configuração segura estão no commit a publicar; banco, PDFs, arquivos de ambiente e credenciais não devem entrar no Git.
- [x] Declarar no `render.yaml` os comandos de build/inicialização, o disco persistente de 1 GB, os caminhos de banco/PDF, `SECRET_KEY` gerada pelo Render, PicPay desligado e aprovação demonstrativa desligada.
- [ ] Criar/configurar o Web Service na conta Render, acompanhar o deploy e conferir logs de build e inicialização.
- [x] Validar localmente catálogo, filtros, CRUD, upload, persistência SQLite, bloqueio remoto do painel e ausência de rota pública para PDFs.
- [ ] Validar no Render HTTPS, catálogo/filtros, bloqueio externo do painel, persistência após reinício, entrega com PDF de teste e layout em celular/desktop.
- [ ] Registrar evidências, pendências de conta/credenciais e resultados em `progress.md`.

**Critério de conclusão:** deploy acessível por HTTPS e validado nos fluxos acima, com persistência após reinício, pagamentos demonstrativos desligados e nenhuma exposição pública de PDFs ou operações administrativas.

**Bloqueio atual:** a criação do serviço e os testes externos dependem de acesso à conta Render. O histórico remoto anterior rastreava arquivos privados/locais; a publicação autorizada substitui esse histórico por um commit sem esses arquivos. Cópias, forks e clones antigos precisam ser tratados separadamente.
# Diretrizes e Especificações do Projeto: Plataforma de Materiais para Concursos Regionais

## 1. Visão Geral do Projeto
O objetivo deste projeto é desenvolver um website leve, limpo e direto, focado na comercialização de materiais de estudo em formato PDF para concursos públicos municipais e de pequeno/médio porte. O grande diferencial competitivo é suprir a escassez de material focado em seleções locais (câmaras municipais, prefeituras pequenas, autarquias regionais) que não recebem cobertura dos grandes cursos preparatórios nacionais.

## 2. Escopo e Modelo de Negócio
* **Fase Inicial (MVP):**
  * Venda exclusiva de apostilas e cadernos de questões em arquivo **PDF**.
  * Estrutura de **Landing Page Única (Single Page Application - SPA)**.
  * Exibição de concursos disponíveis em formato de **cards interativos**.
  * Redirecionamento direto do card para checkout/página de compra (ex: Hotmart, Kiwify ou checkout próprio).
* **Fases Futuras (Expansão):**
  * Inclusão de novas modalidades de materiais (simulados interativos, áudios/videoaulas, mapas mentais).
  * Área de membros / login.

## 3. Design System e Identidade Visual
* **Tom de Voz e Posicionamento:**
  * Sobriedade, credibilidade institucional e precisão técnica.
  * Transmitir confiança, foco no edital e eficácia de estudo.
* **Paleta de Cores:**
  * **Cor Primária:** Tons de azul institucional/fechado (Deep Navy / Royal Blue - transmite seriedade e segurança).
  * **Cores Secundárias:** Branco limpo, cinza claro neutro para fundos/cards e azul claro para destaques/hover.
  * **Acentos:** Cor de destaque para botões de ação/compra (ex: Verde esmeralda ou Azul vibrante).
* **Layout e UI:**
  * Visual *clean*, minimalista e com espaçamento generoso.
  * Sem distrações ou poluição visual.

## 4. Estrutura da Página Única (Single Page)
1. **Header (Cabeçalho Institucional):**
   * Logotipo limpo com foco no nome da marca.
   * Menu de navegação rápido com links úteis (ex: *Início*, *Concursos Abertos*, *Como Funciona*, *Suporte/Contato*).
2. **Hero Section (Apresentação Principal):**
   * Chamada clara enfatizando o foco em concursos municipais/locais e preparação direcionada por PDF.
   * Campo de busca rápida / filtro por cidade ou cargo.
3. **Seção Principal (Grid de Cards):**
   * Exibição dos concursos disponíveis.
   * **Anatomia do Card:**
     * Nome do Concurso / Órgão (ex: *Prefeitura de Quatro Barras - PR*).
     * Cargo / Área do Material (ex: *Agente Administrativo*, *Magistério*).
     * Etiqueta de Status (ex: *Edital Aberto*, *Inscrições Abertas*).
     * Preço e indicação de formato ("Material em PDF").
     * Botão Call-to-Action (CTA) direto para adquirir/abrir página de checkout.
4. **Footer (Rodapé):**
   * Informações de suporte (E-mail / WhatsApp).
   * Termos de Uso, Política de Privacidade e Isenção de Responsabilidade (Disclaimers).
   * Direitos autorais.

## 5. Padrões Obrigatórios de Desenvolvimento
1. Todo código criado ou alterado deverá seguir orientação a objetos, com responsabilidades bem definidas, encapsulamento e baixo acoplamento, respeitando também as convenções obrigatórias da linguagem e do framework adotados.
2. Todo código deverá ser validado por testes reais antes de ser considerado concluído. Os testes devem exercitar o comportamento implementado no ambiente pertinente; mocks ou verificações estáticas, isoladamente, não substituem a execução de testes funcionais.
3. Após executar os testes de cada etapa, documente o que foi feito, os comandos ou procedimentos usados, os resultados e eventuais pendências em `context-ai/progress.md`. Os passos planejados e seus critérios de conclusão devem permanecer em `context-ai/workflow.md`.
4. Os arquivos Markdown de planejamento e acompanhamento do projeto, incluindo `workflow.md` e `progress.md`, devem ficar dentro da pasta `context-ai`.
5. O projeto deve manter a separação de responsabilidades entre `backend/` e `frontend/`.

## 6. Instruções de Desenvolvimento para IA
Ao gerar código ou componentes para este projeto:
1. Priorize componentes limpos e responsivos (focados no uso mobile em telas pequenas).
2. Mantenha o padrão de cores centrado em **tons de azul e branco**.
3. Escreva código otimizado, sem dependências desnecessárias, priorizando performance e rápido carregamento.
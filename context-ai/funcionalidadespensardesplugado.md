# Funcionalidades reaproveitáveis do segundo projeto

## Origem analisada

Este documento foi elaborado a partir de `segundo-projeto/INSTRUCOES.md`, que descreve um projeto diferente de venda de apostilas baseado no conhecimento já desenvolvido em outra aplicação de atividades. O conteúdo serve como guia de transferência de padrões e limitações; não deve ser copiado literalmente como implementação deste repositório.

Neste projeto atual, o domínio é formado por concursos, materiais PDF e pedidos demonstrativos. A aplicação existente usa Flask, SQLite, templates HTML/CSS/JavaScript, Gunicorn no Render e um volume persistente para o banco e os PDFs. Os principais pontos de partida estão em `frontend/app.py`, `frontend/templates/`, `frontend/static/`, `frontend/tests/test_app.py`, `render.yaml` e `Procfile`.

## Resumo executivo

As funcionalidades mais importantes do segundo projeto são diretamente aplicáveis aqui:

1. transformar o catálogo demonstrativo em produtos comerciais com preço e identificador estável;
2. separar produto, pedido, pagamento e entrega como entidades e estados independentes;
3. congelar o preço e o conjunto de arquivos no momento da compra;
4. confirmar o pagamento no servidor antes de liberar o PDF;
5. impedir que tokens, PDFs, banco ou credenciais sejam expostos publicamente;
6. tornar o checkout idempotente e seguro contra repetição ou requisições concorrentes;
7. preparar armazenamento local ou Google Drive sem misturar anexos públicos e privados;
8. preservar pedidos antigos quando o catálogo ou o PDF forem atualizados;
9. substituir o painel restrito por loopback por autenticação real antes da publicação;
10. manter uma suspensão explícita do checkout até que vendas reais sejam aprovadas.

## Arquitetura atual e mapeamento recomendado

O modelo atual já possui a base necessária, mas usa nomes específicos de concursos:

- `Concurso` representa o item exibido no catálogo;
- `CatalogoConcursos` concentra persistência e operações de catálogo e pedidos;
- `pedidos` relaciona um concurso, e-mail, preço, status e token de entrega;
- o painel aceita cadastro e upload de PDFs;
- o arquivo privado recebe um nome aleatório em `frontend/instance/private_pdfs/`;
- a rota `/entregas/<delivery_token>` libera o PDF somente com pedido aprovado;
- o webhook do provedor existe como stub e a aprovação local é simulada;
- o painel permite acesso apenas pelo loopback e usa CSRF nas operações de escrita.

Para uma futura venda de apostilas, o domínio mais claro seria:

- `Apostila` ou `Material` para o produto;
- `Pedido` para a compra;
- `Pagamento` ou `ConfirmacaoPagamento` para eventos externos;
- `Entrega` ou referência do arquivo entregue;
- `ArquivoEntregavel` para representar PDF principal, bônus e amostras;
- `UsuarioAdmin` ou mecanismo equivalente para administrar o catálogo.

O projeto pode continuar chamando o registro principal de “concurso” se o produto permanece sendo um material por concurso. Porém, não devemos substituir os identificadores conceituais por dados de formulário ou nomes editáveis. O cadastro pode manter os campos atuais, mas o banco deve possuir um ID estável por produto.

## Sistema de pagamento seguro

### O que já existe

O projeto atual possui:

- página de checkout com e-mail;
- pedido persistido no SQLite;
- preço registrado no pedido;
- token aleatório de entrega;
- estado `pendente`, `aprovado`, `cancelado` e `expirado`;
- entrega protegida por token;
- aprovação local demonstrativa;
- webhook PicPay com resposta `501` e desativado;
- configurações de ambiente já previstas para PicPay.

### O que deve ser aplicado

O checkout real deve seguir estas regras:

1. o navegador envia somente o ID do produto e o e-mail;
2. o backend obtém o produto e preço pelo servidor;
3. o preço é convertido para inteiro em centavos antes da comunicação com o provedor;
4. o pedido guarda o preço, uma referência estável e o snapshot dos arquivos;
5. o provedor recebe uma referência local do pedido;
6. o link de checkout é criado no backend com uma chave de idempotência;
7. repetir a criação não gera cobrança duplicada;
8. a página de retorno apenas informa que o navegador voltou ao site;
9. retorno e webhook não alteram o pedido isoladamente;
10. o backend consulta o provedor e confirma estado, referência e valor antes de aprovar;
11. somente o pedido confirmado libera o link de entrega;
12. falhas de e-mail não cancelam pagamento confirmado.

Não devemos aceitar `paid=true` enviado pelo navegador ou confiar apenas no corpo do webhook. O padrão deve ser uma consulta autoritativa ao provedor seguida da comparação com o pedido persistido.

Estados explícitos também precisam cobrir pagamento em criação, pagamento pendente, confirmado, cancelado, expirado, estornado e falha temporária. Eventos repetidos devem ser idempotentes e atualizações fora de ordem não podem sobrescrever um estado definitivo com um estado antigo.

## Segurança da entrega de arquivos

### O que já existe

A implementação atual mantém os PDFs fora da área pública, valida a extensão e a assinatura inicial `%PDF-`, gera nomes aleatórios e remove o arquivo ao substituir ou excluir o concurso. A entrega consulta o pedido por token e bloqueia pedidos não aprovados.

### O que deve ser aplicado

Os próximos ajustes devem adicionar ou manter:

- limites explícitos de tamanho e validação real do conteúdo PDF;
- armazenamento privado, sem URL pública compartilhável;
- hash do token de entrega no banco, em vez do token bruto;
- entrega vinculada ao pedido aprovado e ao snapshot do pedido;
- verificação de que o arquivo ainda pertence à compra;
- ausência de nome, caminho ou token em logs;
- cabeçalhos que desautorizem cache público das respostas privadas;
- expiração, revogação ou reemissão controlada quando necessário;
- política para arquivos substituídos ou removidos sem quebrar pedidos pagos antigos;
- limpeza de arquivos órfãos e procedimento de retenção.

O token sozinho pode acompanhar o pedido por link, mas não deve ser registrado como prova de identidade do comprador. Se houver reenvio por e-mail ou recuperação de acesso, o projeto precisa de política explícita de verificação e suporte.

## Google Drive

O guia do segundo projeto descreve dois modos de integração com Google Drive. Eles não devem ser misturados:

### Modo A: uploads administrados pelo painel

Nesse modo, o backend recebe o PDF, valida o arquivo e o envia para uma pasta privada do Drive. O banco guarda uma referência interna como ID do arquivo, não uma URL pública. Substituir ou remover o material pode exigir retenção de referências para pedidos antigos.

O projeto atual já separa bem os arquivos em uma pasta privada local. Para migrar parte desse armazenamento para o Drive, podemos preservar a interface administrativa e trocar o backend de storage por uma implementação local ou Google Drive. Esse backend deve validar pastas, permissões, tamanho, timeout e exclusão.

### Modo B: leitura de pastas existentes

Nesse modo, uma pasta privada já organizada no Drive funciona como fonte de materiais por produto. O catálogo deve mapear IDs internos estáveis para arquivos ou pastas. Não é seguro resolver apostilas pelo título do arquivo, pela ordem alfabética ou por uma pasta montada em nome variável.

Uma apostila pode conter:

- PDF principal;
- amostras públicas;
- anexos bônus;
- arquivos legados mantidos para pedidos antigos.

O checkout deve validar todo o conjunto entregue antes de criar a cobrança. A entrega posterior deve verificar novamente a propriedade da pasta e do arquivo.

### Credenciais e limitação

Usar uma conta de serviço no Drive exige credenciais fora do Git e acesso explícito à pasta privada. A conta de serviço não é usuário OAuth e pode não ter quota para criar ou substituir arquivos no Meu Drive. Upload real deve ser testado em Shared Drive ou com OAuth em conta com quota. A capacidade de listar ou ler não prova que o upload funcionará.

No Render, o JSON de credencial deve ser Secret File ou mecanismo equivalente. O banco não deve guardar credenciais nem URLs compartilháveis.

## Painel administrativo

As funcionalidades atuais de CRUD, upload, validação e CSRF podem ser mantidas como base. Porém, antes de publicação, elas precisam de:

- autenticação real de administrador;
- autorização por função;
- cookie `HttpOnly`, `SameSite` apropriado e `Secure` em HTTPS;
- remoção da dependência de apenas aceitar o loopback;
- proteção contra abuso de upload;
- auditoria das alterações de catálogo e arquivos;
- varredura/validação mais completa dos PDFs;
- confirmação antes de substituir ou excluir material comprado;
- políticas de backup e recuperação.

O CSRF atual protege operações de escrita locais, mas não substitui login. Somente ele não torna o painel seguro para uma rede pública.

## Persistência e deploy

O `render.yaml` já configura o Gunicorn, disco persistente em `/var/data`, banco em `/var/data/concursos.sqlite3` e PDFs em `/var/data/private_pdfs`. Essa direção é compatível com SQLite em baixo volume, mas exige volume persistente único e backup testado.

Antes da publicação, devemos validar:

- reinício/redeploy mantém banco e PDFs;
- restauração do backup funciona em ambiente separado;
- não há múltiplas instâncias gravando o mesmo SQLite local;
- processo Gunicorn inicia corretamente em produção;
- domínio, HTTPS, redirects e webhook usam URLs públicas corretas;
- cookies de sessão funcionam sobre HTTPS;
- os arquivos privados não ficam expostos pelo mount do provedor;
- limites de upload e tempo são definidos na aplicação e no proxy;
- as regras de sincronização do snapshot não sobrescrevem dados criados no painel.

O snapshot local atual é uma decisão específica deste projeto e precisa ser documentada como migração ou removida. A sincronização automática não substitui backup e exportação.

## Checklist de implementação neste repositório

### Nova base de produto

- [ ] criar ID estável e único para cada concurso/apostila;
- [ ] decidir se um produto representa um material individual, um pacote ou ambos;
- [ ] manter preço e lista de arquivos no catálogo do servidor;
- [ ] validar preço, moeda e disponibilidade antes do checkout;
- [ ] separar amostra pública de arquivos entregáveis privados.

### Pagamentos

- [ ] implementar cliente real ou outra opção aprovada pelo responsável;
- [ ] congelar preço e snapshot dos arquivos no pedido;
- [ ] adicionar idempotência na criação do pedido e do link;
- [ ] impedir cobranças duplicadas em requisições simultâneas;
- [ ] consultar o provedor antes de aprovar;
- [ ] validar referência e valor contra o pedido;
- [ ] tornar retorno, webhook e confirmação idempotentes;
- [ ] cobrir pendência, cancelamento, expiração e estorno;
- [ ] manter checkout desligado por padrão até aprovação operacional.

### Entrega

- [ ] armazenar apenas hash do token no banco;
- [ ] entregar somente arquivos do snapshot do pedido aprovado;
- [ ] impedir acesso por parâmetros de pagamento ou status fornecidos pelo navegador;
- [ ] preservar arquivos antigos necessários a pedidos pagos;
- [ ] testar falha de arquivo, arquivo ausente e falha de storage;
- [ ] adicionar política de reenvio e suporte.

### Admin, segurança e operação

- [ ] substituir proteção apenas por loopback por autenticação real;
- [ ] revisar cookie, CSRF e cabeçalhos privados;
- [ ] impedir secret, banco e PDFs no controle de versão;
- [ ] testar permissões e upload real no ambiente escolhido;
- [ ] definir backup, restauração, conciliação e rollback;
- [ ] registrar alertas e procedimentos de suspensão de checkout.

## Testes prioritários

Os testes podem reutilizar o padrão atual de `unittest` e `create_app(testing=True)`, mas devem expandir o comportamento comercial:

- preço sempre vem do servidor;
- produto inexistente não chama o provedor;
- preço inválido ou arquivo inválido impede checkout;
- mesma chave de idempotência retorna o mesmo pedido/link;
- pedidos concorrentes não criam dois links;
- retorno não aprova pagamento sem confirmação no servidor;
- webhook repetido não duplica aprovação;
- evento fora de ordem não regride estado pago;
- pedido pendente não entrega arquivo;
- token incorreto não entrega arquivo;
- arquivo entregue pertence ao snapshot daquele pedido;
- substituição do catálogo não altera pedidos antigos;
- falha de e-mail não altera pagamento;
- logs não expõem token, chave ou conteúdo privado.

Para Google Drive, os testes de unidade precisam ser complementados por staging real:

- pasta inexistente ou duplicada falha explicitamente;
- arquivo fora da pasta esperada é recusado;
- permissão negada e timeout são tratados;
- upload no painel funciona com a identidade real;
- Shared Drive ou OAuth foi validado para escrita;
- substituição e exclusão não quebram pedidos antigos.

## Pendências que não devem ser omitidas

O estado atual continua sendo um protótipo demonstrativo. Antes de venda real é necessário resolver:

- autenticação e autorização administrativa;
- integração PicPay ou outro provedor selecionado;
- validação da assinatura e dos estados oficiais do webhook;
- confirmação autoritativa do valor e da transação;
- persistência segura de arquivos e banco;
- backup/restauração comprovada;
- mecanismo seguro de recuperação de entrega;
- decisão sobre Google Drive versus storage local;
- política de reembolso, cancelamento e suporte;
- aprovação operacional para cobrança real.

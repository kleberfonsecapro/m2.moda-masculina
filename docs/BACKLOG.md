# BACKLOG — Itens de evolução (pós-R1)

Formato: ID | Título | Descrição | Status | Origem | Prioridade | Esforço | Dependências

> **Auditoria de status — 2026-11-22.** Verificado no código e na suíte (`./scripts/test.sh` → **220 testes OK**).
> Legenda: ✅ implementado · 🟡 parcial · ⬜ pendente · ⚪ obsoleto (fluxo removido).
> O backlog bruto do usuário (bugs, segurança, infra) está em `backlog.md` na raiz.

---

## Funcionalidades de Carrinho/Checkout

| ID | Título | Descrição | Status | Origem | Prioridade | Esforço | Dependências |
|:--|:--|:--|:--|:--|:--|:--|:--|
| B-001 | Modal de opções pós "Adicionar ao Carrinho" | Após clicar em "Adicionar ao Carrinho", exibir modal com: produtos relacionados, opção de continuar comprando, ir para carrinho, escolher mais variantes do mesmo produto (cores, tamanhos adicionais), acessórios sugeridos. Hoje vai direto para o carrinho ou fica na página. | ⬜ Pendente — existe modal **pré**-add (escolha de variante); depois de adicionar, abre a sidebar do carrinho. Não há modal pós-add com relacionados/continuar comprando. | Usuário (2026-11-14) | 🟠 Alta | M | `base.html:183-202` (modal atual) + `addToCart()`/`quickAddToCart()` |
| B-002 | WhatsApp no finalização do pedido (vendedor) | Ao confirmar o pedido (checkout), enviar mensagem automática via WhatsApp para número do vendedor configurado, contendo: número do pedido, itens (nome, variante, qtd, preço), subtotal, frete, total, dados de entrega (nome, endereço, telefone), observações. Usar `wa.me` com texto pré-formatado. | ✅ Implementado (2026-12-01) — `orders/signals.py` monta o resumo e dispara após commit; `WHATSAPP_SELLER_NUMBER` no `.env`; webhook opcional entrega a mensagem. | Usuário (2026-11-14) | 🔴 Crítica | M | Campo `whatsapp_seller` no settings/env, hook em `store_checkout` (`catalog/views.py:448`) ou signal, template de mensagem |
| B-003 | WhatsApp no PDV (vendas balcão) | No modo PDV (`mobile/sales`), ao confirmar venda, enviar WhatsApp para vendedor com resumo da venda. | ✅ Implementado (2026-12-01) — o mesmo receiver de `Order.post_save` cobre o `sales_checkout`; canal identificado como "PDV (balcão)". | Usuário (2026-11-14) | 🟡 Média | P | Mesmo padrão do B-002, reaproveita lógica |
| B-004 | Melhoria no seletor de variantes no carrinho | Permitir trocar variante (tamanho/cor) diretamente no carrinho sem remover e adicionar novamente. | ⬜ Pendente — `update_cart` só aceita `remove`, `increase` e `decrease` (`catalog/views.py:365-400`); não aceita `variant_id`. | Análise código | 🟡 Média | M | Endpoint `update_cart` aceitar `variant_id` + UI |

---

## Itens JÁ IMPLEMENTADOS (referência)

> Todos os itens abaixo foram **reconferidos em 2026-11-22** no código atual.

| ID | Título | Descrição | Status | Evidência |
|:--|:--|:--|:--|:--|
| I-001 | Seletor de variantes na página do produto | Tamanhos exibidos como botões antes de adicionar ao carrinho; validação de estoque. | ✅ Implementado | `product_detail.html:58-75`, `selectVariant()` JS; `add_to_cart` valida `stock` |
| I-002 | Botão WhatsApp na página do produto | Botão "WhatsApp" abre `wa.me` com produto e preço pré-preenchidos. | ✅ Implementado | `product_detail.html:95-97` |
| I-003 | Botão WhatsApp flutuante no site | Botão fixo no canto inferior direito abre WhatsApp genérico. | ✅ Implementado | `base.html:177-179` |
| I-004 | Checkout com formulário de entrega | Formulário completo (nome, endereço, CEP, cidade, estado, telefone) + cálculo de frete via CEP. | ✅ Implementado | `checkout.html`, `store_checkout` (`catalog/views.py:448`), `shipping:cep_lookup` |
| I-005 | PDV (Vendas Balcão) com modal de checkout | Modo mobile PDV: carrinho, cálculo de frete, modal de checkout com telefone/WhatsApp opcional, confirmação. | ✅ Implementado | `mobile/sales/sales_page.html:233-280`, `catalog:sales_checkout` |
| I-006 | Carrinho com +/- e remover padronizados | Botões de quantidade e lixeira seguem mesmo padrão visual (desktop e mobile). | ✅ Implementado | Commits `6f37244`, `d7a7368`; `style.css`, `mobile/app.css` |
| I-007 | Cálculo de frete por CEP | Integração com API de frete no carrinho e checkout; seleção de modalidade. | ✅ Implementado | `cart.html`, `checkout.html`, `shipping/` (ViaCEP + tabela de tarifas) |
| I-008 | Admin Django funcional | Painel admin em `/admin/` com superusuário `admin` (senha via `ADMIN_PASSWORD`). | ✅ Implementado | `scripts/seed.py:30-38`, `accounts/admin.py`, `/admin/` responde 302 para login |

---

## Dívidas Técnicas Relacionadas (de `docs/DIVIDA.md`)

| ID | Título | Status | Notas |
|:--|:--|:--|:--|
| D-004 | `ExportOrdersView` erro 500 | ✅ Corrigido no upstream | `order_queryset_for_request(request)` em `management/views.py:368-370`; teste `management/tests.py:10` |
| D-016 | Papel do PDV (quem pode vender?) | ⬜ Pendente | Ainda só `login_required` em `catalog/views.py:63,75,125,197,215,228,253`; qualquer conta logada vende e vê custo |
| D-060 | TLS na borda (nginx redirect) | ✅ Resolvido | ADR-001, commit `25a8ce3` |
| D-080 | Home 500 (produto sem imagem) | 🟡 Parcial | Templates corrigidos em `adf730f` (home/lista/detalhe/carrinho/PDV), mas `catalog/views.py:118,210,291` ainda chamam `product.image.url` sem guarda → 500 no PDV e na busca |

---

## Segurança — Notificação WhatsApp (2026-12-01)

Achados registrados na implementação de B-002/B-003. **Nenhum bloqueia o uso atual**, mas
devem ser tratados antes de ampliar o envio (ex.: webhook em produção).

| ID | Título | Descrição | Status | Prioridade | Esforço |
|:--|:--|:--|:--|:--|:--|
| D-082 | Vazamento de dados sensíveis | Mensagem contém nome, telefone, e-mail, endereço e CPF (mascarado) enviados a terceiro (WhatsApp). Minimização já aplicada ao CPF; avaliar se telefone/e-mail são necessários no resumo. | 🟡 Mitigado parcialmente | 🟠 Alta | P |
| D-083 | Injeção na mensagem | Campos do cliente entram no texto/URL `wa.me`. Já há limpeza de caracteres de controle e truncamento; falta teste dedicado com payloads maliciosos. | 🟡 Mitigado parcialmente | 🟠 Alta | P |
| D-084 | Abuso/Spam | Qualquer pedido gera notificação; não há rate limit global por usuário/IP (só dedup por pedido). | ⬜ Pendente | 🟠 Alta | M |
| D-085 | Privacidade/LGPD | Dados pessoais são enviados ao WhatsApp sem consentimento explícito do cliente nem aviso na tela de confirmação. | ⬜ Pendente | 🔴 Crítica | M |
| D-086 | Dados sensíveis em URL | O `wa.me` carrega o texto na query string; pode aparecer em logs de proxy e tem limite de tamanho. Já truncado em 4000 chars e logado só no servidor. | 🟡 Mitigado parcialmente | 🟡 Média | P |

---

## Itens obsoletos (o fluxo foi removido do produto)

| Item (de `backlog.md`) | Motivo |
|:--|:--|
| Registro + verificação de email | O site público é 100% anônimo; não há contas de cliente (`accounts/views.py`, `accounts/forms.py`, `README.md:78,273-275`). |
| Password reset | Não existe fluxo de reset de cliente. |
| Cart sync (session → DB) | O login de cliente foi removido; loja usa session cart e PDV usa DB cart, sem coexistência (`accounts/signals.py:1-2`). |
| SMTP real para emails transacionais | Sem emails de cliente; SMTP virou opcional (backend de console por padrão). |

---

## Critérios de Aceite (DoD) para novos itens

- [ ] Testes de regressão passam (`scripts/test.sh` → **220 testes OK** em 2026-11-22)
- [ ] Lint limpo (`scripts/lint.sh` → 0 erros)
- [ ] Cobertura não cai abaixo do baseline (84%)
- [ ] Documentação atualizada (`LOG.md`, `PROGRESSO.md`, `CHANGELOG.md`)
- [ ] Commit convencional (`fix:`, `feat:`, `docs:`) com "porquê"
- [ ] PR pequeno (< 400 linhas) se for código novo

---

## Próximos Passos Sugeridos

1. **B-002** (WhatsApp no checkout) — prioridade crítica: definir `WHATSAPP_SELLER_NUMBER` no `.env`, criar template de mensagem e integrar em `store_checkout`/`Order` (sem alterar o comportamento atual do pedido).
2. **B-001** (modal pós add-to-cart) — MVP: "Continuar comprando" / "Ver carrinho" / "Escolher mais opções".
3. **B-003** (WhatsApp no PDV) — reusa a lógica do B-002; depende de D-016 (papel do PDV).
4. **B-004** (trocar variante no carrinho) — `update_cart` aceitar `variant_id` + validação de estoque.
5. **D-080** (restante) — guardar `product.image.url` em `catalog/views.py:118,210,291` (PDV e busca).
6. **D-016** (papel do PDV) — decisão humana: `staff` × grupo "Vendedores".

# LOG — Registro de passos

Formato: **O quê** / **Por quê** / **Evidência** / **Commit** / **Docs**. Curto e datado.

---

## 2026-11-02 — R0: Inventário (somente leitura)

**O quê**
- Instalado o playbook de retrofit como `AGENTS.md` da raiz (substitui o contrato global anterior),
  com a seção 2 preenchida com a stack detectada e o teto da seção 12 definido.
- Contrato anterior preservado em `docs/AGENTS-PADRAO-GLOBAL.md` (não é carregado automaticamente).
- Executado o inventário R0 com 5 subagentes **somente leitura** (domínio, camada web, infra/segredos,
  testes/qualidade/CI, superfície de segurança) + verificação manual dos achados críticos.
- Produzidos: `docs/00-VISAO.md`, `docs/01-ARQUITETURA.md`, `docs/MAPA-DO-CODIGO.md`,
  `docs/02-CONTRATOS.md`, `docs/DIVIDA.md` (**81 itens de dívida**, D-001..D-079 + D-030b + D-073b),
  `docs/PROGRESSO.md`.

**Por quê**
- Estabelecer a linha de base *como está* antes de qualquer escrita, conforme AGENTS.md §3/§4:
  "Antes de R1 concluída: só leitura (R0), documentação e backup."

**Evidência** (verificados manualmente no código e **por execução**)

### Validação executada (build + suíte real)

| Comando | Resultado |
| :-- | :-- |
| `docker compose build web` | ✅ imagem `m2moda-masculina-web:latest` construída |
| `docker compose run --rm --no-deps web python manage.py test` (comando do README) | ❌ **`Ran 0 tests in 0.000s` / `NO TESTS RAN`** → falso verde (D-030) |
| `docker compose run --rm --no-deps -v "$PWD/backend:/app/backend" web python manage.py test` | ⚠ `Ran 200 tests` → **FAILED (errors=50)**: `ValueError: Missing staticfiles manifest entry for 'images/logo-m2.jpg'` (D-030b) |
| `docker compose run --rm --no-deps -v "$PWD/backend:/app/backend" web sh -c "python manage.py collectstatic --noinput && python manage.py test"` | ✅ **`Ran 200 tests in 14.567s` → OK** — baseline verde (receita oficial da R1) |
| `docker compose run ...` sem `.env` | ❌ `env file .env not found` + `network web declared as external, but could not be found` (D-061, D-073b) |

### Achados verificados no código

| Achado | Evidência |
| :-- | :-- |
| Segredos reais no histórico git | `git show 57fd19a:.env` → `SECRET_KEY`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD` (removido só em `e2be947`) |
| Pedido commitado em caso de erro | `backend/catalog/views.py:149-182` (`return` dentro de `atomic()` sem `set_rollback`) vs. `:475` (correto) |
| Frete grátis manipulável | `backend/shipping/views.py:49-56` → `backend/shipping/services.py:75` |
| Faturamento com fan-out de JOIN | `backend/management/views.py:52-63`, `:73-75`, `:253-294` |
| Export CSV 500 | `backend/management/views.py:347` vs. `:104-108` (`self.request` inexistente) |
| TLS público contornado | `nginx/nginx.conf:8,14-15` + `traefik-global/config/dynamic.yml:31` |
| PDV sem checagem de papel | `backend/catalog/views.py:63,75,125,197,215,228,253`; `frontend/templates/catalog/stock.html:178` |
| Suíte não roda na imagem (falso verde) | `.dockerignore:1` + `backend/Dockerfile:20` + `README.md:108-119` |
| Sem backup/DR | nenhum `*backup*`/`*borg*`/`*rclone*`/`cron` no repo; `crontab -l` vazio |
| Sem CI | `.github/` inexistente; `.git/hooks/pre-push` inexistente (README afirma que existe) |

**Commit**
- Ainda não commitado — aguarda aprovação do gate R0 e revisão das docs.

**Docs**
- `AGENTS.md` (raiz) · `docs/00-VISAO.md` · `docs/01-ARQUITETURA.md` · `docs/MAPA-DO-CODIGO.md` ·
  `docs/02-CONTRATOS.md` · `docs/DIVIDA.md` · `docs/PROGRESSO.md` · `docs/AGENTS-PADRAO-GLOBAL.md` · este `LOG.md`.

**Limpeza do ambiente de validação**
- `.env` temporário (chaves falsas, só para a validação) **removido** ao final.
- `backend/staticfiles/` gerado pelo `collectstatic` — já ignorado pelo `.gitignore` (`.gitignore:13`).
- Rede Docker externa `web` criada (`docker network create web`) — passo já documentado no `README.md:158`.

**Pendente (aguarda o humano)**
- Rotação de `SECRET_KEY`, `MYSQL_PASSWORD` e `MYSQL_ROOT_PASSWORD` (o agente detecta; o humano rotaciona).
- Aprovação para iniciar **R1** (backup + restore testado, fix do falso verde dos testes, caracterização, baseline, CI de baseline).

---

## 2026-11-14 — R1: rede de segurança (backup, testes confiáveis, baseline)

**O quê**
- **Reconciliação com o upstream:** `origin/main` avançou 9 commits durante o intervalo (CI completo,
  Docker multi-stage/non-root, Django 5.2 LTS, Pillow 13, correção de injeção de fórmula no CSV).
  A branch da R1 foi atualizada com **merge** de `origin/main` (sem reescrever histórico).
  Consequência: o CI (item 5) e o export CSV (D-004) já estavam resolvidos no upstream.
- **Backup 3-2-1** (`docs/BACKUP.md`): dump lógico → Borg `repokey` → `borg prune` → `rclone sync`
  → Telegram + heartbeat; perfil `backup` isolado no Compose. Restore **provado** (27 tabelas,
  199 linhas, 0 divergências) e teste negativo comprovando que o detector acusa divergência (exit 1).
- **Falso verde eliminado (D-030/D-030b):** `scripts/test.sh` monta `backend/` e falha se
  `Ran 0 tests`; `settings.py` usa storage de static simples durante os testes (sem `collectstatic`).
  Comando antigo do README confirmado: `Ran 0 tests ... NO TESTS RAN`.
- **Qualidade dev (D-036/D-039 parcial):** `backend/requirements-dev.txt` (versões idênticas ao CI),
  `pyproject.toml` (ruff/black), `backend/.coveragerc`, `scripts/lint.sh`, `scripts/coverage.sh`.
- **Hook versionado (D-031):** `scripts/hooks/pre-push` + `scripts/install-hooks.sh`
  (`core.hooksPath=scripts/hooks`); executado de ponta a ponta com a suíte verde.
- **Testes de caracterização:** D-001 (pedido fantasma no 400 do PDV), D-002 (subtotal do cliente
  zera o frete), D-003 (frete somado por item no faturamento). Passam **porque os bugs existem**.

**Por quê**
- AGENTS.md §4/R1: backup verificado + restore testado antes de qualquer escrita; suíte confiável,
  baseline medido e plano de rollback. Sem isso, a R2 corrigiria bugs sobre um "verde" falso.

**Evidência**
| Comando | Resultado |
| :-- | :-- |
| `scripts/test.sh` | **Ran 206 tests ... OK** (15 s), sem `collectstatic` |
| `scripts/coverage.sh` | **84%** (1492 stmts, 236 missed) |
| `scripts/lint.sh --select E9,F63,F7,F82` | **0 erros** (gate bloqueante) |
| `scripts/lint.sh --statistics` | 166 achados advisory (56 auto-fixáveis) |
| `black --check backend` | 49 de 62 arquivos a reformatar (advisory) |
| `gitleaks dir .` | 0 (o cert local `nginx/certs/` é gitignored) |
| `gitleaks git . --all` | 2 achados no `.env` de `57fd19a` (D-015 — rotação humana) |
| backup + verify | 27 tabelas / 199 linhas / 0 divergências; teste negativo → exit 1 |

**Commit**
- `feat(backup): stack 3-2-1 com dump logico, Borg criptografado e rclone offsite` (`a26f1c8`)
- `docs(backup): runbook de restore, evidencias da R1 e pendencias` (`b076539`)
- `test/tooling` e `test(characterization)` desta sessão (ver `git log`).

**Docs**
- `docs/BASELINE.md` · `docs/R1-PLANO-ROLLBACK.md` · `docs/BACKUP.md` · `docs/DIVIDA.md`
  (seção "Atualizações da R1") · `docs/PROGRESSO.md` · `README.md` · este `LOG.md`.

**Pendente (aguarda o humano)**
- Rotação dos segredos expostos no histórico (D-015) e configuração real do offsite/Telegram do backup.
- Gate humano da R1 após revisão.

## 2026-11-14 — R1: suíte não depende mais do `.env` do host

**O que** — `settings.py`: HSTS, `SECURE_SSL_REDIRECT` e cookies `Secure` não são ligados durante
`manage.py test` (flag `TESTING`).

**Por quê** — com `DEBUG=False` no `.env` de produção (o correto), o runner — que força `DEBUG=False`
— devolvia 301 em toda requisição e a suíte acusava 123 falhas falsas, mascarando o resultado real.

**Evidência** — `scripts/test.sh` com `DEBUG=False` no `.env` → `Ran 206 tests ... OK`.

## 2026-11-14 — Remoção do GitHub Actions (recomeço do CI/CD)

**O quê** — removido `.github/workflows/ci.yml` e as referências operacionais ao pipeline
(README, comentários de `requirements-dev.txt`, `pyproject.toml`, `.coveragerc`, `scripts/`,
`BASELINE.md`, `PROGRESSO.md`). No GitHub: proteção da `main`, secrets `DEPLOY_*`, variable
`DEPLOY_ENABLE`, environment `production` e histórico de execuções apagados.

**Por quê** — decisão do humano: recomeçar o CI/CD do zero.

**Impacto** — não há mais deploy automático. A produção segue no ar no último commit implantado.
Lint, testes e cobertura continuam disponíveis localmente (`scripts/lint.sh`, `scripts/test.sh`,
`scripts/coverage.sh`) e no hook `pre-push`. Entradas anteriores deste LOG mantidas como histórico.

## 2026-11-14 — CI/CD refeito: push na main → gates → deploy restrito

**O quê** — `.github/workflows/ci.yml` restaurado (gates validados: lint, testes, Semgrep, Gitleaks,
Trivy SCA/imagem) com job `deploy` novo: SSH com chave dedicada que na VPS só executa
`/home/kleber/deploy-m2.sh` (`command=...,restrict`), recebendo apenas o SHA testado. Script versionado
em `scripts/vps/deploy-m2.sh`. Secrets no environment `production` (só `main`). `scripts/test.sh`
cria os pontos de montagem `backend/media`/`staticfiles` (clone novo falhava no `pre-push`).

**Por quê** — o deploy anterior dava shell completo ao runner. Agora a chave vazada só conseguiria
reimplantar um commit que já está na `main`.

**Evidência** — testes na VPS: comandos arbitrários, injeção (`<sha>; id`), SHA inválido e port forward
recusados; deploy do commit atual → healthy; voltar a commit antigo sem `--rollback` → recusado.

## 2026-11-14 — Deploy garante a rede externa `web`

**O quê** — `scripts/vps/deploy-m2.sh` cria a rede `web` quando ela não existe, antes do
`docker compose up`.

**Por quê** — `web` é `external: true` no compose, que não a cria. Em host novo ou após um prune,
o deploy falhava com `network web declared as external, but could not be found` e os containers
não subiam.

**Evidência** — `bash -n` OK, `shellcheck` (imagem estável) exit 0, sem novos avisos.

**Commit** — pendente de push.

**Docs** — este LOG; README → Troubleshooting ("network web not found").

## 2026-11-14 — Borda TLS no Traefik; nginx da app deixa de redirecionar (D-060)

**O quê** — `nginx/nginx.conf` passa a servir a aplicação no `listen 80` (consumido pelo Traefik) e
mantém o `443` só para diagnóstico. Locations comuns extraídas para
`nginx/snippets/app-locations.conf`, copiado no `nginx/Dockerfile`. `X-Forwarded-Proto` preservado
por `map`.

**Por quê** — o `301 https://$host:8443` desviava o tráfego da borda para o certificado local,
contornando o Let's Encrypt (D-060). Acesso público agora usa o TLS do Traefik.

**Evidência** — `docker build` OK; `nginx -t` OK; teste em rede isolada: HTTP `:80` responde 404 do
upstream (sem 301) e HT​TPS `:443` responde 404; `X-Forwarded-Proto: https` chega ao upstream como
`https`, e sem header como `http`.

**Commit** — pendente de push.

**Docs** — este LOG, `docs/DECISOES.md` (ADR-001), `docs/DIVIDA.md` (D-060), `docs/01-ARQUITETURA.md`, README.

## 2026-11-14 — `unhealthy` local por imagem web desatualizada

**O quê** — `docker compose build web nginx` seguido de `docker compose up -d`; os três serviços
ficaram `healthy` e a aplicação responde em `localhost`.

**Por quê** — a imagem local `m2moda-masculina-web` era anterior ao commit do endpoint `/healthz`:
dentro do container não havia `m2shop/views.py` nem a rota, então o healthcheck recebia 404 e o
`m2-nginx` não subia (`depends_on: service_healthy`). Não era falha de código nem de configuração.

**Evidência** — `curl http://localhost:8080/` → 200 (título da home); `/healthz` → 200 em HTTP e
HTTPS; `/admin/` → 302 (login); `/static/admin/css/base.css` → 200; `docker compose ps` com
`m2-django`, `m2-mysql` e `m2-nginx` healthy.

**Commit** — sem mudança de código; apenas registro.

**Docs** — este LOG.

## 2026-11-14 — Botão "Comprar" passa a se chamar "Adicionar ao Carrinho"

**O quê** — rótulo dos botões da vitrine (home, listagem, detalhe e relacionados) trocado de
"Comprar"/"Comprar Agora" para "Adicionar ao Carrinho". Só texto: `onclick`, `data-product`,
classes e rotas inalterados.

**Por quê** — o botão já executava `openQuickModal`/`addToCart` (não finaliza compra); o rótulo
agora descreve a ação real e fica igual ao do modal rápido (`base.html`) e da versão mobile.

**Evidência** — `./scripts/test.sh` → 216 testes OK (3 novos de regressão em `catalog/tests.py`).

**Commit** — branch `feat/botao-adicionar-carrinho`.

**Docs** — este LOG.

## 2026-11-14 — Carrinho no canto superior direito

**O quê** — header desktop: ordem dos ícones passa a ser busca → menu → **carrinho** (último);
`.nav` encolhe e rola na horizontal (barra oculta) e `.header-actions` não encolhe. Header
mobile (`/m/`): carrinho trocou de lugar com o ícone de Vendas e ficou no canto.

**Por quê** — com 7+ categorias o menu empurrava busca e carrinho para fora da tela em 1280px
(carrinho em x≈1469, rolagem horizontal na página). Pedido do PO: carrinho no canto direito.

**Evidência** — navegador local 1280px: carrinho em x≈1175–1208, `scrollWidth` 1265 < 1280,
clique abre `.cart-sidebar`; `/m/` 375px com o carrinho no canto. `./scripts/test.sh` → 218 OK
(2 testes novos de ordem do header).

**Commit** — branch `feat/botao-adicionar-carrinho`.

**Docs** — este LOG.

## 2026-11-14 — Botões + e − do carrinho

**O quê** — carrinho lateral: o "Qtd: N" em texto e os botões −/+ soltos (sem estilo, esticados
ao lado da lixeira) viraram um contador `[− N +]` abaixo do preço, com a lixeira à direita.
`.qty-control` (página `/carrinho/` e lateral): botões 38px (32px na lateral), cantos
arredondados, hover na cor de destaque, `:focus-visible` e `type="button"` + `aria-label`.

**Por quê** — pedido do PO; na lateral os botões quase não eram clicáveis e não mostravam a
quantidade junto deles.

**Evidência** — navegador local 1280px: na lateral + muda 2→3 e − volta para 2, badge
acompanha; `./scripts/test.sh` → 219 OK (1 teste novo em `StoreCartTest`).

**Commit** — branch `feat/botao-adicionar-carrinho`. Edições paralelas de terceiros (lixeira
colada no contador em `style.css`, `mobile/app.css`, `mobile/catalog/cart.html`) ficaram fora do
commit, no working tree.

**Docs** — este LOG.

## 2026-11-14 — Revisão do 6f37244 (lixeira do carrinho) + CSS versionado no mobile

**O quê** — (1) desktop: `.cart-item-remove` vira botão solto 38×38 com cantos arredondados (o
`border-left`/canto direito de "encaixe" deixava uma linha solta, pois a lixeira fica depois do
total, não colada ao `.qty-control`); (2) mobile `/m/carrinho/`: `aria-label` em −, + e lixeira;
(3) `mobile/base.html`, `mobile/sales/*.html` e `catalog/sales_login.html` passam a usar
`static_versioned` nos CSS, como o `base.html` desktop.

**Por quê** — revisão pedida pelo PO. O item 3 é pré-existente e bloqueava a entrega: `/static/`
sai com `Cache-Control: public, immutable` por 30 dias e os links mobile não tinham `?v=`, então o
navegador local manteve o CSS antigo (lixeira preta em vez de vermelha) — o mesmo ocorreria com
clientes após o deploy.

**Evidência** — navegador local: lixeira desktop 38×38 sem borda; mobile lixeira `rgb(220,53,69)`
e `app.css?v=…`; `./scripts/test.sh` → 220 OK (1 teste novo em `mobile.tests`).

**Commit** — branch `feat/botao-adicionar-carrinho`.

**Docs** — este LOG.

## 2026-11-14 — BACKLOG criado com itens de carrinho/WhatsApp

**O quê** — Criado `docs/BACKLOG.md` com 4 novos itens (B-001 a B-004) e 8 itens já implementados (I-001 a I-008) como referência.

**Por quê** — Usuário solicitou: (1) modal com mais opções após "Adicionar ao Carrinho"; (2) WhatsApp para vendedor ao finalizar pedido. Itens existentes documentados para evitar duplicação.

**Evidência** — `docs/BACKLOG.md` criado; `docs/PROGRESSO.md` atualizado (R5 → Em andamento).

**Commit** — pendente.

**Docs** — este LOG, `BACKLOG.md`, `PROGRESSO.md`.

---

## 2026-11-22 — Auditoria de status do backlog (análise profunda)

**O quê** — Reconferência de todos os itens de `backlog.md` (raiz) e `docs/BACKLOG.md` contra o
código atual, `git log` e a suíte. Status marcado item a item com evidência `arquivo:linha`;
`DIVIDA.md` ganhou a seção de atualização; `docs/BACKLOG.md` ganhou a verificação de B-001..B-004,
I-001..I-008 e das dívidas relacionadas.

**Por quê** — O produto mudou desde o R0 (contas de cliente removidas, CI/backup/infra avançaram),
mas o backlog ainda listava itens obsoletos como pendentes e dívidas já corrigidas como abertas.

**Evidência**
| Verificação | Resultado |
| :-- | :-- |
| `./scripts/test.sh` | **Ran 220 tests ... OK** (89 s) |
| `docker compose ps` | `m2-django`, `m2-mysql`, `m2-nginx` **healthy** |
| Bug do login mobile | reproduzido: `POST /m/vendas/entrar/` com senha errada devolve 200 com `mobile-login-error visible`, sem `errorlist`/`Usuário ou senha inválidos` (`mobile/sales/login.html:135`) |
| `.env` no git | `git ls-files` lista só `.env.example`; histórico ainda contém segredos (D-015) |
| `axes`/`defender`/`captcha` | ausentes em `requirements.txt` e `settings.py` |
| CSP `base-uri` | presente (`catalog/middleware.py:9`) |
| dual cart | resolvido por remoção do login de cliente (`accounts/signals.py:1-2`) |
| `Order.user` | ainda nullable (`orders/models.py:23-27`) |
| `SESSION_COOKIE_DOMAIN` | ausente (`settings.py:104-105`) |
| `LOGGING` | ausente em `settings.py` |
| `/healthz` | presente (`m2shop/views.py`) e usado nos healthchecks |
| CI/CD | `.github/workflows/ci.yml` (lint, testes, Semgrep, Gitleaks, Trivy, deploy restrito) |
| Backup | `scripts/backup/` + perfil `backup` + restore testado |

**Achados novos**
- `Order.__str__` quebra com pedido anônimo (`orders/models.py:52-53`) → D-081.
- D-080 está só parcialmente corrigido: templates ok, mas `catalog/views.py:118,210,291` ainda
  chamam `product.image.url` sem guarda (PDV e busca).
- Contagem de testes defasada na documentação (README 203, BASELINE 206, real 220).

**Commit** — pendente.

**Docs** — `backlog.md`, `docs/BACKLOG.md`, `docs/DIVIDA.md`, `README.md`, este LOG.


---

## 2026-12-01 — Notificação de novos pedidos por WhatsApp (B-002/B-003)

**O quê** — Novo receiver `post_save` em `Order` (`backend/orders/signals.py`, registrado em
`backend/orders/apps.py`) monta o resumo completo da venda (canal, cliente, entrega, itens,
frete, total, pagamento) e dispara a notificação **após o commit** da transação. O número do
vendedor vem de `WHATSAPP_SELLER_NUMBER` (default `5565984167583`). Sem `WHATSAPP_WEBHOOK_URL`
o sistema apenas registra o link `wa.me` no log; com a URL, envia JSON para o gateway
(n8n/Zapier/WhatsApp Business API). Cobre os dois fluxos (checkout do site e PDV) sem tocar nas
views.

**Por quê** — B-002/B-003: o lojista precisa receber os dados da venda no WhatsApp assim que o
pedido é confirmado. Um sinal evita duplicar a lógica em `store_checkout` e `sales_checkout`.

**Segurança** — CPF sempre mascarado (`123.*****00`); caracteres de controle removidos e campos
truncados; deduplicação por pedido via cache; falha de rede no webhook não derruba o checkout;
envio só após commit (pedido com rollback não notifica). Achados registrados como D-082..D-086
em `docs/DIVIDA.md` e `docs/BACKLOG.md`.

**Evidência**
| Comando | Resultado |
| :-- | :-- |
| `scripts/test.sh orders` | **Ran 19 tests ... OK** (7 novos de WhatsApp) |
| `scripts/test.sh` | **Ran 227 tests ... OK** (93 s) |
| `scripts/lint.sh --output-format=concise` | 0 achados em `orders/signals.py`, `apps.py`, `tests.py` |

**Configuração** — `.env.example` ganhou `WHATSAPP_SELLER_NUMBER`, `WHATSAPP_NOTIFY_ENABLED`,
`WHATSAPP_WEBHOOK_URL`, `WHATSAPP_WEBHOOK_TOKEN`, `WHATSAPP_WEBHOOK_TIMEOUT`,
`WHATSAPP_LOG_WA_URL` e `WHATSAPP_LOG_LEVEL`. Para entrega automática real, configurar o webhook
do gateway de WhatsApp.

**Riscos / pendências**
- Sem `WHATSAPP_WEBHOOK_URL`, a mensagem **não é entregue**; o link `wa.me` fica disponível no log
  (somente se `WHATSAPP_LOG_WA_URL=1`; por padrão, só em `DEBUG`).
- O POST ao webhook é síncrono (timeout `WHATSAPP_WEBHOOK_TIMEOUT`, default 5 s). Em volume alto,
  avaliar fila/thread (novo item de dívida).
- Enquanto D-001 não for corrigido, um checkout do PDV que falha por estoque ainda commita o
  pedido (bug existente) e, portanto, dispara a notificação.

**Commit** — pendente.

**Docs** — este LOG, `docs/BACKLOG.md` (B-002/B-003 + D-082..D-086), `docs/DIVIDA.md`, `.env.example`.

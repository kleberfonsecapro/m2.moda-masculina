# Backlog — M2 Moda Masculina

> **Auditoria de status — 2026-11-22.** Verificado no código, no `git log` e na suíte
> (`./scripts/test.sh` → **220 testes OK**). Legenda:
> ✅ implementado · 🟡 parcial · ❌ pendente · ⚪ obsoleto (o fluxo deixou de existir) · ❓ depende do ambiente/humano.
> Itens de produto (B-00x / I-00x) ficam em `docs/BACKLOG.md`; dívida técnica em `docs/DIVIDA.md`.

## 🐛 Bugs

- [ ] ❌ **Login do PDV mobile não dá feedback de senha inválida** — **confirmado em 2026-11-22** no `mobile/sales/login.html`, o JS detecta erro de login procurando no HTML retornado as strings `'Usuário ou senha inválidos'` ou `'errorlist'`, mas o `AuthenticationForm` do Django retorna a mensagem padrão "Por favor, entre com um nome de usuário e senha corretos..." e o template renderiza a classe `mobile-login-error`, não `errorlist`. Logo o `else` do JS redireciona para `/m/vendas/` (não logado) e o `login_required` volta para `/m/vendas/entrar/` — usuário vê "nada aconteceu". **Reproduzido:** `POST /m/vendas/entrar/` com credenciais erradas devolve 200 com `mobile-login-error visible` e **sem** nenhuma das strings procuradas (`login.html:135`). Fix sugerido: no `else`, verificar `response.ok`/presença de `mobile-login-error.visible` no HTML, ou deixar o navegador processar a submissão síncrona (fallback nativo).

## 🚨 Críticos (antes do deploy)

- [x] ✅ **Remover `.env` do git** — feito. `git ls-files` só lista `.env.example`; `.env` está no `.gitignore` e não é rastreado. ⚠️ O histórico **ainda contém** os segredos (D-015) — remoção do working tree não apaga o passado.
- [ ] ❓ **Rotacionar credenciais** — **não verificável pelo agente** e sem evidência de rotação; D-015 segue aberto. A rotação de `SECRET_KEY`, senhas MySQL e `ADMIN_PASSWORD` é humana.
- [ ] ❓ **Criar `.env` de produção** — depende do ambiente. O `.env` local está em modo dev (`DEBUG=True`, `ALLOWED_HOSTS` locais); não há `.env` de produção no repositório (correto). O `.env.example` já documenta `DEBUG=False` para produção.
- [ ] ⚪ **Configurar email SMTP de verdade** — **obsoleto**: o site público não tem mais contas de cliente, verificação de email nem password reset (`README.md:78,273-275`). SMTP virou opcional (sem valores, backend de console). O `.env` local aponta para o host placeholder `smtp.seudohosting.com.br`.

## 🔒 Segurança

- [ ] ❌ **Adicionar `django-axes` ou `django-defender`** — não implementado. `requirements.txt` não tem nenhum dos dois; o único rate limit é o do newsletter (`catalog/views.py:554`, por IP, não por conta).
- [ ] ❌ **Adicionar reCAPTCHA/hCaptcha** no registro e login — não implementado; nenhuma referência no código/requirements. (O registro de cliente foi removido; resta o login do PDV.)
- [x] ✅ **Forçar HTTPS no nginx** — **resolvido de outra forma** (ADR-001, commit `25a8ce3`): o redirect HTTP→HTTPS é feito pelo **Traefik** na borda; o nginx da aplicação serve HTTP interno e preserva `X-Forwarded-Proto`. O nginx **não** redireciona por design.
- [ ] ❌ **Validar URLs de redes sociais** server-side — não implementado: os campos são `URLField` genéricos (`catalog/models.py:187-196`), sem allowlist de domínio (instagram/facebook/youtube/tiktok/twitter).
- [x] ✅ **Adicionar `base-uri 'self'`** na CSP — implementado em `catalog/middleware.py:9`.

## 🏗️ Arquitetura

- [x] ✅ **Resolver dual cart system** — **resolvido por remoção**: o login de cliente foi removido (`accounts/signals.py:1-2`, `accounts/views.py`), a loja usa carrinho em sessão e o PDV usa carrinho em banco. Não há mais dois carrinhos para o mesmo usuário, então não há o que sincronizar.
- [ ] ❌ **Remover nullable de `Order.user`** — ainda `blank=True, null=True` (`orders/models.py:23-27`). **Agravante novo:** `Order.__str__` usa `self.user.username` (`orders/models.py:52-53`) e quebra com `AttributeError` em pedido anônimo (todo pedido do site grava `user=None` em `catalog/views.py:483`).
- [x] ✅ **Criar `.env.example` definitivo** — feito: inclui `SITE_URL`, `ADMIN_PASSWORD`, `EMAIL_*` e todo o bloco de backup (`BORG_PASSPHRASE`, `RCLONE_*`, `TELEGRAM_*`), com comentários.

## 🧪 Testes

- [ ] ⚪ **Testar fluxo completo de registro + email verification** — **obsoleto**: o registro de clientes foi removido (`accounts/views.py`, `accounts/forms.py`).
- [ ] ⚪ **Testar password reset** — **obsoleto**: não existe fluxo de reset de cliente.
- [ ] ❌ **Testar rate limiting** — não implementado para login; o rate limit do newsletter (`5/m`) não tem teste (D-037). O cenário "6 registros em 1 min" não existe mais.
- [ ] ⚪ **Testar cart sync** — **obsoleto**: não há mais login de cliente nem migração session→DB.
- [ ] 🟡 **Testar CSRF nas mutations POST** — **parcial**: há 1 teste dedicado (`shipping/tests.py:152`), mas as chamadas AJAX do catálogo/PDV (`add_to_cart`, `update_cart`, `sales_*`) não têm teste de CSRF.

## 🐳 Docker/Infra

- [x] ✅ **Reconstruir imagem Docker** — feito no ambiente local: `docker compose ps` mostra `m2-django`, `m2-mysql` e `m2-nginx` **healthy**, com imagem `m2moda-masculina-web:latest` de 2026-11-22.
- [x] ✅ **Verificar healthcheck do banco** — feito: `db` tem `mysqladmin ping` (`docker-compose.yml:26-32`) e `web` depende de `service_healthy` (`:47-49`).
- [x] ✅ **Verificar redes isoladas** — feito: `db-network` é `internal: true` (`docker-compose.yml:145-146`), o MySQL não publica porta e o `web` participa de `web` + `db-network`.
- [ ] ❌ **Adicionar `SESSION_COOKIE_DOMAIN`** — não configurado (`settings.py:104-105`). Só é necessário se houver subdomínios; hoje não há.

## 📝 Documentação

- [ ] 🟡 **README desatualizado** — **parcial**: já reflete a loja anônima e o PDV como única autenticação (`README.md:78,273-275`), mas a contagem de testes está **203** (`README.md:108`) contra **220** reais.
- [x] ✅ **Documentar variáveis de ambiente** — feito no `.env.example` (Django, banco, SMTP, domínio, backup, Telegram).
- [ ] 🟡 **ADR para decisões arquiteturais** — **parcial**: existe só o ADR-001 (TLS/Traefik) em `docs/DECISOES.md`. Faltam ADRs para a remoção das contas de cliente/dual cart e para a política de CSP.

## 💡 Melhorias (pós-deploy)

- [ ] ❌ **Logs estruturados** — não implementado: não há `LOGGING` em `settings.py`; `print()` e logging padrão continuam.
- [ ] 🟡 **Monitoramento** — **parcial**: `/healthz` existe (`m2shop/views.py`) e é usado pelos healthchecks do Compose/nginx; não há métricas nem alertas de aplicação.
- [x] ✅ **CI/CD** — feito: `.github/workflows/ci.yml` com lint, testes, Semgrep, Gitleaks, Trivy e deploy restrito por forced command.
- [x] ✅ **Backup automático** — feito: `scripts/backup/` (dump → Borg → rclone → Telegram), perfil `backup` no Compose e restore testado em `docs/BACKUP.md`.

---

## Resumo da auditoria

| Status | Qtde | Itens |
| :-- | --: | :-- |
| ✅ Implementado | 10 | `.env` fora do git · HTTPS na borda · `base-uri` · dual cart · `.env.example` · rebuild · healthcheck DB · redes isoladas · CI/CD · backup |
| 🟡 Parcial | 4 | CSRF nos POSTs · README · ADRs · monitoramento |
| ❌ Pendente | 9 | bug do login mobile · axes/defender · reCAPTCHA · validação de URLs sociais · `Order.user` nullable · rate limit · `SESSION_COOKIE_DOMAIN` · logs estruturados |
| ⚪ Obsoleto | 4 | SMTP real · testes de registro/verificação · password reset · cart sync |
| ❓ Ambiente/humano | 2 | rotação de credenciais · `.env` de produção |

**Achados novos desta auditoria:** (1) `Order.__str__` quebra com pedido anônimo (`orders/models.py:52-53`); (2) D-080 está só parcialmente corrigido — templates ok, mas `catalog/views.py:118,210,291` ainda chamam `product.image.url` sem guarda; (3) a documentação de baseline está defasada (206/203 vs 220 testes reais).

# AIOS Task Distribution — PROJECT_IO
> **Source**: IMPLEMENTATION_PLAN_V2.md
> **Dispatcher**: Architect (Aria)

---

## 👨‍💻 AGENT: @dev (Software Engineer)
**Context**: Implementação de nova fonte de dados (Twitter/X) e correção de bugs críticos identificados na auditoria.

### 🔨 Task 1: Backend — Analista X/Twitter (Sprint 1)
- [x] **Criar Service**: Implementar `project_io/scraper/twitter_service.py` (Opção A - API Oficial).
  - Usar Bearer Token do `.env`.
  - Implementar métodos: `collect_person_twitter`, `get_user_tweets`.
- [x] **Criar Scraper Fallback**: Implementar `project_io/scraper/twitter_scraper_service.py` (Opção B - Selenium).
  - Lógica de fallback automático quando API retornar 429.
- [x] **Expor Endpoints**: Atualizar `scraper/app.py`:
  - `POST /twitter/collect` (Unificado).
  - `GET /twitter/search`.

### 🔨 Task 2: Frontend — Integração e Bugs (Sprint 2 & 3)
- [x] **CreateMindModal**:
  - Adicionar campo "Twitter Handle" (opcional).
  - Exibir badge de método utilizado (API vs Scraper).
- [x] **MindCard Fix (CRÍTICO)**:
  - Corrigir contagem de Drivers (atualmente mostra `-`).
  - Implementar lógica real de count.
- [x] **CognitiveProfile Fixes**:
  - Implementar "Empty States" para RadarChart e BarChart (evitar crash).
  - Adicionar Spinner/Loading state no carregamento do perfil.

---

## 🎨 AGENT: @ux-design-expert (Uma)
**Context**: Garantia de Qualidade de Interface e Experiência do Usuário.

### 🧐 Task 3: Frontend Quality Review
- [x] **Executar Checklist**: Validar implementação contra a seção 4 do `IMPLEMENTATION_PLAN_V2.md`.
- [x] **Validação Visual**:
  - Verificar responsividade (mobile vs desktop).
  - Confirmar feedback visual (loading spinners, mensagens de sucesso/erro).
  - Avaliar consistência do Design System (cores, tipografia Inter).

---

## 🗄️ AGENT: @data-engineer (Dara)
**Context**: Validação do fluxo de dados não-estruturados.

### 💾 Task 4: ETL Validation
- [x] **Schema Check**:
  - Confirmar se a tabela `contents` suporta `source_type='tweet' | 'reply' | 'retweet'` sem alterações de schema (campo é text/varchar?).
  - Verificar unicidade: garantir que tweets não sejam duplicados na coleta recorrente (tweet_id como identificador único no metadata?).
- [x] **Data Integrity**:
  - Monitorar falhas de encoding (UTF-8) em tweets com emojis.

---

## 🏃 AGENT: @github-devops (Gage)
**Context**: Gestão de código e deploy.

### 🚀 Task 5: CI/CD & Deploy
- [x] **Env Vars**: Garantir que `TwITTER_BEARER_TOKEN` esteja configurado no ambiente de produção/preview.
- [x] **Python Deps**: Adicionar deps necessárias no `requirements.txt` do scraper (se houver novas além de `requests`).

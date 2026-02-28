# DeepSearch 2.0 — Plano de Implementação Revisado

> **Versão:** 2.1-revised  
> **Data:** 2026-02-27  
> **Status:** MVP — Zero APIs pagas (exceto LLM dos agentes)  
> **Stack principal:** Crawl4AI · BrowserMCP · twikit · scrapetube · instaloader · PRAW

---

## Índice

1. [Mudanças Críticas em Relação ao Plano Original](#1-mudanças-críticas)
2. [Stack Revisada](#2-stack-revisada)
3. [Arquitetura Revisada](#3-arquitetura-revisada)
4. [Estratégia por Plataforma](#4-estratégia-por-plataforma)
5. [Fases de Implementação Revisadas](#5-fases-de-implementação-revisadas)
6. [Estrutura de Arquivos](#6-estrutura-de-arquivos)
7. [Configurações de Ambiente](#7-configurações-de-ambiente)
8. [Fallback Chains](#8-fallback-chains)
9. [Gestão de Cookies e Sessões](#9-gestão-de-cookies-e-sessões)
10. [Circuit Breaker e Rate Limiting](#10-circuit-breaker-e-rate-limiting)
11. [Riscos Revisados](#11-riscos-revisados)

---

## 1. Mudanças Críticas

### ❌ Removido do plano original

| Item removido | Motivo | Substituto |
|---|---|---|
| `snscrape` | Quebrado desde 2023, sem manutenção | `twikit` |
| `2Captcha / Anti-Captcha` | Pago, viola premissa do MVP | Evitar CAPTCHA via rate limit + Crawl4AI |
| `Selenium` puro | Frágil, pesado, detectável | Crawl4AI + BrowserMCP |
| `undetected-chromedriver` | Manutenção instável | Crawl4AI (anti-detection nativo) |
| LinkedIn scraping direto | Ban garantido em < 10 requests | Google `site:linkedin.com` queries |
| Paralelismo total entre plataformas | Auto-destruição por ban simultâneo | Fila com prioridade + rate limit por domínio |

### ✅ Adicionado / Corrigido

| Item | Motivo |
|---|
| **Crawl4AI** como núcleo de extração | Unifica rendering JS, anti-detection e extração |
| **BrowserMCP** para flows complexos | Automação browser com contexto de cookies |
| **twikit** para Twitter | Biblioteca ativa, usa cookies de sessão |
| **scrapetube** para discovery YouTube | Busca sem API, complementa yt-dlp |
| **PRAW** para Reddit | API oficial gratuita e generosa |
| **Wikidata SPARQL** para Identity Resolution | Gratuito, confiável para pessoas públicas |
| **Cookie Session Manager** | Gerencia cookies do Instagram, LinkedIn, Twitter |
| **Circuit Breaker por plataforma** | Isola falhas, evita ban em cascata |
| **Checkpoint/Resume de jobs** | Não perde progresso em scraping longo |
| **Rate limiter por domínio** | Controle granular, não global |

---

## 2. Stack Revisada

### Core

```txt
# Web Scraping / Browser
crawl4ai>=0.4.0               # Núcleo: rendering JS, extração, anti-detection
playwright>=1.41.0            # Dep do Crawl4AI
httpx>=0.26.0                 # Async HTTP client
aiohttp>=3.9.3                # Async HTTP alternativo
curl-cffi>=3.164.0            # cURL com bypass Cloudflare

# HTML Parsing
beautifulsoup4>=4.12.3
lxml>=5.1.0
selectolax>=0.3.21
trafilatura>=1.6.14           # Fallback extração de artigos

# Search Engines (sem API)
duckduckgo-search>=6.0.0      # Lib mais estável que ddg5
```

### Plataformas

```txt
# YouTube (sem API)
scrapetube>=2.5.1             # Discovery de vídeos sem API
yt-dlp>=2024.1.5              # Metadados e download
youtube-transcript-api>=0.6.1 # Transcrições sem API

# Twitter/X (sem API paga)
twikit>=2.0.0                 # Scraping via cookies de sessão

# Reddit (API gratuita)
praw>=7.7.1                   # API oficial, tier gratuito generoso

# Instagram (via cookies)
instaloader>=4.10.3           # Scraping com sessionid cookie

# Podcasts / RSS
feedparser>=6.0.10            # RSS/Atom
listennotes-api>=2.1.0        # Busca podcasts (tier gratuito: 10k/mês)

# Content
readability-lxml>=0.8.1       # Fallback extração
```

### Identity & Data

```txt
# Identity Resolution
SPARQLWrapper>=2.0.0          # Wikidata queries

# Data
pandas>=2.2.0
pydantic>=2.5.3
tenacity>=8.2.3               # Retry logic
asyncio-throttle>=1.0.2       # Rate limiting async

# Cache / DB
redis>=5.0.1
sqlalchemy>=2.0.25
aiosqlite>=0.20.0             # SQLite async (checkpoint de jobs)

# Logging
loguru>=0.7.2
```

### Removidas

```txt
# NÃO usar:
# snscrape           — morto para Twitter
# selenium           — substituído por Crawl4AI
# undetected-chromedriver — substituído por Crawl4AI
# 2captcha           — pago
# cloudscraper       — substituído por curl-cffi
# insta-scrape       — substituído por instaloader
```

---

## 3. Arquitetura Revisada

```
┌────────────────────────────────────────────────────────────────────┐
│                     DEEPSEARCH 2.0 REVISED                         │
│                   (Zero APIs pagas | LLM only)                     │
└────────────────────────────────────────────────────────────────────┘

INPUT: "Naval Ravikant"
         │
         ▼
┌─────────────────────────────┐
│   IDENTITY RESOLVER         │
│   Wikidata SPARQL           │──► {twitter: @naval, yt_channel: UC...,
│   + Google Knowledge Card   │     instagram: naval, reddit: u/naval}
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────────┐
│                   JOB QUEUE (prioridade, não paralelo puro)     │
│                                                                 │
│   Ordem: YouTube → Web/Blogs → Reddit → Podcasts → Twitter     │
│          → Instagram → LinkedIn (via Google)                    │
│                                                                 │
│   Rate limit: por domínio | Circuit breaker: por plataforma    │
└───────┬─────────────────────────────────────────────────────────┘
        │
        ├──────────────────────────────────────────────┐
        │                                              │
        ▼                                              ▼
┌──────────────────────┐                 ┌────────────────────────┐
│  PLATFORM SCRAPERS   │                 │  WEB DISCOVERY LAYER   │
│                      │                 │                        │
│ YouTube:             │                 │ DuckDuckGo (primary)   │
│  scrapetube          │                 │ Bing HTML (secondary)  │
│  yt-dlp (metadata)  │                 │ Google via Crawl4AI    │
│  transcript-api      │                 │  (tertiary)            │
│                      │                 │                        │
│ Twitter:             │                 │ Query templates:       │
│  twikit + cookies   │                 │ "{name}" site:medium   │
│  Nitter (fallback)  │                 │ "{name}" interview     │
│                      │                 │ "{name}" podcast       │
│ Reddit:              │                 │ "{name}" site:linkedin │
│  PRAW (API free)    │                 └────────────────────────┘
│                      │
│ Instagram:           │
│  instaloader         │
│  + sessionid cookie  │
│                      │
│ LinkedIn:            │
│  Google queries      │
│  (sem scraping       │
│   direto)            │
│                      │
│ Podcasts:            │
│  feedparser (RSS)    │
│  ListenNotes free    │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────────────────────────────────┐
│              CRAWL4AI EXTRACTION LAYER           │
│                                                  │
│  Para cada URL descoberta:                       │
│  ├─ JS rendering automático                     │
│  ├─ Cookie injection (Instagram, LinkedIn)      │
│  ├─ Extração de conteúdo principal              │
│  ├─ Anti-detection nativo                       │
│  └─ Fallback: trafilatura → readability         │
└──────────────────────┬───────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│         CHECKPOINT STORE (SQLite + Redis)        │
│                                                  │
│  job_id → {                                      │
│    status, items_found,                          │
│    failed_sources, resume_token,                  │
│    last_checkpoint_at                            │
│  }                                               │
└──────────────────────┬───────────────────────────┘
                       │
                       ▼
             OUTPUT JSON / DB Insert
```

---

## 4. Estratégia por Plataforma

### 4.1 YouTube

**Abordagem:** `scrapetube` para discovery + `yt-dlp` para metadados + `youtube-transcript-api` para transcrições

```python
# Discovery (sem API)
import scrapetube

videos = scrapetube.get_search("Naval Ravikant interview", limit=30)

# Metadados + transcrição
from youtube_transcript_api import YouTubeTranscriptApi

transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=["pt", "en"])
```

**Fallback chain:**
```
scrapetube → yt-dlp ytsearch: → Invidious API → Google "site:youtube.com {nome}"
```

**Limites seguros:** ~50 buscas/hora, delays de 2-3s entre requests

---

### 4.2 Twitter/X

**Abordagem:** `twikit` com cookies de sessão de conta sacrificial

```python
import twikit

client = twikit.Client("en-US")

# Login uma vez, salva cookies
await client.login(
    auth_info_1="usuario",
    auth_info_2="email@exemplo.com",
    password="senha"
)
client.save_cookies("twitter_cookies.json")

# Requests subsequentes: carrega cookies
client.load_cookies("twitter_cookies.json")

tweets = await client.search_tweet("Naval Ravikant", "Latest", count=100)
```

**Fallback chain:**
```
twikit (cookies) → Nitter scraping (instâncias públicas) → Google "site:twitter.com {handle}"
```

**Limites seguros:** ~100-150 tweets/sessão, rotacionar entre 2-3 contas sacrificiais

---

### 4.3 Instagram

**Abordagem:** `instaloader` com `sessionid` cookie de conta sacrificial

```python
import instaloader

L = instaloader.Instaloader(
    sleep=True,           # delays automáticos
    quiet=False,
    max_connection_attempts=3
)

# Método 1: Login e salva sessão
L.login("usuario_sacrificial", "senha")
L.save_session_to_file()

# Método 2: Inject cookie direto (mais seguro, sem expor senha)
import browser_cookie3
cookies = browser_cookie3.chrome(domain_name=".instagram.com")
# ou manual:
L.context._session.cookies.update({
    "sessionid": "seu_sessionid",
    "csrftoken": "seu_csrftoken",
    "ds_user_id": "seu_user_id"
})

# Busca perfil
profile = instaloader.Profile.from_username(L.context, "naval")
for post in profile.get_posts():
    print(post.caption, post.date, post.url)
```

**Como obter cookies do Instagram:**
1. Login no Chrome/Firefox normalmente
2. Instalar extensão "EditThisCookie" ou "Cookie-Editor"
3. Exportar cookies do `instagram.com` em JSON
4. Salvar em `secrets/instagram_cookies.json`

**Com Crawl4AI (para páginas específicas):**
```python
from crawl4ai import AsyncWebCrawler

async with AsyncWebCrawler() as crawler:
    result = await crawler.arun(
        url="https://www.instagram.com/naval/",
        cookies=[
            {"name": "sessionid", "value": "...", "domain": ".instagram.com"},
            {"name": "csrftoken", "value": "...", "domain": ".instagram.com"}
        ]
    )
```

**Boas práticas anti-ban:**
- Conta sacrificial (nunca conta pessoal)
- Máximo 50-100 posts por sessão
- Delay mínimo de 3-5s entre requests
- Não scrape stories (mais monitorado)
- Renovar cookies a cada 7 dias

**Fallback chain:**
```
instaloader (cookies) → Crawl4AI + cookies → Google "site:instagram.com {handle}"
```

---

### 4.4 LinkedIn

**Abordagem:** Google queries + cookies de sessão para leitura de posts públicos

> ⚠️ Scraping direto do LinkedIn via Selenium/Playwright resulta em ban em < 10 requests. A estratégia é não scraping direto.

**Estratégia primária — Google como proxy:**
```python
from duckduckgo_search import DDGS

with DDGS() as ddgs:
    results = ddgs.text(
        f'"{person_name}" site:linkedin.com/in/',
        max_results=10
    )
    # Retorna snippets públicos sem acessar LinkedIn diretamente
```

**Estratégia secundária — Crawl4AI com cookies para leitura de posts:**
```python
# Para posts públicos de perfis específicos
result = await crawler.arun(
    url=f"https://www.linkedin.com/in/{slug}/recent-activity/",
    cookies=[
        {"name": "li_at", "value": "seu_li_at_token", "domain": ".linkedin.com"},
        {"name": "JSESSIONID", "value": "...", "domain": ".linkedin.com"}
    ]
)
```

**Cookie `li_at`:** Principal token de sessão do LinkedIn. Obtido via DevTools → Application → Cookies após login.

**Limites seguros:** Máximo 20 perfis/dia, delays de 5-10s

---

### 4.5 Reddit

**Abordagem:** PRAW (API oficial gratuita)

```python
import praw

reddit = praw.Reddit(
    client_id="seu_client_id",       # App gratuito em reddit.com/prefs/apps
    client_secret="seu_secret",
    user_agent="DeepSearch/2.0"
)

# Busca em subreddits
for submission in reddit.subreddit("all").search("Naval Ravikant", limit=50):
    print(submission.title, submission.url, submission.score)
```

**Registro de app:** `reddit.com/prefs/apps` → Create App → script type → gratuito

**Limites:** 100 requests/min no free tier — muito generoso para nosso caso

---

### 4.6 Podcasts

**Abordagem:** RSS feeds + ListenNotes API gratuita

```python
import feedparser
from duckduckgo_search import DDGS

# Descoberta via busca
with DDGS() as ddgs:
    results = ddgs.text(f'"{person_name}" podcast episode RSS feed', max_results=10)

# Parse do feed
feed = feedparser.parse("https://rss.exemplo.com/podcast.xml")
for entry in feed.entries:
    print(entry.title, entry.summary, entry.published)
```

**ListenNotes:** 10.000 requests/mês no free tier. Excelente para discovery de episódios.

---

## 5. Fases de Implementação Revisadas

### Fase 1 — Core Funcional (Semana 1-2)
> Entrega: `/deepsearch` básico funcionando com YouTube + Web

- [ ] Setup ambiente virtual com stack revisada
- [ ] Implementar `CookieSessionManager` (carrega/salva/renova cookies)
- [ ] Implementar `ContentExtractor` com Crawl4AI
- [ ] Implementar `SearchEngineRouter` (DuckDuckGo → Bing → Google)
- [ ] Implementar `YouTubeScraper` (scrapetube + transcript-api)
- [ ] Implementar `RateLimiterPerDomain`
- [ ] Implementar `CircuitBreaker` por plataforma
- [ ] Endpoint `/deepsearch` básico com YouTube + Web
- [ ] Checkpoint store com SQLite

### Fase 2 — Expansão de Fontes (Semana 3-4)
> Entrega: Reddit + Podcasts + Identity Resolution

- [ ] Implementar `RedditScraper` via PRAW
- [ ] Implementar `PodcastScraper` via RSS + ListenNotes
- [ ] Implementar `IdentityResolver` via Wikidata SPARQL
- [ ] Implementar `JobQueue` com prioridade por plataforma
- [ ] Endpoint `/search/universal`

### Fase 3 — Plataformas com Cookies (Semana 5-6)
> Entrega: Twitter + Instagram + LinkedIn

- [ ] Implementar `TwitterScraper` via twikit
- [ ] Implementar `InstagramScraper` via instaloader
- [ ] Implementar `LinkedInScraper` via Google queries + cookies
- [ ] Implementar cookie rotation (múltiplas contas sacrificiais)
- [ ] Documentar processo de renovação de cookies

### Fase 4 — Robustez e Otimização (Semana 7-8)
> Entrega: Sistema production-ready para MVP

- [ ] Implementar checkpoint/resume completo
- [ ] Cache Redis com TTL por fonte
- [ ] Quality score concreto (comprimento, data, presença do nome)
- [ ] Retry com exponential backoff por plataforma
- [ ] Logging estruturado (loguru)
- [ ] Testes de carga

---

## 6. Estrutura de Arquivos

```
deepsearch_v2/
├── app.py                          # Flask entry point
├── requirements.txt                # Stack revisada
├── .env                            # Variáveis de ambiente
│
├── secrets/                        # Cookies e credenciais (gitignore)
│   ├── instagram_cookies.json
│   ├── twitter_cookies.json
│   ├── linkedin_cookies.json
│   └── reddit_credentials.json
│
├── services/
│   ├── deepsearch_engine.py        # Orquestrador principal
│   ├── identity_resolver.py        # Wikidata + Google Knowledge
│   ├── job_queue.py                # Fila com prioridade
│   ├── checkpoint_store.py         # SQLite checkpoint/resume
│   │
│   ├── scrapers/
│   │   ├── youtube_scraper.py      # scrapetube + yt-dlp + transcript-api
│   │   ├── twitter_scraper.py      # twikit (cookies)
│   │   ├── instagram_scraper.py    # instaloader (cookies)
│   │   ├── linkedin_scraper.py     # Google queries + Crawl4AI cookies
│   │   ├── reddit_scraper.py       # PRAW
│   │   ├── podcast_scraper.py      # feedparser + ListenNotes
│   │   └── web_scraper.py          # Crawl4AI genérico
│   │
│   ├── search/
│   │   ├── search_engine_router.py # DuckDuckGo → Bing → Google
│   │   ├── duckduckgo_search.py
│   │   ├── bing_search.py
│   │   └── google_search.py        # Crawl4AI stealth
│   │
│   ├── extraction/
│   │   ├── content_extractor.py    # Crawl4AI + trafilatura fallback
│   │   └── quality_scorer.py       # Score concreto de qualidade
│   │
│   └── infrastructure/
│       ├── cookie_session_manager.py  # Carrega/salva/renova cookies
│       ├── rate_limiter.py            # Por domínio
│       ├── circuit_breaker.py         # Por plataforma
│       └── proxy_manager.py           # Opcional, fase futura
│
├── models/
│   ├── content.py
│   ├── job.py
│   └── platform_identity.py
│
└── tests/
    ├── test_youtube.py
    ├── test_twitter.py
    ├── test_instagram.py
    └── test_deepsearch.py
```

---

## 7. Configurações de Ambiente

```env
# ================================
# DeepSearch 2.0 — Environment
# ================================

# Server
DEEPSEARCH_PORT=5000
ENVIRONMENT=development

# Crawl4AI
CRAWL4AI_HEADLESS=true
CRAWL4AI_BROWSER=chromium

# Search Engines
PREFERRED_SEARCH_ENGINE=duckduckgo
FALLBACK_SEARCH_ENGINES=bing,google
MAX_SEARCH_RESULTS=50

# Rate Limiting (por domínio)
YOUTUBE_REQUESTS_PER_MIN=20
TWITTER_REQUESTS_PER_MIN=10
INSTAGRAM_REQUESTS_PER_MIN=8
LINKEDIN_REQUESTS_PER_MIN=5
REDDIT_REQUESTS_PER_MIN=60
DEFAULT_REQUESTS_PER_MIN=30

# Delays (segundos)
DELAY_MIN=2
DELAY_MAX=5
INSTAGRAM_DELAY_MIN=3
INSTAGRAM_DELAY_MAX=7
LINKEDIN_DELAY_MIN=5
LINKEDIN_DELAY_MAX=10

# YouTube
YOUTUBE_MAX_VIDEOS=30
YOUTUBE_TRANSCRIPT_LANGUAGES=pt,en

# Twitter
TWITTER_MAX_TWEETS=150
TWITTER_COOKIES_FILE=secrets/twitter_cookies.json

# Instagram
INSTAGRAM_MAX_POSTS=100
INSTAGRAM_COOKIES_FILE=secrets/instagram_cookies.json
INSTAGRAM_ACCOUNT=conta_sacrificial

# Reddit
REDDIT_CLIENT_ID=seu_client_id
REDDIT_CLIENT_SECRET=seu_client_secret
REDDIT_USER_AGENT=DeepSearch/2.0
REDDIT_MAX_POSTS=50

# LinkedIn
LINKEDIN_COOKIES_FILE=secrets/linkedin_cookies.json
LINKEDIN_USE_GOOGLE_PROXY=true
LINKEDIN_MAX_PROFILES=20

# Podcasts
LISTENNOTES_API_KEY=opcional_free_tier

# Content Extraction
USE_CRAWL4AI=true
CRAWL4AI_FALLBACK=trafilatura
MIN_CONTENT_LENGTH=200

# Circuit Breaker
CIRCUIT_BREAKER_THRESHOLD=3       # falhas antes de abrir
CIRCUIT_BREAKER_TIMEOUT=3600      # segundos para tentar novamente (1h)

# Cache
REDIS_URL=redis://localhost:6379
CACHE_TTL_YOUTUBE=86400           # 24h
CACHE_TTL_TWITTER=3600            # 1h
CACHE_TTL_DEFAULT=43200           # 12h

# Checkpoint
CHECKPOINT_DB=deepsearch_jobs.db
CHECKPOINT_INTERVAL=10            # salva a cada 10 items

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/deepsearch.log
```

---

## 8. Fallback Chains

Cada plataforma tem 3 camadas antes de falhar definitivamente:

```
YouTube:
  1. scrapetube + youtube-transcript-api
  2. yt-dlp ytsearch:"{query}"
  3. DuckDuckGo "site:youtube.com {nome}" → Crawl4AI extração

Twitter:
  1. twikit com cookies de sessão
  2. Nitter scraping (instâncias públicas ativas)
  3. DuckDuckGo "site:twitter.com {handle}"

Instagram:
  1. instaloader com sessionid cookie
  2. Crawl4AI com cookies injetados
  3. Google "site:instagram.com/p/ {nome}"

LinkedIn:
  1. DuckDuckGo "site:linkedin.com/in/ {nome}"
  2. Crawl4AI + li_at cookie (posts públicos)
  3. Google News "{nome}" LinkedIn

Reddit:
  1. PRAW API oficial
  2. Crawl4AI scraping direto reddit.com
  3. DuckDuckGo "site:reddit.com {nome}"

Web/Blogs:
  1. DuckDuckGo → Crawl4AI extração
  2. Bing HTML → Crawl4AI extração
  3. Google via Crawl4AI stealth → trafilatura

Podcasts:
  1. ListenNotes API (free tier)
  2. feedparser em RSS feeds descobertos
  3. DuckDuckGo "{nome} podcast episode transcript"
```

---

## 9. Gestão de Cookies e Sessões

### Modelo: Usuário Fornece Cookies

> **Abordagem principal**: O usuário fornece seus próprios cookies do navegador ao iniciar o scraping. Isso elimina a necessidade de contas sacrificiais e aumenta significativamente a taxa de sucesso.

```http
POST /deepsearch
{
  "personName": "Naval Ravikant",
  "cookies": {
    "twitter": "ct0=xxx; auth_token=xxx",
    "instagram": "sessionid=xxx; csrftoken=xxx",
    "linkedin": "li_at=xxx; JSESSIONID=xxx"
  }
}
```

### Como o usuário fornece cookies:

1. **Extensão de navegador** (EditThisCookie, Cookie-Editor)
2. **DevTools** → Application → Cookies → Exportar
3. **Colar no campo** do frontend quando iniciar busca

### CookieSessionManager (Atualizado)

```python
# services/infrastructure/cookie_session_manager.py

class CookieSessionManager:
    """
    Gerencia cookies fornecidos pelo usuário em tempo de execução.
    Suporta: Instagram, Twitter, LinkedIn
    """

    PLATFORMS = {
        "instagram": {
            "required_cookies": ["sessionid", "csrftoken"],
            "domain": ".instagram.com",
        },
        "twitter": {
            "required_cookies": ["auth_token", "ct0"],
            "domain": ".twitter.com",
        },
        "linkedin": {
            "required_cookies": ["li_at"],
            "domain": ".linkedin.com",
        }
    }

    def __init__(self, user_cookies: dict = None):
        """Inicializa com cookies fornecidos pelo usuário"""
        self.user_cookies = user_cookies or {}
        self._validate_cookies()

    def _validate_cookies(self):
        """Valida se os cookies necessários foram fornecidos"""
        for platform, config in self.PLATFORMS.items():
            if platform in self.user_cookies:
                cookies_str = self.user_cookies[platform]
                for required in config["required_cookies"]:
                    if required not in cookies_str:
                        raise ValueError(
                            f"Cookie '{required}' é necessário para {platform}"
                        )

    def get_cookies(self, platform: str) -> dict:
        """Retorna cookies formatados para uma plataforma"""
        if platform not in self.user_cookies:
            return None
        
        cookies = {}
        cookies_str = self.user_cookies[platform]
        
        # Parse cookie string
        for item in cookies_str.split(';'):
            item = item.strip()
            if '=' in item:
                key, value = item.split('=', 1)
                cookies[key.strip()] = value.strip()
        
        return cookies

    def inject_into_playwright(self, platform: str, context):
        """Injeta cookies no contexto Playwright/Crawl4AI"""
        cookies = self.get_cookies(platform)
        if not cookies:
            return
        
        config = self.PLATFORMS[platform]
        domain = config["domain"]
        
        cookie_list = [
            {
                "name": name,
                "value": value,
                "domain": domain,
                "path": "/",
                "secure": True,
                "httpOnly": False
            }
            for name, value in cookies.items()
        ]
        
        context.add_cookies(cookie_list)

    def is_valid(self, platform: str) -> bool:
        """Verifica se cookies foram fornecidos para uma plataforma"""
        return platform in self.user_cookies
```

### Endpoint com Cookies do Usuário

```http
POST /deepsearch
Content-Type: application/json

{
  "personName": "Naval Ravikant",
  "maxResults": 50,
  "sources": ["youtube", "twitter", "instagram", "linkedin", "reddit"],
  "userCookies": {
    "twitter": "ct0=abc123; auth_token=xyz789",
    "instagram": "sessionid=ig123; csrftoken=abc",
    "linkedin": "li_at=xyz456"
  }
}
```

### Fluxo com Cookies do Usuário

```
Usuário inicia busca no frontend
         │
         ▼
Coleta cookies do navegador (extensão/DevTools)
         │
         ▼
Envia no corpo da requisição /deepsearch
         │
         ▼
CookieSessionManager valida cookies
         │
         ├──► Twitter: Injeta no twikit/Crawl4AI
         ├──► Instagram: Injeta no instaloader/Crawl4AI  
         ├──► LinkedIn: Injeta no Crawl4AI
         └──► Reddit: PRAW não precisa (API oficial)
         │
         ▼
Executa scraping com sessão autenticada
         │
         ▼
Retorna resultados (cookies não são armazenados)
```

### Security & Privacy

- **Cookies não são salvos** - usados apenas durante a requisição
- **HTTPS obrigatório** - nunca enviar cookies por HTTP
- **Session-only** - cookies expirados não funcionam (bom!)
- **Usuário mantém controle** - pode revogar acesso a qualquer tempo

### Processo de Obtenção de Cookies (Documentação do Usuário)

```markdown
## Como obter seus cookies para o DeepSearch

### Instagram
1. Faça login no Instagram no Chrome
2. Abra DevTools (F12)
3. Vá em Application → Cookies → instagram.com
4. Copie os valores de `sessionid` e `csrftoken`
5. Formato: `sessionid=XXX; csrftoken=YYY`

### Twitter/X
1. Faça login no Twitter
2. Abra DevTools (F12)
3. Application → Cookies → twitter.com
4. Copie `auth_token` e `ct0`
5. Formato: `auth_token=XXX; ct0=YYY`

### LinkedIn
1. Faça login no LinkedIn
2. Abra DevTools (F12)
3. Application → Cookies → linkedin.com
4. Copie `li_at`
5. Formato: `li_at=XXX`
```

---

## 10. Circuit Breaker e Rate Limiting

### Circuit Breaker por Plataforma

```
Estados:
  CLOSED   → funcionando normalmente
  OPEN     → pausado (threshold de falhas atingido)
  HALF_OPEN → testando se voltou a funcionar

Lógica:
  - 3 falhas consecutivas → OPEN (pausa 1 hora)
  - Após 1 hora → HALF_OPEN (testa 1 request)
  - Sucesso → CLOSED | Falha → OPEN (mais 1 hora)

Por plataforma: Instagram, Twitter, LinkedIn, YouTube são independentes
```

### Rate Limiter por Domínio

```
Não usar rate limit global.
Cada domínio tem seu próprio bucket de tokens:

instagram.com    → 8  req/min  | delay: 3-7s
twitter.com      → 10 req/min  | delay: 2-5s
linkedin.com     → 5  req/min  | delay: 5-10s
youtube.com      → 20 req/min  | delay: 1-3s
reddit.com       → 60 req/min  | delay: 0.5-1s
*.google.com     → 5  req/min  | delay: 3-8s
default          → 30 req/min  | delay: 2-4s
```

---

## 11. Riscos Revisados

| Risco | Prob. | Impacto | Mitigação |
|---|---|---|---|
| Cookies Instagram expiram | Alta | Médio | Alert automático + processo renovação documentado |
| twikit quebra em update do X | Alta | Alto | Monitor releases + Nitter fallback |
| YouTube bloqueia scrapetube | Média | Alto | yt-dlp fallback + Invidious |
| LinkedIn detecta cookies | Média | Baixo | Google proxy como primário |
| CAPTCHA no Google search | Alta | Alto | DuckDuckGo como primário, Google só stealth |
| IP ban por volume | Média | Alto | Rate limit por domínio + circuit breaker |
| Conta Instagram banida | Alta | Médio | Conta sacrificial + múltiplas contas de backup |
| Reddit muda API free tier | Baixa | Médio | Crawl4AI direto como fallback |

---

## Observações Legais

> ⚠️ **LGPD / ToS:** Web scraping de Twitter/X, LinkedIn e Instagram viola os termos de serviço dessas plataformas. Este sistema é projetado para uso interno/research. Não deve ser usado para coleta em massa de dados pessoais para fins comerciais ou redistribuição.
>
> **Status legal por plataforma:**
> - YouTube (transcript-api, scrapetube): ✅ Área cinza favorável — conteúdo público
> - Reddit (PRAW): ✅ API oficial, termos permitem scraping para research
> - Podcasts (RSS): ✅ Formato aberto por design
> - Twitter/Instagram/LinkedIn: ⚠️ Viola ToS — uso restrito a research interno

---

*Documento revisado em: 2026-02-27*  
*Versão: 2.1-revised*  
*Baseado na análise crítica do plano original DeepSearch 2.0*

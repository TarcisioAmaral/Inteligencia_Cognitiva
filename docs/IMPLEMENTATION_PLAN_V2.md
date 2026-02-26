# PROJECT_IO — Plano de Implementação V2
# Squad ETL Expansion + Frontend Reviewer

> **Arquiteto**: Aria (🏛️) | **Data**: 2026-02-19 | **Status**: Aprovado para Desenvolvimento
> **Modo**: YOLO — Execução direta, sem confirmações

---

## Sumário de Mudanças

| # | Componente | Tipo | Prioridade |
|---|-----------|------|-----------|
| 1 | X/Twitter API Integration | Novo Analista ETL | 🔴 Alta |
| 2 | Twitter Scraper Fallback | Failsafe do Analista | 🔴 Alta |
| 3 | Frontend Component Reviewer | Quality Gate | 🟠 Média |

---

## 1. ANALISTA X/TWITTER — OPÇÃO A: API Oficial

> **Bearer Token**: `AAAAAAAAAAAAAAAAAAAAADbn7gEAAAAAvurWzSg%2F45LMG0Ein4KfDnPkLKw%3Dhc7GMesmyuSObgESzTfBh3lewBmwDjjtbNdD9AiPzznFZTu8WO`
(já está no .env como TWITTER_BEARER_TOKEN)

### 1.1 Arquitetura

```
Twitter API v2
     │
     ▼
project_io/scraper/
└── twitter_service.py     ← Novo: Analista Twitter
     │
     ▼
Endpoints adicionados em app.py
├── POST /twitter/search
├── POST /twitter/profile
└── POST /twitter/collect
     │
     ▼
project_io/src/services/collection/
└── sources/twitter.ts      ← Novo: Wrapper TypeScript
     │
     ▼
Supabase → contents (source_type: 'tweet' | 'thread')
```

### 1.2 Arquivo: `scraper/twitter_service.py` [NOVO]

```python
"""
Analista X/Twitter — Coleta de posts, comentários e republicações
Usa Twitter API v2 com Bearer Token
"""
import os
import requests
from dataclasses import dataclass, asdict
from typing import Optional
from datetime import datetime

BEARER_TOKEN = os.getenv('TWITTER_BEARER_TOKEN')
BASE_URL = "https://api.twitter.com/2"

HEADERS = {
    "Authorization": f"Bearer {BEARER_TOKEN}",
    "Content-Type": "application/json"
}

TWEET_FIELDS = "created_at,author_id,public_metrics,entities,referenced_tweets"
USER_FIELDS  = "name,username,description,public_metrics,created_at"
EXPANSIONS   = "author_id,referenced_tweets.id,referenced_tweets.id.author_id"


@dataclass
class TwitterContent:
    tweet_id: str
    text: str
    author_username: str
    author_name: str
    created_at: str
    content_type: str  # 'tweet' | 'reply' | 'retweet' | 'quote'
    likes: int
    retweets: int
    replies: int
    url: str
    referenced_text: Optional[str]  # para quotes/retweets


class TwitterService:
    """Analista Twitter — coleta posts de uma pessoa"""

    # ───────────────────────────────────────────
    # BUSCA DE USUÁRIO
    # ───────────────────────────────────────────
    def get_user_by_name(self, username: str) -> Optional[dict]:
        """Busca usuário pelo @username ou nome"""
        r = requests.get(
            f"{BASE_URL}/users/by/username/{username.lstrip('@')}",
            headers=HEADERS,
            params={"user.fields": USER_FIELDS}
        )
        if r.status_code != 200:
            return None
        return r.json().get("data")

    def search_user_by_name(self, person_name: str) -> Optional[dict]:
        """Busca usuário por nome real (usa search recente como proxy)"""
        # Query filtra por mentions do nome para encontrar o @ correto
        r = requests.get(
            f"{BASE_URL}/tweets/search/recent",
            headers=HEADERS,
            params={
                "query": f'"{person_name}" -is:retweet',
                "max_results": 10,
                "expansions": "author_id",
                "user.fields": USER_FIELDS,
            }
        )
        if r.status_code != 200:
            return None
        data = r.json()
        users = data.get("includes", {}).get("users", [])
        # Retorna o usuário com maior public_metrics.followers_count
        if users:
            return max(users, key=lambda u: u.get("public_metrics", {}).get("followers_count", 0))
        return None

    # ───────────────────────────────────────────
    # COLETA DE TWEETS
    # ───────────────────────────────────────────
    def get_user_tweets(
        self,
        user_id: str,
        max_results: int = 100,
        include_replies: bool = True,
        include_retweets: bool = True
    ) -> list[TwitterContent]:
        """Coleta tweets, comentários e republicações de um usuário"""
        params = {
            "max_results": min(max_results, 100),
            "tweet.fields": TWEET_FIELDS,
            "expansions": EXPANSIONS,
            "user.fields": USER_FIELDS,
        }
        if not include_replies:
            params["exclude"] = "replies"
        if not include_retweets:
            params["exclude"] = params.get("exclude", "") + ",retweets"

        r = requests.get(
            f"{BASE_URL}/users/{user_id}/tweets",
            headers=HEADERS,
            params=params
        )

        if r.status_code == 429:
            raise Exception("RATE_LIMIT_EXCEEDED")
        if r.status_code != 200:
            raise Exception(f"Twitter API error: {r.status_code} — {r.text}")

        data = r.json()
        tweets = data.get("data", [])
        includes = data.get("includes", {})
        users_map = {u["id"]: u for u in includes.get("users", [])}
        tweets_map = {t["id"]: t for t in includes.get("tweets", [])}

        results = []
        for tweet in tweets:
            author = users_map.get(tweet.get("author_id"), {})
            metrics = tweet.get("public_metrics", {})

            # Classificar tipo
            content_type = "tweet"
            referenced_text = None
            for ref in tweet.get("referenced_tweets", []):
                if ref["type"] == "retweeted":
                    content_type = "retweet"
                    referenced_text = tweets_map.get(ref["id"], {}).get("text")
                elif ref["type"] == "replied_to":
                    content_type = "reply"
                elif ref["type"] == "quoted":
                    content_type = "quote"
                    referenced_text = tweets_map.get(ref["id"], {}).get("text")

            results.append(TwitterContent(
                tweet_id=tweet["id"],
                text=tweet["text"],
                author_username=author.get("username", ""),
                author_name=author.get("name", ""),
                created_at=tweet.get("created_at", ""),
                content_type=content_type,
                likes=metrics.get("like_count", 0),
                retweets=metrics.get("retweet_count", 0),
                replies=metrics.get("reply_count", 0),
                url=f"https://x.com/{author.get('username', '')}/status/{tweet['id']}",
                referenced_text=referenced_text
            ))

        return results

    # ───────────────────────────────────────────
    # BUSCA FULL-TEXT
    # ───────────────────────────────────────────
    def search_person_tweets(self, person_name: str, max_results: int = 50) -> list[dict]:
        """Busca tweets recentes sobre uma pessoa (não por perfil)"""
        r = requests.get(
            f"{BASE_URL}/tweets/search/recent",
            headers=HEADERS,
            params={
                "query": f'(from:{person_name}) OR "{person_name}" -is:retweet lang:pt',
                "max_results": min(max_results, 100),
                "tweet.fields": TWEET_FIELDS,
                "expansions": "author_id",
                "user.fields": USER_FIELDS,
            }
        )
        if r.status_code == 429:
            raise Exception("RATE_LIMIT_EXCEEDED")
        return r.json().get("data", [])

    # ───────────────────────────────────────────
    # PIPELINE COMPLETO
    # ───────────────────────────────────────────
    def collect_person_twitter(
        self,
        person_name: str,
        twitter_handle: Optional[str] = None,
        max_posts: int = 100,
        include_replies: bool = True,
        include_retweets: bool = True
    ) -> dict:
        """
        Pipeline completo de coleta do Twitter para uma pessoa.
        1. Encontra o usuário (@handle ou busca por nome)
        2. Coleta tweets, replies, RTs
        3. Retorna formatado para ETL
        """
        stats = {
            "total_tweets": 0,
            "total_replies": 0,
            "total_retweets": 0,
            "total_quotes": 0,
            "user_found": False,
            "error": None
        }

        try:
            # 1. Encontrar usuário
            user = None
            if twitter_handle:
                user = self.get_user_by_name(twitter_handle)
            if not user:
                user = self.search_user_by_name(person_name)

            if not user:
                stats["error"] = "Usuário não encontrado no Twitter"
                return {"stats": stats, "contents": []}

            stats["user_found"] = True
            user_id = user["id"]

            # 2. Coletar tweets
            tweets = self.get_user_tweets(
                user_id,
                max_results=max_posts,
                include_replies=include_replies,
                include_retweets=include_retweets
            )

            # 3. Contar por tipo
            for t in tweets:
                if t.content_type == "tweet":
                    stats["total_tweets"] += 1
                elif t.content_type == "reply":
                    stats["total_replies"] += 1
                elif t.content_type == "retweet":
                    stats["total_retweets"] += 1
                elif t.content_type == "quote":
                    stats["total_quotes"] += 1

            # 4. Formatar para ETL
            contents = []
            for t in tweets:
                # Ignorar retweets puros (pouco valor cognitivo)
                if t.content_type == "retweet" and not include_retweets:
                    continue

                text = t.text
                if t.referenced_text:
                    text = f"[{t.content_type.upper()}]: {t.text}\n\nREFERENCIA: {t.referenced_text}"

                contents.append({
                    "raw_text": text,
                    "source_type": t.content_type,  # tweet | reply | quote
                    "source_url": t.url,
                    "title": f"Tweet de @{t.author_username} — {t.created_at[:10]}",
                    "author": t.author_name,
                    "metadata": {
                        "tweet_id": t.tweet_id,
                        "username": t.author_username,
                        "likes": t.likes,
                        "retweets": t.retweets,
                        "replies": t.replies,
                        "content_type": t.content_type,
                        "platform": "twitter",
                        "collected_via": "twitter_api_v2"
                    }
                })

            return {
                "user": {"id": user_id, "username": user.get("username"), "name": user.get("name")},
                "stats": stats,
                "contents": contents
            }

        except Exception as e:
            if "RATE_LIMIT_EXCEEDED" in str(e):
                stats["error"] = "RATE_LIMIT_EXCEEDED"
            else:
                stats["error"] = str(e)
            return {"stats": stats, "contents": []}


# Singleton
_twitter_service = None

def get_twitter_service():
    global _twitter_service
    if _twitter_service is None:
        _twitter_service = TwitterService()
    return _twitter_service
```

### 1.3 Endpoints adicionados em `scraper/app.py`

```python
# ─────────────────────────────────────────────────────────────
# ANALISTA TWITTER — Endpoints
# ─────────────────────────────────────────────────────────────

@app.route('/twitter/search', methods=['GET'])
def twitter_search_user():
    """
    Encontra o perfil X/Twitter de uma pessoa.
    Query params: name, handle (opcional)
    """
    person_name = request.args.get('name')
    handle = request.args.get('handle')

    if not person_name:
        return jsonify({'error': 'name is required'}), 400

    svc = get_twitter_service()
    user = None
    if handle:
        user = svc.get_user_by_name(handle)
    if not user:
        user = svc.search_user_by_name(person_name)

    if not user:
        return jsonify({'error': 'User not found', 'fallback': '/twitter/scrape'}), 404

    return jsonify({'user': user}), 200


@app.route('/twitter/profile', methods=['POST'])
def twitter_collect_profile():
    """
    Coleta posts, comentários e republicações de um perfil.

    Request body:
    {
        "personName": "Elon Musk",
        "twitterHandle": "@elonmusk",      ← opcional
        "maxPosts": 100,
        "includeReplies": true,
        "includeRetweets": true,
        "saveToDb": false,
        "mindId": "uuid"
    }

    Retorna RATE_LIMIT_EXCEEDED caso caia no limite → usar Opção B
    """
    data = request.get_json()
    person_name = data.get('personName')
    handle = data.get('twitterHandle')
    max_posts = data.get('maxPosts', 100)
    include_replies = data.get('includeReplies', True)
    include_retweets = data.get('includeRetweets', True)
    save_to_db = data.get('saveToDb', False)
    mind_id = data.get('mindId')

    if not person_name:
        return jsonify({'error': 'personName is required'}), 400

    svc = get_twitter_service()
    result = svc.collect_person_twitter(
        person_name=person_name,
        twitter_handle=handle,
        max_posts=max_posts,
        include_replies=include_replies,
        include_retweets=include_retweets
    )

    # Detectar rate limit → sinalizar para usar Opção B
    if result["stats"].get("error") == "RATE_LIMIT_EXCEEDED":
        return jsonify({
            **result,
            "fallback_recommended": True,
            "fallback_endpoint": "/twitter/scrape",
            "hint": "Twitter API rate limit atingido. Use o scraper de perfil como fallback."
        }), 429

    # Salvar no banco se solicitado
    if save_to_db and mind_id and result.get("contents"):
        saved = save_results_to_db(result["contents"], mind_id)
        result["stats"]["savedToDb"] = saved

    return jsonify(result), 200


@app.route('/twitter/collect', methods=['POST'])
def twitter_collect_full():
    """
    Endpoint unificado: tenta API (Opção A), cai no Scraper (Opção B) se rate limit.
    
    Request body igual ao /twitter/profile.
    """
    data = request.get_json()

    # --- Tenta Opção A (API Oficial) ---
    person_name = data.get('personName')
    svc = get_twitter_service()
    result = svc.collect_person_twitter(
        person_name=person_name,
        twitter_handle=data.get('twitterHandle'),
        max_posts=data.get('maxPosts', 100),
        include_replies=data.get('includeReplies', True),
        include_retweets=data.get('includeRetweets', True)
    )

    method_used = "api"

    # --- Fallback Opção B (Scraper) ---
    if result["stats"].get("error") == "RATE_LIMIT_EXCEEDED":
        print(f"⚠️  Rate limit Twitter API. Ativando scraper fallback para: {person_name}")
        scraper_svc = get_twitter_scraper_service()
        result = scraper_svc.scrape_profile(
            person_name=person_name,
            twitter_handle=data.get('twitterHandle'),
            max_posts=data.get('maxPosts', 100)
        )
        method_used = "scraper_fallback"

    # Salvar no banco
    mind_id = data.get('mindId')
    if data.get('saveToDb') and mind_id and result.get("contents"):
        saved = save_results_to_db(result["contents"], mind_id)
        result["stats"]["savedToDb"] = saved

    return jsonify({**result, "method_used": method_used}), 200
```

### 1.4 Variáveis de Ambiente

```env
# .env (project_io/scraper/.env)
TWITTER_BEARER_TOKEN=AAAAAAAAAAAAAAAAAAAAADbn7gEAAAAAvurWzSg%2F45LMG0Ein4KfDnPkLKw%3Dhc7GMesmyuSObgESzTfBh3lewBmwDjjtbNdD9AiPzznFZTu8WO
```

---

## 2. ANALISTA X/TWITTER — OPÇÃO B: Scraper de Perfil (Fallback)

> **Ativado automaticamente quando**: (1) API retorna 429 Too Many Requests, (2) `twitterHandle` não encontrado via API, (3) token expirado.

### 2.1 Arquivo: `scraper/twitter_scraper_service.py` [NOVO]

```python
"""
Twitter Profile Scraper — Selenium Fallback
Raspa posts, comentários e RTs do perfil X.com sem autenticação
Usado quando a API v2 atinge rate limit
"""

import time
from dataclasses import dataclass
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Reutiliza o SeleniumScraper já existente
from scraper_service import SeleniumScraper


@dataclass
class ScrapedTweet:
    text: str
    tweet_url: str
    author_username: str
    content_type: str  # tweet | reply | retweet
    timestamp: str
    likes: int
    retweets: int


class TwitterProfileScraper:
    """
    Scraper do perfil público X.com.
    Não requer autenticação — apenas perfis públicos.
    """

    def __init__(self, headless: bool = True):
        self.headless = headless

    def _resolve_handle(self, person_name: str, handle: Optional[str]) -> str:
        """Resolve o @handle: usa direto se fornecido, senão tenta heurística"""
        if handle:
            return handle.lstrip('@')
        # Heurística: converte nome para slug (ex: "Elon Musk" → "elonmusk")
        return person_name.lower().replace(' ', '').replace('.', '')

    def scrape_profile(
        self,
        person_name: str,
        twitter_handle: Optional[str] = None,
        max_posts: int = 100,
        include_replies: bool = True,
        include_retweets: bool = True
    ) -> dict:
        """
        Raspa o perfil público do X.com.
        Navega para x.com/@handle e faz scroll progressivo.
        """
        handle = self._resolve_handle(person_name, twitter_handle)
        url = f"https://x.com/{handle}"

        stats = {
            "total_tweets": 0,
            "total_replies": 0,
            "total_retweets": 0,
            "source": "selenium_scraper",
            "profile_url": url,
            "error": None
        }

        tweets: list[ScrapedTweet] = []

        try:
            with SeleniumScraper(headless=self.headless) as scraper:
                scraper.driver.get(url)
                time.sleep(4)  # Aguarda carregamento do perfil

                # Verificar se perfil existe
                if "This account doesn't exist" in scraper.driver.page_source:
                    stats["error"] = f"Perfil @{handle} não existe"
                    return {"stats": stats, "contents": []}

                # Scroll progressivo para coletar posts
                last_height = 0
                collected = set()

                while len(tweets) < max_posts:
                    # Captura tweets visíveis
                    tweet_elements = scraper.driver.find_elements(
                        By.CSS_SELECTOR, 'article[data-testid="tweet"]'
                    )

                    for el in tweet_elements:
                        try:
                            tweet_id = el.get_attribute("aria-labelledby") or ""
                            if tweet_id in collected:
                                continue
                            collected.add(tweet_id)

                            # Texto
                            text_el = el.find_elements(
                                By.CSS_SELECTOR, '[data-testid="tweetText"]'
                            )
                            text = text_el[0].text if text_el else ""
                            if not text:
                                continue

                            # Tipo (reply/retweet/tweet)
                            content_type = "tweet"
                            if el.find_elements(By.XPATH, './/*[contains(text(),"Replying to")]'):
                                content_type = "reply"
                                if not include_replies:
                                    continue
                            retweeted = el.find_elements(
                                By.CSS_SELECTOR, '[data-testid="socialContext"]'
                            )
                            if retweeted and "retweeted" in retweeted[0].text.lower():
                                content_type = "retweet"
                                if not include_retweets:
                                    continue

                            # URL do tweet
                            links = el.find_elements(By.CSS_SELECTOR, 'a[href*="/status/"]')
                            tweet_url = links[0].get_attribute("href") if links else url

                            # Métricas (likes, RTs)
                            likes = 0
                            rts = 0
                            metric_els = el.find_elements(
                                By.CSS_SELECTOR, '[data-testid$="-count"]'
                            )
                            if len(metric_els) >= 3:
                                try:
                                    rts = int(metric_els[1].text.replace(',', '') or 0)
                                    likes = int(metric_els[2].text.replace(',', '') or 0)
                                except Exception:
                                    pass

                            # Timestamp
                            time_el = el.find_elements(By.CSS_SELECTOR, 'time')
                            ts = time_el[0].get_attribute("datetime") if time_el else ""

                            tweets.append(ScrapedTweet(
                                text=text,
                                tweet_url=tweet_url,
                                author_username=handle,
                                content_type=content_type,
                                timestamp=ts,
                                likes=likes,
                                retweets=rts
                            ))

                            if content_type == "tweet":
                                stats["total_tweets"] += 1
                            elif content_type == "reply":
                                stats["total_replies"] += 1
                            elif content_type == "retweet":
                                stats["total_retweets"] += 1

                        except Exception:
                            continue

                    # Scroll
                    new_height = scraper.driver.execute_script(
                        "return document.documentElement.scrollHeight"
                    )
                    if new_height == last_height:
                        break  # Fim da página
                    last_height = new_height
                    scraper.driver.execute_script(
                        "window.scrollTo(0, document.documentElement.scrollHeight);"
                    )
                    time.sleep(2.5)

        except Exception as e:
            stats["error"] = str(e)
            return {"stats": stats, "contents": []}

        # Formatar para ETL (mesmo formato da Opção A)
        contents = []
        for t in tweets:
            contents.append({
                "raw_text": t.text,
                "source_type": t.content_type,
                "source_url": t.tweet_url,
                "title": f"Post de @{t.author_username} ({t.timestamp[:10] if t.timestamp else 'sem data'})",
                "author": person_name,
                "metadata": {
                    "username": t.author_username,
                    "likes": t.likes,
                    "retweets": t.retweets,
                    "content_type": t.content_type,
                    "platform": "twitter",
                    "collected_via": "selenium_scraper_fallback",
                    "profile_url": url
                }
            })

        return {"stats": stats, "contents": contents}


# Singleton
_scraper_svc = None

def get_twitter_scraper_service():
    global _scraper_svc
    if _scraper_svc is None:
        _scraper_svc = TwitterProfileScraper(headless=True)
    return _scraper_svc
```

### 2.2 Lógica de Fallback — Diagrama

```
POST /twitter/collect
        │
        ▼
  Twitter API v2
  (Bearer Token)
        │
  ┌─────┴─────┐
  │ 200 OK    │ 429 Rate Limit / 404 Not Found
  │           │
  ▼           ▼
Dados API   Selenium Scraper
           (x.com/@handle)
                │
           Scroll + Parse
                │
           Mesmo formato ETL
```

---

## 3. INTEGRAÇÃO NO FRONTEND

### 3.1 Botão Twitter no `CreateMindModal.tsx`

Adicionar campo `twitterHandle` + badge de status do Twitter:

```typescript
// ── Novo campo no formulário
<div>
  <label className="text-sm text-dark-400">Handle Twitter/X (opcional)</label>
  <div className="flex gap-2 mt-1">
    <span className="text-dark-400 mt-2">@</span>
    <input
      type="text"
      placeholder="elonmusk"
      value={twitterHandle}
      onChange={(e) => setTwitterHandle(e.target.value)}
      className="flex-1 bg-dark-800 border border-dark-700 rounded-lg px-3 py-2 text-sm"
    />
  </div>
  <p className="text-xs text-dark-500 mt-1">
    Deixe vazio para busca automática por nome
  </p>
</div>

// ── Badge de qual método foi usado
{collectionStats.twitterMethod && (
  <div className="flex items-center gap-2 text-xs">
    {collectionStats.twitterMethod === 'api' ? (
      <span className="text-green-400">✓ Twitter API v2</span>
    ) : (
      <span className="text-yellow-400">⚠ Twitter Scraper (fallback)</span>
    )}
  </div>
)}
```

### 3.2 Chamada no `CreateMindModal.tsx` — Seção de coleta

```typescript
// Adicionar ao bloco de coleta automática
if (includeTwitter) {
  const twitterResp = await fetch(`${SCRAPER_URL}/twitter/collect`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      personName: name,
      twitterHandle: twitterHandle || undefined,
      maxPosts: 100,
      includeReplies: true,
      includeRetweets: false, // Retweets têm pouco valor cognitivo
      saveToDb: true,
      mindId: createdMindId
    })
  });
  const twitterData = await twitterResp.json();
  setCollectionStats(prev => ({
    ...prev,
    twitter: twitterData.stats.total_tweets + twitterData.stats.total_replies,
    twitterMethod: twitterData.method_used
  }));
}
```

---

## 4. FRONTEND REVIEWER — CHECKLIST COMPLETO

> **Critério**: Cada componente é avaliado em 5 dimensões:
> 🟢 Funcionando | 🟡 Parcial/Bug | 🔴 Quebrado/Faltando

---

### 4.1 Layout Principal (`app/layout.tsx`)

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| Fonte Inter carregada | 🟡 Verificar | `Inter` importado, mas confirmar Google Fonts carrega offline |
| `lang="pt-BR"` | 🟢 OK | Definido no HTML |
| Title/Description SEO | 🟢 OK | "PROJECT_IO - Clonagem Cognitiva" |
| Globals CSS importado | 🟢 OK | `./globals.css` importado |

**Ações necessárias (layout.tsx):**
- [ ] Verificar se `Inter` carrega sem internet (considerar `display: swap`)
- [ ] Adicionar `viewport` meta tag para responsividade mobile
- [ ] Adicionar favicon personalizado

---

### 4.2 Página Principal (`app/page.tsx`)

#### 4.2.1 Sidebar

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| Toggle sidebar (hamburguer) | 🟡 Verificar | Clique em `Menu` → `sidebarOpen` toggle → largura 272px ↔ 0 |
| Lista de Mentes | 🟡 Verificar | `minds.map()` → renderiza `MindCard` na sidebar |
| Campo de busca | 🟡 Verificar | `searchQuery` filtra `minds` por `name` e `slug` |
| Botão "Nova Mente" | 🟢 OK | `setCreateModalOpen(true)` |
| Mind selecionada (highlight) | 🟡 Verificar | `selectedMind?.id === mind.id` → borda primária |
| DeleteMind | 🔴 Verificar UI | Botão de deletar existe no sidebar? Ou apenas no card? |

**Ações necessárias (sidebar):**
- [ ] Confirmar que o campo de busca no sidebar filtra corretamente
- [ ] Adicionar confirmação antes de deletar mente
- [ ] Verificar que `filteredMinds` re-renderiza ao digitar

#### 4.2.2 Header

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| Nome da mente selecionada | 🟡 Verificar | `selectedMind?.name` aparece no header |
| Tabs (Dashboard / Coletar / Perfil / Ferramentas) | 🟢 OK | `activeTab` state controla renderização |
| Tab Perfil desabilitada sem mente | 🟡 Verificar | Deve desabilitar "Perfil" quando `!selectedMind` |
| Responsive | 🔴 Bug potencial | Tabs podem quebrar em telas < 768px |

**Ações necessárias (header):**
- [ ] Desabilitar tab "Perfil" e "Ferramentas" quando nenhuma mente selecionada
- [ ] Adicionar tooltip "Selecione uma mente primeiro"
- [ ] Testar responsividade em mobile

#### 4.2.3 Tab Dashboard

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| StatCard "Conteúdos Coletados" | 🟡 Verificar | `stats.total_contents` existe na API |
| StatCard "MIUs Extraídas" | 🟡 Verificar | `stats.total_mius` existe na API |
| StatCard "Drivers Identificados" | 🟡 Verificar | `stats.total_drivers` existe na API |
| StatCard "Mentes Criadas" | 🟡 Verificar | `stats.total_minds` existe na API |
| Pipeline overview (6 fases) | 🟢 OK | Grid estático, informativo |
| MindCards recentes | 🟡 Verificar | Mostra as últimas 6 mentes da lista |
| Loading state | 🟡 Verificar | Skeleton/spinner enquanto `mindsLoading` |

**Ações necessárias (dashboard):**
- [ ] Verificar se `fetchStats()` retorna os campos corretos
- [ ] Adicionar skeleton loading nos StatCards
- [ ] Verificar endpoint `GET /v1/stats` existe no backend

#### 4.2.4 Tab Coletar

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| PipelineRunner renderiza | 🟢 OK | Componente importado e invocado |
| Lista de Conteúdos Recentes | 🟡 Verificar | Mostra últimos 10 conteúdos, atualiza após coleta |
| Atualiza após run pipeline | 🔴 Verificar | `fetchContents()` é chamado após sucesso? |

#### 4.2.5 Tab Perfil

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| Guard sem mente selecionada | 🟡 Verificar | Mensagem "Selecione uma mente" aparece |
| `fetchMindProfile()` é chamado | 🟢 OK | No `useEffect([selectedMind])` |
| `fetchRecommendations()` | 🟢 OK | Chamado junto ao profile |
| `fetchGaps()` | 🟢 OK | Chamado junto ao profile |
| `fetchComponentScores()` | 🟢 OK | Chamado junto ao profile |
| Loading state do perfil | 🔴 Faltando | Sem indicador de carregamento durante fetch |

**Ações necessárias (tab Perfil):**
- [ ] Adicionar loading spinner durante `fetchMindProfile()`
- [ ] Mostrar mensagem amigável se perfil vazio/sem dados

#### 4.2.6 Tab Ferramentas

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| Catálogo de ferramentas | 🔴 Placeholder | Apenas texto "Em desenvolvimento" |
| Listagem de tools | 🔴 Faltando | `GET /v1/tools` existe mas UI não implementada |

**Ações necessárias (tab Ferramentas):**
- [ ] Implementar grid de ferramentas consumindo `GET /v1/tools`
- [ ] Filtros por categoria (framework, heuristic, mental_model, etc.)
- [ ] Cards com nome, categoria, descrição e score de afinidade driver

---

### 4.3 Componente `MindCard.tsx`

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| Avatar gradient renderiza | 🟢 OK | `from-primary-500 to-primary-700` |
| Nome + slug | 🟢 OK | `mind.name` e `@{mind.slug}` |
| Badge "Público" | 🟢 OK | `mind.is_public` condicional |
| Descrição com line-clamp | 🟢 OK | `line-clamp-2` aplicado |
| Stat: Obsessões | 🟢 OK | `mind.obsessions?.length` |
| Stat: Valores | 🟢 OK | `Object.keys(mind.values || {}).length` |
| Stat: Drivers | 🔴 **Bug** | Exibe sempre `-` (hardcoded). Deve mostrar count de drivers |
| Tags de obsessões (max 3) | 🟢 OK | Slice + "+N mais" |
| Data de criação | 🟢 OK | `toLocaleDateString('pt-BR')` |
| Hover effect | 🟢 OK | `hover:border-primary-500 hover:shadow-lg` |
| Selected state | 🟢 OK | `ring-1 ring-primary-500` quando selecionado |
| Click handler | 🟢 OK | `onClick` prop |

**Ações necessárias (MindCard):**
- [ ] 🔴 **CRÍTICO**: Substituir `-` no Stat "Drivers" pelo count real de drivers associados à mente
  - Requer endpoint `GET /v1/minds/:id/drivers/count` ou incluir count no objeto `Mind`
  - Alternativa rápida: adicionar campo `driver_count` ao retorno de `listMinds()`

---

### 4.4 Componente `PipelineRunner.tsx`

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| Toggle Modo (YouTube / Texto) | 🟢 OK | Estado `inputType` controla renderização |
| Input YouTube URL | 🟡 Verificar | Validação de URL do YouTube? |
| Textarea texto raw | 🟢 OK | Livre digitação |
| Steps visuais (6 fases) | 🟢 OK | Array de steps com status: pending/running/completed/error |
| Step 1 - Coleta YouTube | 🟡 Verificar | Chama scraper externo — falha se offline |
| Step 2 - Extração fragmentos | 🟡 Verificar | URL correta do backend? |
| Step 3 - Extração MIUs | 🟡 Verificar | Chama `POST /v1/extract/mius` |
| Step 4 - Inferência Drivers | 🟡 Verificar | Chama `POST /v1/infer/miu/:miuId` |
| Step 5 - Mapeamento | 🟡 Verificar | Chama `POST /v1/map/mind/:mindId` |
| Step 6 - Recomendações | 🟡 Verificar | Chama `POST /v1/recommend/:mindId` |
| Resultado de cada step | 🟢 OK | Exibe contadores (fragments, mius, drivers) |
| Mensagem de erro com fallback | 🟢 OK | `step.error` renderiza |
| Botão desabilitado durante run | 🟡 Verificar | `isRunning` desabilita botão? |
| Sem mente selecionada | 🔴 Bug | O que acontece se `selectedMind === null`? |
| Modo texto sem mente | 🟢 OK | Modo texto independe de mente |

**Ações necessárias (PipelineRunner):**
- [ ] 🔴 Adicionar guard quando nenhuma mente selecionada (modo YouTube)
- [ ] Validar formato URL YouTube antes de submeter
- [ ] Mostrar "Nenhuma mente selecionada — selecione ou crie uma mente primeiro"
- [ ] Adicionar botão "Cancelar" durante execução
- [ ] Scroll automático ao step em execução

---

### 4.5 Componente `CognitiveProfile.tsx`

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| Guarda sem `mindProfile` | 🟢 OK | Early return se sem dados |
| Header: nome + slug | 🟢 OK | `mindProfile.name` e `@{mindProfile.slug}` |
| Botão "Atualizar Recomendações" | 🟢 OK | Chama `runRecommendation(mindId)` |
| Loading spinner em botão | 🟡 Verificar | `isUpdating` state existe? |
| Obsessões (badges) | 🟢 OK | Array map → span roxo |
| Obsessões vazio | 🟡 Verificar | Mensagem "Nenhuma obsessão cadastrada"? |
| Valores (grid key-value) | 🟢 OK | `Object.entries(mindProfile.values)` |
| Valores vazio | 🟡 Verificar | Mensagem "Nenhum valor definido"? |
| Radar Chart (componentes) | 🟡 Verificar | Requer `componentScores.length > 0` |
| Radar Chart sem dados | 🔴 Bug | O que renderiza se `componentScores = []`? |
| Radar Chart cores | 🟢 OK | `primary-500` fill + stroke |
| Bar Chart (drivers) | 🟡 Verificar | Requer `drivers.length > 0` |
| Bar Chart sem drivers | 🔴 Bug | Quebra ou renderiza vazio? |
| Bar Chart cores HSL | 🟢 OK | `hsl(${(index * 137.5) % 360}, 70%, 60%)` |
| Recomendações grid | 🟢 OK | 3 colunas, score em % |
| Recomendações vazio | 🟡 Verificar | CTA "Gerar Recomendações" ao invés de vazio |
| Score recomendação formatado | 🟡 Verificar | `(score * 100).toFixed(0)%` certo? |
| Category badge recomendação | 🟢 OK | Texto da categoria exibido |
| Gaps de desenvolvimento | 🟢 OK | Cards coloridos por severidade |
| Cores de severidade | 🟢 OK | low=green, medium=yellow, high=orange, critical=red |
| Gaps vazio | 🟡 Verificar | Mensagem "Nenhum gap identificado" aparece? |

**Ações necessárias (CognitiveProfile):**
- [ ] 🔴 Adicionar estado vazio para Radar Chart com mensagem "Execute o pipeline para gerar dados"
- [ ] 🔴 Adicionar estado vazio para Bar Chart de Drivers
- [ ] Adicionar CTA "Gerar Recomendações" quando `recommendations.length === 0`
- [ ] Confirmar se `isUpdating` está implementado no botão de atualizar recomendações

---

### 4.6 Componente `CreateMindModal.tsx`

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| Modal abre/fecha | 🟢 OK | `isOpen` prop controla visibilidade |
| Campo Nome | 🟢 OK | Required, ao digitar gera slug automaticamente |
| Geração de slug automática | 🟢 OK | `toLowerCase().replace(/\s+/g, '-')` |
| Campo Slug | 🟢 OK | Editável, pré-preenchido |
| Campo Descrição | 🟢 OK | Textarea opcional |
| Toggle "Coleta Automática" | 🟢 OK | `autoCollect` state |
| Campo URL/nome quando auto | 🟡 Verificar | Aparece quando `autoCollect = true` |
| Validação Nome obrigatório | 🟡 Verificar | Botão desabilitado se `!name`? |
| Criação de mente | 🟢 OK | `POST /v1/minds` |
| Auto-collect: busca scraper | 🟡 Verificar | URL do scraper correta? `SCRAPER_URL` env |
| Auto-collect: YouTube | 🟢 OK | `saveToDb: true, mindId` |
| Auto-collect: pipeline full | 🟢 OK | `POST /v1/pipeline/mind/:id` |
| Collection stats grid | 🟢 OK | Web / YouTube / Transcrições / Salvos |
| Status mensagens progressivas | 🟢 OK | 🔍 → ✅ → ⚙️ → 🎉 |
| Botão fechar (X) | 🟢 OK | `onClose()` |
| Fechar ao clicar fora | 🟡 Verificar | Backdrop click → fecha modal? |
| Loading state botão criar | 🟡 Verificar | Botão desabilitado durante `isCreating`? |
| Error handling | 🟢 OK | `catch` com mensagem de erro |
| `onSuccess(mindId)` callback | 🟢 OK | Chama `fetchMinds()` e `selectMind()` na página |

**Ações necessárias (CreateMindModal):**
- [ ] Adicionar campo "Twitter Handle" (conforme seção 3.1)
- [ ] Verificar se backdrop click fecha o modal
- [ ] Botão "Criar" deve mostrar spinner durante criação

---

### 4.7 Store Zustand (`lib/store.ts`)

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| `fetchMinds()` | 🟢 OK | Chama `api.listMinds()` → set `minds` |
| `selectMind(mind)` | 🟢 OK | Set `selectedMind` |
| `fetchMindProfile(id)` | 🟢 OK | Chama `api.getMindProfile()` → set `mindProfile` |
| `fetchDrivers(mindId)` | 🟡 Verificar | Recebe mindId ou busca global? |
| `fetchStats()` | 🟡 Verificar | Endpoint `/v1/stats` implementado no backend? |
| `fetchRecommendations(id)` | 🟢 OK | Chama `api.getRecommendations()` |
| `fetchGaps(id)` | 🟢 OK | Chama `api.getGaps()` |
| `fetchComponentScores(id)` | 🟢 OK | Chama `api.getComponentScores()` |
| `runRecommendation(id)` | 🟢 OK | `POST /v1/recommend/:mindId` |
| `deleteMind(id)` | 🟢 OK | `DELETE /v1/minds/:id` |
| Estados de loading | 🟡 Verificar | `mindsLoading`, `contentsLoading` existentes |
| Error states | 🔴 Faltando | Sem `error` state global para exibir falhas |

**Ações necessárias (store.ts):**
- [ ] 🔴 Adicionar `error` state global e `clearError()` action
- [ ] Verificar se `fetchStats()` aponta para endpoint correto no backend
- [ ] Adicionar `twitterStats` ao store para exibir no Dashboard

---

### 4.8 API Client (`lib/api.ts`)

| Item | Check | Critério de Aprovação |
|------|-------|----------------------|
| `NEXT_PUBLIC_API_URL` | 🟡 Verificar | Configurado como `http://localhost:3210/api` |
| Todos os métodos tipados | 🟢 OK | Interfaces TypeScript para cada modelo |
| Error handling | 🟢 OK | `throw new Error()` com mensagem da API |
| `listMinds()` | 🟢 OK | `GET /v1/minds` |
| `getMindProfile(id)` | 🟢 OK | `GET /v1/minds/:id/profile` |
| `getRecommendations(id)` | 🟢 OK | `GET /v1/minds/:id/tools` |
| `getGaps(id)` | 🟢 OK | `GET /v1/minds/:id/gaps` |
| `getComponentScores(id)` | 🟡 Verificar | Endpoint existe no backend? `/v1/minds/:id/scores` |
| `getStats()` | 🔴 Verificar | `/v1/stats` existe no API routes? |
| Twitter methods | 🔴 Faltando | Métodos para Twitter ainda não existem |

**Ações necessárias (api.ts):**
- [ ] Confirmar `GET /v1/stats` existe e retorna `{total_contents, total_mius, total_drivers, total_minds}`
- [ ] Confirmar `GET /v1/minds/:id/scores` existe e retorna component scores
- [ ] Adicionar método `collectTwitter(mindId, handle?)` para Opção A/B

---

## 5. RESUMO DE AÇÕES PRIORIZADAS

### 🔴 CRÍTICO (Bloqueia funcionalidade)

| # | Componente | Problema | Solução |
|---|-----------|----------|---------|
| C1 | MindCard | Drivers sempre `-` | Adicionar count de drivers no `listMinds()` |
| C2 | CognitiveProfile | Radar Chart quebra sem dados | Estado vazio com mensagem |
| C3 | CognitiveProfile | Bar Chart quebra sem dados | Estado vazio com mensagem |
| C4 | PipelineRunner | Funciona sem mente selecionada | Guard + mensagem de aviso |
| C5 | store.ts | Sem error state global | Adicionar `error` + `clearError()` |
| C6 | api.ts | `/v1/stats` pode não existir | Confirmar/implementar endpoint |

### 🟠 IMPORTANTE (Experiência degradada)

| # | Componente | Problema |
|---|-----------|----------|
| I1 | Header | Tab "Perfil" disponível sem mente selecionada |
| I2 | page.tsx | Sem loading state no perfil |
| I3 | CreateMindModal | Sem campo Twitter Handle |
| I4 | Tab Ferramentas | Apenas placeholder, não usa API |
| I5 | Backend | Adicionar `/twitter/collect` e serviços |

### 🟡 MELHORIAS (Nice-to-have)

| # | Componente | Melhoria |
|---|-----------|---------|
| M1 | MindCard | Confirmação ao deletar |
| M2 | PipelineRunner | Botão cancelar + scroll automático |
| M3 | CognitiveProfile | CTA "Gerar Recomendações" quando vazio |
| M4 | CreateMindModal | Fechar ao clicar fora (backdrop) |
| M5 | layout.tsx | Favicon + viewport meta |
| M6 | Dashboard | Skeleton loading nos StatCards |

---

## 6. ORDEM DE IMPLEMENTAÇÃO RECOMENDADA

```
Sprint 1 (Backend — Twitter):
  1. Criar twitter_service.py (Opção A)
  2. Criar twitter_scraper_service.py (Opção B)
  3. Adicionar endpoints em app.py
  4. Adicionar TWITTER_BEARER_TOKEN ao .env

Sprint 2 (Bug Fixes Críticos):
  5. Corrigir MindCard — Drivers count (C1)
  6. Corrigir CognitiveProfile — estados vazios (C2, C3)
  7. Corrigir PipelineRunner — guard sem mente (C4)
  8. Implementar /v1/stats no backend (C6)
  9. Adicionar error state no store (C5)

Sprint 3 (Frontend Twitter + UX):
  10. Adicionar campo Twitter no CreateMindModal
  11. Implementar Tab Ferramentas (consumir /v1/tools)
  12. Desabilitar Tab Perfil sem mente selecionada (I1)
  13. Loading state no perfil (I2)

Sprint 4 (Qualidade):
  14. Skeleton loading no Dashboard
  15. Confirmação ao deletar mente
  16. Favicon + viewport meta
```

---

*Documento gerado por Aria 🏛️ — arquitetando o futuro 🏗️*
*Revisão: Urgente antes do próximo sprint de desenvolvimento*

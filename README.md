# PROJECT_IO - Sistema de Clonagem Cognitiva e Personalização

<p align="center">
  <strong>Pipeline de 6 fases para extração, análise e replicação de padrões mentais</strong>
</p>

---

## Visão Geral

O **PROJECT_IO** é um sistema avançado de clonagem cognitiva que permite extrair, analisar e replicar padrões mentais de indivíduos através de um pipeline de 6 fases. O sistema utiliza técnicas de ETL, processamento de linguagem natural e inferência psicológica para criar perfis cognitivos personalizados.

### Tese Central: IP Personalização

O sistema segue a tese de **IP Personalização** (Inteligência de Personalização), permitindo:
- Personalização de **educação**
- Personalização do **processo de vendas**
- Criação de **cursos únicos** por indivíduo
- **Vendas personalizadas** baseadas no perfil cognitivo

---

## Arquitetura do Sistema

### Pipeline de 6 Fases

```
FASE 1 - COLETA: ETL de fontes brutas (podcasts, artigos, tweets) → contents
FASE 2 - EXTRAÇÃO: InnerLens extrai MIUs (zero-inference) com validação
FASE 3 - INFERÊNCIA: Motor psicológico infere mind_drivers usando driver_relationships
FASE 4 - MAPEAMENTO: Drivers → Componentes via component_driver_map → Scores
FASE 5 - PERFIL: Agregação em minds com obsessões e valores
FASE 6 - RECOMENDAÇÃO: Match tools via tool_driver_affinities → Stack personalizado
```

---

## Tecnologias

| Camada | Tecnologia |
|--------|------------|
| **Backend** | Node.js + TypeScript + Express |
| **Frontend** | Next.js 14 + React 18 + TailwindCSS |
| **Banco de Dados** | Supabase (PostgreSQL + pgvector) |
| **AI/LLM** | OpenAI / Anthropic |
| **Scraper** | Python + FastAPI |
| **Cache** | Redis |
| **Queue** | BullMQ |

---

## Estrutura do Projeto

```
project_io/
├── frontend/                    # Interface web (Next.js)
│   ├── src/
│   │   ├── app/                 # Páginas (App Router)
│   │   ├── components/          # Componentes React
│   │   └── lib/                 # Utilitários e API client
│   └── package.json
│
├── project_io/                  # Backend (Node.js/TypeScript)
│   ├── src/
│   │   ├── api/                 # API REST
│   │   │   ├── middleware/      # Auth, rate limiting, etc.
│   │   │   └── routes/          # Endpoints
│   │   ├── config/              # Configurações
│   │   ├── lib/
│   │   │   ├── ai/              # Integração com LLMs
│   │   │   ├── db/              # Conexão Supabase
│   │   │   └── utils/           # Utilitários
│   │   └── services/
│   │       ├── collection/      # FASE 1 - Coleta
│   │       ├── extraction/      # FASE 2 - Extração
│   │       ├── inference/       # FASE 3 - Inferência
│   │       ├── mapping/         # FASE 4 - Mapeamento
│   │       ├── profiling/       # FASE 5 - Perfil
│   │       └── recommendation/  # FASE 6 - Recomendação
│   ├── scraper/                 # Serviço Python de scraping
│   │   ├── app.py               # FastAPI principal
│   │   ├── scraper_service.py   # Lógica de scraping
│   │   ├── youtube_transcript_service.py
│   │   └── twitter_scraper_service.py
│   ├── supabase/
│   │   ├── migrations/          # Scripts SQL
│   │   └── seeds/               # Dados iniciais
│   ├── docs/
│   │   └── PROJECT.md           # Documentação detalhada
│   └── package.json
│
└── README.md                    # Este arquivo
```

---

## Instalação

### Pré-requisitos

- Node.js >= 18.0.0
- Python >= 3.10
- Conta no Supabase
- Chaves de API (OpenAI e/ou Anthropic)

### 1. Clone o repositório

```bash
git clone <repository-url>
cd project_io
```

### 2. Configure o Backend

```bash
cd project_io

# Instale as dependências
npm install

# Copie o arquivo de ambiente
cp .env.example .env

# Configure as variáveis de ambiente
# Edite .env com suas credenciais
```

### 3. Configure o Frontend

```bash
cd ../frontend

# Instale as dependências
npm install

# Configure as variáveis de ambiente
# Crie .env.local com suas credenciais
```

### 4. Configure o Scraper (Python)

```bash
cd ../project_io/scraper

# Crie um ambiente virtual
python -m venv venv

# Ative o ambiente virtual
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instale as dependências
pip install -r requirements.txt
```

### 5. Configure o Banco de Dados

```bash
# Execute as migrações no Supabase
# Via Supabase CLI:
supabase db push

# Ou execute os scripts SQL manualmente no dashboard do Supabase
```

---

## Variáveis de Ambiente

### Backend (`project_io/.env`)

```env
# Servidor
PORT=3000
NODE_ENV=development

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key

# OpenAI
OPENAI_API_KEY=sk-your-openai-key

# Anthropic (opcional)
ANTHROPIC_API_KEY=your-anthropic-key

# Redis (opcional)
REDIS_URL=redis://localhost:6379

# Scraper
SCRAPER_SERVICE_URL=http://localhost:8000
```

### Frontend (`frontend/.env.local`)

```env
NEXT_PUBLIC_API_URL=http://localhost:3000
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
```

---

## Executando o Projeto

### Opção 1: Script Windows (Recomendado)

```bash
# Na raiz do projeto, execute:
project_io/start-all.bat
```

### Opção 2: Manualmente

```bash
# Terminal 1 - Scraper (Python)
cd project_io/scraper
python app.py

# Terminal 2 - Backend (Node.js)
cd project_io
npm run dev

# Terminal 3 - Frontend (Next.js)
cd frontend
npm run dev
```

### Portas

| Serviço | Porta |
|---------|-------|
| Backend API | 3000 |
| Scraper API | 8000 |
| Frontend | 3211 |

---

## API Endpoints

### Collection (FASE 1)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/contents` | Criar novo conteúdo |
| `GET` | `/api/v1/contents` | Listar conteúdos |
| `POST` | `/api/v1/collect/youtube` | Coletar vídeo do YouTube |
| `POST` | `/api/v1/collect/youtube/batch` | Coletar múltiplos vídeos |

### Extraction (FASE 2)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/extract/fragment` | Fragmentar conteúdo |
| `POST` | `/api/v1/extract/mius` | Extrair MIUs |
| `POST` | `/api/v1/extract/llm` | Extrair MIUs usando LLM |

### Inference (FASE 3)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/infer` | Inferir drivers de MIU |
| `POST` | `/api/v1/infer/llm` | Inferir usando LLM |
| `POST` | `/api/v1/pipeline` | Pipeline completo |

### Profiling (FASE 5)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/minds` | Criar nova mente |
| `GET` | `/api/v1/minds` | Listar mentes |
| `GET` | `/api/v1/minds/:id/profile` | Obter perfil agregado |

### Recommendation (FASE 6)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/recommend/:mindId` | Gerar recomendações |
| `GET` | `/api/v1/tools` | Listar ferramentas |
| `GET` | `/api/v1/minds/:mindId/tools` | Ferramentas recomendadas |

---

## Scripts Disponíveis

### Backend

```bash
npm run dev          # Desenvolvimento com hot-reload
npm run build        # Compilar TypeScript
npm start            # Produção
npm test             # Executar testes
npm run lint         # Linting
npm run typecheck    # Verificação de tipos
```

### Frontend

```bash
npm run dev          # Desenvolvimento (porta 3211)
npm run build        # Build de produção
npm start            # Produção
npm run lint         # Linting
```

### Scraper

```bash
python app.py        # Iniciar servidor FastAPI
```

---

## Documentação

- [`project_io/docs/PROJECT.md`](project_io/docs/PROJECT.md) - Documentação técnica completa
- [`project_io/AGENTS.md`](project_io/AGENTS.md) - Diretrizes para agentes de desenvolvimento
- [`project_io/scraper/README.md`](project_io/scraper/README.md) - Documentação do scraper

---

## Roadmap

### v0.1 - MVP ✅
- [x] FASE 1: Coleta de tweets e artigos
- [x] FASE 2: Extração de MIUs
- [x] FASE 3: Motor de inferência básico
- [x] API REST completa
- [x] Integração com YouTube
- [x] Integração com OpenAI

### v0.2 - Core ✅
- [x] FASE 4: Mapeamento de componentes
- [x] FASE 5: Criação de perfis
- [x] FASE 6: Motor de recomendação

### v0.3 - Recomendação
- [x] Catálogo de ferramentas (seeds iniciais)
- [ ] Catálogo de 1000+ ferramentas
- [ ] Interface web completa

### v1.0 - Produção
- [ ] Autenticação e multi-tenancy
- [ ] Integrações com plataformas externas (X/Twitter)

---

## Contribuição

Ver arquivo [`AGENTS.md`](project_io/AGENTS.md) para diretrizes de desenvolvimento.

---

## Licença

Proprietária - Uso interno **BELLION**

---

<p align="center">
  Desenvolvido por <strong>BELLION</strong>
</p>

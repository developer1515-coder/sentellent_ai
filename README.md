# Chief of Staff — AI Executive Assistant

An AI-powered executive assistant that integrates with Gmail and Google Calendar to help you manage your inbox, schedule, and communications through a conversational chat interface.

---

## Project Structure

```
backend (2)/
├── backend/        ← FastAPI + LangGraph + Celery backend
├── frontend/       ← Vite + React + TypeScript frontend
├── infra/          ← Terraform infrastructure (AWS)
└── .github/        ← CI/CD workflows (GitHub Actions)
```

---

## Screenshots

### 💬 Chat — AI-powered conversational interface
![Chat](docs/screenshots/chat.png)

### 📧 Email — Inbox with AI-assisted replies
![Email](docs/screenshots/email.png)

### 📅 Calendar — Natural-language AI scheduler
![Calendar](docs/screenshots/calendar.png)

### 🧠 Memory Inspector — What your assistant knows about you
![Memory](docs/screenshots/memory.png)

### ⚙️ Settings — Profile & agent preferences
![Settings](docs/screenshots/settings.png)

---

## Tech Stack

### Frontend
| Technology | Version | Purpose |
|------------|---------|---------|
| React | 18 | UI framework |
| TypeScript | — | Type safety |
| Vite | 5 | Build tool & dev server |
| TailwindCSS | 4 | Styling |
| shadcn/ui + Radix UI | — | Component library |
| TanStack Query | 5 | Server state & data fetching |
| Wouter | 3 | Client-side routing |
| React Hook Form + Zod | — | Form validation |
| Framer Motion | 11 | Animations |
| Lucide React | — | Icons |
| date-fns | 3 | Date formatting |

### Backend
| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.11 | Runtime |
| FastAPI | 0.115 | REST API framework |
| Uvicorn | 0.32 | ASGI server |
| LangGraph | ≥0.2.68 | AI agent orchestration |
| LangChain | ≥0.3.14 | LLM abstraction layer |
| langchain-google-genai | 2.1.12 | Gemini API integration |
| SQLAlchemy (async) | 2.0 | ORM |
| Alembic | 1.14 | Database migrations |
| Celery + Redis | 5.4 | Background task queue |
| Pydantic v2 | 2.10 | Data validation & settings |
| asyncpg | 0.30 | Async PostgreSQL driver |
| python-jose | — | JWT authentication |
| cryptography (Fernet) | — | OAuth token encryption |
| structlog | — | Structured logging |
| slowapi | — | Rate limiting |
| instructor | — | Structured LLM outputs |
| httpx | — | Async HTTP client |

### AI & Integrations
| Technology | Purpose |
|------------|---------|
| Google Gemini 2.5 Flash | Default LLM for chat & reasoning |
| gemini-embedding-001 (3072 dims) | Semantic memory embeddings |
| OpenAI GPT-4o | Alternative LLM (configurable via `LLM_PROVIDER`) |
| Google Gmail API | Email read, send, draft |
| Google Calendar API | Event list, create, delete |
| Google OAuth 2.0 | Authentication & API access |

### Data & Infrastructure
| Technology | Purpose |
|------------|---------|
| PostgreSQL 15 | Primary relational database |
| pgvector | Vector similarity search (AI memory) |
| Redis 7 | Celery broker & result backend |
| Docker & Docker Compose | Local development environment |
| AWS ECS Fargate | Container hosting (API, Worker, Beat) |
| AWS RDS | Managed PostgreSQL in production |
| AWS ElastiCache | Managed Redis in production |
| AWS S3 + CloudFront | Frontend static hosting + CDN |
| AWS Secrets Manager | Secrets management |
| AWS ECR | Docker image registry |
| Terraform | Infrastructure as Code |
| GitHub Actions | CI/CD pipeline |

---

## Local Development

### Prerequisites

- Docker & Docker Compose
- Node.js ≥ 20
- Python 3.11

### 1. Backend

```bash
cd backend

# Copy and configure environment
cp .env.example .env
# Fill in: GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GEMINI_API_KEY

# Start all services (API + Celery worker + Celery beat + PostgreSQL + Redis)
docker compose up
```

The API will be available at **http://localhost:8000**

**Run DB migrations** (first time only):
```bash
docker compose run --rm migrate
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

The UI will be available at **http://localhost:5173**

---

## Environment Variables

Copy `backend/.env.example` to `backend/.env` and fill in:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL async connection string |
| `REDIS_URL` | Redis connection URL |
| `SECRET_KEY` | JWT signing secret — `python -c "import secrets; print(secrets.token_hex(32))"` |
| `FERNET_KEY` | OAuth token encryption key — `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `GOOGLE_CLIENT_ID` | From Google Cloud Console |
| `GOOGLE_CLIENT_SECRET` | From Google Cloud Console |
| `GOOGLE_REDIRECT_URI` | OAuth callback URL (default: `http://localhost:8000/api/v1/auth/google/callback`) |
| `LLM_PROVIDER` | `gemini` (recommended) or `openai` |
| `GEMINI_API_KEY` | Required when `LLM_PROVIDER=gemini` |
| `GEMINI_MODEL` | Default: `gemini-2.5-flash` |
| `OPENAI_API_KEY` | Required when `LLM_PROVIDER=openai` |
| `OPENAI_MODEL` | Default: `gpt-4o` |

---

## AWS Infrastructure Deployment

All infrastructure is managed with Terraform in the `infra/` directory.

### Quick Start

```bash
# 1. Bootstrap remote state (one-time)
cd infra/bootstrap
terraform init && terraform apply

# 2. Configure variables
cd ../infra
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars — set app_domain and api_domain

# 3. Deploy
terraform init
terraform plan
terraform apply
```

See `infra/terraform.tfvars.example` for all available configuration options.



### CI/CD

Push to `main` → GitHub Actions automatically:
1. Builds & pushes Docker image to ECR
2. Runs `terraform apply`
3. Runs DB migrations via ECS one-off task
4. Builds & deploys frontend to S3 + invalidates CloudFront cache

**Required GitHub Secrets:** `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`  
**Required GitHub Variables:** `APP_DOMAIN`, `API_DOMAIN`

---

## Key Features

- **AI Chat** — Conversational interface powered by a LangGraph agent with tool-use (Gmail + Calendar actions)
- **Real-time Streaming** — Token-by-token AI responses via Server-Sent Events (SSE)
- **Email Management** — Read, summarize, and AI-draft replies to Gmail messages
- **Calendar** — View events and schedule meetings with natural language via the AI scheduler
- **AI Memory** — Semantic vector memory (pgvector) that learns your preferences, facts, and context over time
- **Google OAuth** — Secure sign-in with full Gmail & Calendar API access (read, send, modify)
- **Background Workers** — Celery workers for async email ingestion and memory embedding

---

## API Documentation

When running locally, interactive API docs are available at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc


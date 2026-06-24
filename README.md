# 🤖 Agentic Code Review & Documentation Assistant

> An AI-powered, full-stack code review platform. Paste any public **or private** GitHub repository URL, and an autonomous LangGraph agent clones it, analyzes the Python source code, generates Google-style docstrings, detects bugs, improves READMEs, streams real-time progress to the UI via WebSocket, and opens a **real Pull Request** — all automatically.

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?logo=fastapi)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-14-black?logo=nextdotjs)](https://nextjs.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2-purple)](https://langchain-ai.github.io/langgraph)
[![Groq](https://img.shields.io/badge/LLM-Groq%20Llama%203.3%2070B-orange)](https://groq.com)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://docker.com)
[![NextAuth](https://img.shields.io/badge/Auth-NextAuth.js-black?logo=github)](https://next-auth.js.org)

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔐 **GitHub OAuth Login** | Sign in with GitHub via NextAuth.js — enables private repo analysis |
| 🤖 **LangGraph Agent Pipeline** | 12-node autonomous state machine orchestrates the entire review |
| 📝 **Docstring Generation** | Google-style docstrings generated for every undocumented function |
| 🐛 **Bug Detection** | Rule-based scanner finds bare excepts, mutable defaults, hardcoded secrets & more |
| 🧠 **LLM Explanations** | Each bug gets a plain-English explanation and fix suggestion via Groq Llama 3.3 70B |
| 📖 **README Improvement** | AI scores and rewrites weak READMEs automatically |
| ✅ **Syntax Verification** | Every patched file is re-parsed with `ast.parse` before committing |
| 🔀 **Real GitHub PR** | Commits to a new branch and opens a real Pull Request on the target repo |
| ⚡ **Live Terminal Logs** | WebSocket streams real-time pipeline logs to the UI as they happen |
| 📊 **Side-by-Side Diffs** | Visual diff viewer shows exactly what changed in README improvements |
| 🐳 **Docker Compose** | One-command deployment: `docker compose up` |

---

## 🎯 How It Works

1. **Sign in with GitHub** → OAuth grants access to public & private repositories
2. **Paste any GitHub URL** → the agent clones the repo using your session token
3. **AST Analysis** → extracts every function, method, and class with full metadata
4. **Docstring Generation** → Groq LLM writes Google-style docstrings for undocumented functions
5. **Bug Detection** → 10+ rule-based checks flag common Python anti-patterns
6. **LLM Explanation** → each finding gets a severity rating, explanation, and suggested fix
7. **README Scoring** → LLM scores the README; rewrites it if score < 70
8. **Syntax Verification** → every changed file is validated with `ast.parse`
9. **Git Push + PR** → commits changes to `codex/review-<id>` branch, opens a real GitHub PR
10. **Live UI** → WebSocket streams every log line to the browser terminal in real time

---

## 🏗️ Architecture

```mermaid
graph TD
    User([User]) -->|GitHub OAuth| Frontend[Next.js 14 Frontend]
    Frontend -->|Submit Repo URL + Bearer Token| API[FastAPI Backend]
    
    subgraph "Backend Engine"
        API -->|WebSocket Logs| Frontend
        API --> DB[(SQLite Database)]
        API -->|Trigger Pipeline| Graph[LangGraph Agent]
        
        subgraph "LangGraph State Machine — 12 Nodes"
            Graph --> N1[1. Ingest & Clone]
            N1 --> N2[2. Filter Files]
            N2 --> N3[3. AST Parser]
            N3 --> N4[4. Plan Docstrings]
            N4 --> N5[5. Generate Docstrings]
            N5 --> N6[6. Apply Patches]
            N6 --> N7[7. Rule Scanner]
            N7 --> N8[8. Explain Bugs]
            N8 --> N9[9. Improve README]
            N9 --> N10[10. Syntax Verification]
            N10 --> N11[11. Git Commit & Push]
            N11 --> N12[12. Open GitHub PR]
        end
        
        Graph -->|LLM Calls| Groq[Groq Llama 3.3 70B]
    end
    
    N1 -->|Clone via OAuth Token| GH[GitHub]
    N12 -->|Create PR| GH
```

---

## 🗂️ Project Structure

```
agentic-code-review-assistant/
├── backend/
│   └── app/
│       ├── main.py                  # FastAPI entrypoint + lifespan
│       ├── api/
│       │   ├── routes.py            # REST endpoints + OAuth token forwarding
│       │   ├── schemas.py           # Pydantic request/response schemas
│       │   └── websockets.py        # WebSocket log streaming
│       ├── agent/
│       │   ├── graph.py             # LangGraph pipeline (12 nodes)
│       │   ├── state.py             # TypedDict shared state
│       │   └── nodes/               # One file per pipeline node
│       ├── services/
│       │   ├── github_service.py    # PyGitHub — repo info, PR creation
│       │   ├── git_service.py       # GitPython — clone, branch, commit, push
│       │   └── llm_service.py       # Groq API wrapper
│       ├── db/                      # SQLAlchemy models + CRUD + migrations
│       ├── parsers/                 # Python AST parser + file classifier
│       └── utils/                   # Config, logging, text utils
├── frontend/
│   ├── app/
│   │   ├── page.tsx                 # Landing page + repo input
│   │   ├── review/[jobId]/page.tsx  # Live review progress + results
│   │   └── api/auth/[...nextauth]/  # NextAuth GitHub OAuth route
│   ├── components/
│   │   ├── Navbar.tsx               # GitHub login/logout UI
│   │   ├── RepoInput.tsx            # URL input with OAuth token passthrough
│   │   ├── ProgressTracker.tsx      # Pipeline stage progress sidebar
│   │   ├── TerminalLogs.tsx         # Live WebSocket log terminal
│   │   ├── FindingsTabs.tsx         # Bugs, docs, README, verification tabs
│   │   ├── CodeDiffViewer.tsx       # Side-by-side diff viewer
│   │   └── ResultCards.tsx          # Summary stat cards
│   ├── lib/
│   │   ├── api.ts                   # Typed API client with auth header
│   │   ├── auth.ts                  # NextAuth config
│   │   └── types.ts                 # Shared TypeScript types
│   └── types/
│       └── next-auth.d.ts           # Session type augmentation
├── Dockerfile                        # Backend Docker image
├── frontend/Dockerfile               # Frontend Docker image (standalone)
├── docker-compose.yml                # Full stack orchestration
├── .env.example                      # Backend env template
├── frontend/.env.example             # Frontend env template
└── requirements.txt
```

---

## 🚀 Quick Start

### Option A — Docker (Recommended, One Command)

```bash
git clone https://github.com/Ammra082/agentic-code-review-assistant.git
cd agentic-code-review-assistant

# Configure environment
cp .env.example .env
cp frontend/.env.example frontend/.env.local
# Edit both files with your credentials (see Environment Variables below)

# Start everything
docker compose up --build

# Open http://localhost:3000
```

### Option B — Local Development

**Backend:**
```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your credentials

cd backend
python -m uvicorn app.main:app --reload --reload-dir app
```

**Frontend:**
```bash
cd frontend
npm install
cp .env.example .env.local
# Edit .env.local with your credentials

npm run dev
# Open http://localhost:3000
```

---

## 🔑 Environment Variables

### Backend (`.env`)

| Variable | Description | Required |
|---|---|---|
| `GITHUB_TOKEN` | GitHub PAT with `repo` scope (for bot commits/PRs) | ✅ |
| `GITHUB_USERNAME` | Your GitHub username | ✅ |
| `GROQ_API_KEY` | Groq API key — free at [console.groq.com](https://console.groq.com) | ✅ |
| `GROQ_MODEL` | Model ID (default: `llama-3.3-70b-versatile`) | ✅ |
| `DATABASE_URL` | SQLite path (default: `sqlite:///./data/jobs.db`) | ✅ |
| `MAX_FILE_SIZE_KB` | Skip files larger than this (default: `500`) | Optional |
| `MAX_FUNCTIONS_PER_JOB` | Limit LLM calls per job (default: `100`) | Optional |

### Frontend (`frontend/.env.local`)

| Variable | Description | Required |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Backend URL (default: `http://localhost:8000`) | ✅ |
| `GITHUB_ID` | GitHub OAuth App Client ID | ✅ |
| `GITHUB_SECRET` | GitHub OAuth App Client Secret | ✅ |
| `NEXTAUTH_URL` | Your frontend URL | ✅ |
| `NEXTAUTH_SECRET` | Random secret (`openssl rand -base64 32`) | ✅ |

> **Create a GitHub OAuth App** at [github.com/settings/developers](https://github.com/settings/developers)
> Set callback URL to: `http://localhost:3000/api/auth/callback/github`

---

## 🔌 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/review` | Submit a repo URL → returns `job_id` |
| `GET` | `/review/{job_id}/status` | Poll pipeline progress |
| `GET` | `/review/{job_id}/results` | Full results: docstrings, bugs, PR link |
| `WS` | `/review/{job_id}/logs` | WebSocket stream of live log output |

```bash
# Submit a review (public repo)
curl -X POST http://localhost:8000/review \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/psf/requests"}'

# Submit with OAuth token (private repo)
curl -X POST http://localhost:8000/review \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <github_oauth_token>" \
  -d '{"repo_url": "https://github.com/you/private-repo"}'
```

---

## 🛡️ Safety & Quality

- **Never touches**: `node_modules`, `venv`, `.git`, lockfiles, binaries, migrations
- **Syntax validation**: every patched file re-parsed with `ast.parse` before commit
- **Conservative patching**: if a patch might corrupt code, it's skipped
- **No secret leakage**: OAuth tokens are never logged or persisted to DB
- **WebSocket isolation**: logs are per-job, never cross-contaminated

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

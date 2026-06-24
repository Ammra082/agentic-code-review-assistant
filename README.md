# 🤖 Agentic Code Review & Documentation Assistant

> An AI-powered code review system that clones your GitHub repository, analyzes Python source code, generates Google-style docstrings, detects bugs, improves READMEs, and opens a **real Pull Request** — all automatically.

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?logo=fastapi)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-14-black?logo=nextdotjs)](https://nextjs.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2-purple)](https://langchain-ai.github.io/langgraph)
[![Groq](https://img.shields.io/badge/LLM-Groq%20Llama%203.3%2070B-orange)](https://groq.com)

---

## 🎯 What It Does

1. **Paste a GitHub URL** → the agent clones the repo locally
2. **AST Analysis** → extracts every function, method, and class with full metadata
3. **Docstring Generation** → generates Google-style docstrings for undocumented functions via Groq LLM
4. **Bug Detection** → rule-based scanner flags: bare excepts, mutable defaults, hardcoded secrets, swallowed exceptions, debug prints, and more
5. **LLM Explanation** → each finding gets a plain-English explanation and fix suggestion
6. **README Improvement** → weak or missing READMEs are improved by the LLM
7. **Verification** → every patched file is re-parsed with `ast.parse` before committing
8. **PR Creation** → commits to a new branch `codex/review-<id>`, pushes, opens a real GitHub PR

---

## 🏗️ Architecture

```mermaid
graph TD
    User([User]) -->|OAuth Login| Frontend[Next.js Frontend]
    Frontend -->|Submit Repo URL| API[FastAPI Backend]
    
    subgraph "Backend Engine"
        API -->|WebSocket| Frontend
        API --> DB[(SQLite Database)]
        API -->|Trigger Pipeline| Graph[LangGraph Agent]
        
        subgraph "LangGraph State Machine"
            Graph --> N1[1. Ingest & Clone]
            N1 --> N2[2. AST Parser]
            N2 --> N3[3. Plan Docstrings]
            N3 --> N4[4. Generate Docstrings]
            N4 --> N5[5. Apply Patches]
            N5 --> N6[6. Rule Scanner]
            N6 --> N7[7. Explain Bugs]
            N7 --> N8[8. Improve README]
            N8 --> N9[9. Syntax Verification]
            N9 --> N10[10. Git Commit & Push]
            N10 --> N11[11. Open GitHub PR]
        end
        
        Graph -->|API Calls| Groq[Groq Llama 3 70B]
    end
    
    N1 -->|Clone| GH[GitHub]
    N11 -->|Create PR| GH
```

---

## 🗂️ Project Structure

```
agentic-code-review-assistant/
├── backend/
│   └── app/
│       ├── main.py              # FastAPI entrypoint
│       ├── api/
│       │   ├── routes.py        # REST endpoints
│       │   └── schemas.py       # Pydantic schemas
│       ├── agent/
│       │   ├── graph.py         # LangGraph pipeline (12 nodes)
│       │   ├── state.py         # TypedDict state
│       │   └── nodes/           # 12 pipeline nodes
│       ├── services/            # GitHub, Git, LLM, Verification
│       ├── db/                  # SQLAlchemy models + CRUD
│       ├── parsers/             # Python AST + file filters
│       ├── utils/               # Config, logging, text utils
│       └── benchmark/           # Seeded repo + benchmark runner
├── frontend/
│   ├── app/                     # Next.js 14 App Router pages
│   ├── components/              # React components
│   └── lib/                     # API client, types, utils
├── workspace/
│   └── temp_repos/             # Cloned repos (git-ignored)
├── .env.example
├── Dockerfile                  # Backend
├── frontend/Dockerfile         # Frontend
├── docker-compose.yml
└── requirements.txt
```

---

## ⚙️ Setup & Installation

### Prerequisites

- Python 3.11+
- Git
- Node.js 20+ (for frontend)
- A GitHub Personal Access Token with `repo` scope
- A Groq API key (free at [console.groq.com](https://console.groq.com))

### 1. Clone & Configure

```bash
git clone <this-repo>
cd agentic-code-review-assistant

cp .env.example .env
# Edit .env and fill in your credentials
```

### 2. Backend Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Run the backend
cd backend
PYTHONPATH=. python -m uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:3000
```

### 4. Docker (All-in-One)

```bash
docker-compose up --build
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

---

## 🔑 Environment Variables

| Variable | Description | Required |
|---|---|---|
| `GITHUB_TOKEN` | GitHub PAT with `repo` scope | ✅ |
| `GITHUB_USERNAME` | GitHub username | ✅ |
| `GROQ_API_KEY` | Groq API key | ✅ |
| `GROQ_MODEL` | Groq model (default: `llama-3.3-70b-versatile`) | ✅ |
| `CORS_ORIGINS` | Frontend origin for CORS | ✅ |
| `DATABASE_URL` | SQLite DB path | ✅ |
| `MAX_FILE_SIZE_KB` | Skip files larger than this | Optional |
| `MAX_FUNCTIONS_PER_JOB` | Limit LLM calls per job | Optional |

---

## 🔌 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/review` | Submit a repo URL → returns `job_id` |
| `GET` | `/review/{job_id}/status` | Poll pipeline progress |
| `GET` | `/review/{job_id}/results` | Full results: docstrings, bugs, PR |

### Example

```bash
# Submit a review
curl -X POST http://localhost:8000/review \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/psf/requests"}'

# Poll status
curl http://localhost:8000/review/<job_id>/status

# Get results
curl http://localhost:8000/review/<job_id>/results
```

---

## 🧬 Pipeline Architecture

```
ingest_repo → filter_files → ast_analysis → docstring_plan →
docstring_patch → bug_scan_rules → bug_explain_llm →
readme_improve → verify_changes → git_commit_push →
create_pr → assemble_report
```

Each node updates job status in SQLite and the frontend polls every 2.5s.

---

## 🛡️ Safety Features

- **Never touches**: `node_modules`, `venv`, `.git`, lockfiles, binary files, migrations
- **Parse validation**: every patched file is re-parsed with `ast.parse` before commit
- **Skip on ambiguity**: if a patch might corrupt code, it's skipped, not applied
- **Conservative bug detection**: only flags defensible, rule-confirmed issues
- **No secret leakage**: tokens are never logged

---

## 📊 Benchmark Mode

Test the system against a seeded repository with known issues:

```bash
cd backend
PYTHONPATH=. python -m app.benchmark.benchmark_runner \
  --repo-url https://github.com/encode/httpx
```

Outputs:
- Docstring coverage before/after
- Bug detection rate (precision + recall)
- Total processing time
- PR URL

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -m 'feat: add my feature'`
4. Push and open a PR

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

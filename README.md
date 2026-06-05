# Cortex AI

**60+ AI features across code review, security, DevOps, and cyber intelligence — one API, fully autonomous**

Cortex AI is a self-hosted FastAPI platform that puts autonomous AI agents to work across your entire software development lifecycle. Point it at a repo and it handles code reviews, security audits, test generation, sprint planning, documentation, and a full cybersecurity threat-intelligence suite — all behind a single authenticated REST API with real-time WebSocket progress updates.

## Why Cortex AI?

Running a code review tool, a security scanner, and a docs generator separately means three configs, three API keys, and three places for things to break. Cortex AI runs every capability through a unified agent layer. One task — "review all Python files for security issues and write tests for uncovered functions" — fires a single request and streams back live progress until it's done.

## What It Does

```
Request → FastAPI → API Key Auth → Rate Limiter
                          ↓
              agent/task  →  WebSocket stream
                          ↓
     ┌──────────────────────────────────────────┐
     │            Autonomous Agent Layer         │
     │  CoreAgent │ TeamAgent │ UltraWork        │
     │  Sisyphus │ RalphLoop │ Prometheus        │
     └──────────────────────────────────────────┘
                          ↓
     ┌──────────────────────────────────────────┐
     │     Code Analysis  │  DevOps  │  Dev Suite │
     │     CyberShield™   │  Productivity         │
     └──────────────────────────────────────────┘
                          ↓
              Findings + Fixes + Artifacts
```

## Quick Start

```bash
pip install -r requirements.txt
cp .env.example .env          # add ANTHROPIC_API_KEY=sk-ant-...
uvicorn main:app --reload --port 8000
```

Run a code review immediately:

```bash
curl -X POST http://localhost:8000/review \
  -H "X-API-Key: cortex-key-abc123" \
  -H "Content-Type: application/json" \
  -d '{
    "code": "def login(user, pwd):\n  return db.query(f\"SELECT * FROM users WHERE name={user}\")",
    "language": "python"
  }'
```

Interactive docs at **http://localhost:8000/docs**

## What You Get

| Feature | Description |
|---|---|
| 🤖 **Autonomous Agents** | 7 agent types — fire a task, stream progress, receive results |
| 🔍 **Code Review** | AI review with severity-ranked findings and inline fix suggestions |
| 🔒 **Security Scan** | Static analysis + OWASP/PCI-DSS/HIPAA/SOC2 compliance checks |
| 🧪 **Test Generation** | Auto-generate unit and integration tests from source code |
| 🏗️ **IaC Generator** | Terraform / Kubernetes / Dockerfile configs from a description |
| 🐛 **Bug Prediction** | Predict bugs before they happen using static + behavioral analysis |
| 🛡️ **CyberShield Suite** | 12 exclusive cyber intelligence modules — threat DNA to deepfake detection |
| 🔧 **Dev Suite** | 8 developer productivity tools — PR autopilot, SQL optimizer, regex generator |
| 📡 **Real-Time Streaming** | WebSocket endpoint streams live agent progress |
| 💳 **Built-in Billing** | Stripe (global) + ToyyibPay (Malaysia) — Free / Pro / Enterprise tiers |

## Autonomous Agents

| Agent | What It Does |
|---|---|
| **CoreAgent** | Runs multi-step tasks on a repo with auto-commit and test execution |
| **TeamAgent** | Orchestrates multiple specialist agents in parallel toward a shared objective |
| **UltraWork Engine** | Every agent activates simultaneously; loops until 0 todos remain |
| **Sisyphus Orchestrator** | Discipline agents (Hephaestus, Oracle, Librarian, Explore) running in parallel |
| **RalphLoop** | Self-referential task loop that doesn't stop until the codebase is clean |
| **Background Agents** | Fire-and-forget specialists; poll for results when ready |
| **Prometheus Planner** | AI interviews you before planning; builds a structured execution plan |

## Code Analysis

| Endpoint | What It Does |
|---|---|
| `POST /review` | AI code review with severity-ranked findings |
| `POST /security/scan` | Static security analysis |
| `POST /tests/generate` | Auto-generate unit/integration tests |
| `POST /compliance/check` | Check against OWASP, PCI-DSS, HIPAA, SOC2 |
| `POST /tech-debt/analyze` | Quantify and prioritize technical debt |
| `POST /legacy/modernize` | Rewrite legacy code to modern patterns |
| `POST /architecture/diagram` | Generate architecture diagrams from code |
| `POST /bugs/predict` | Predict bugs before they happen |
| `POST /dependencies/audit` | Audit third-party dependencies for CVEs |

## CyberShield Suite

| Feature | Description |
|---|---|
| 🧬 **ThreatDNA™** | Behavioral fingerprint of any attack pattern, mapped to MITRE ATT&CK |
| 🌍 **APT Attribution Engine** | Nation-state & criminal group attribution from IOCs and TTPs |
| 🔮 **Zero-Day Oracle™** | Predicts undiscovered vulnerabilities Snyk/Semgrep/Bandit miss |
| 📦 **Supply Chain Poison Detector** | Typosquatting, dependency confusion, malicious commits |
| 🔴 **RedTeam Agent™** | Autonomous AI pentester — chains vulns into full attack paths |
| 🚨 **Scam Shield™** | Detects Malaysian and global scam/fraud messages |
| 🔏 **Privacy DNA™** | Personal digital exposure with cleanup roadmap |
| 🤖 **Deepfake Detector™** | AI-generated content and synthetic identity analysis |
| 🕵️ **Dark Web Monitor™** | Personal data breach intelligence |
| 📊 **CVEIntel™** | CVE intelligence with CVSS, EPSS, PoC status, and remediation |
| 🗺️ **ThreatModeler™** | STRIDE + MITRE ATT&CK threat modeling |
| 📋 **LogForensics™** | AI log analysis for attack detection and IOC extraction |

## Dev Suite

| Tool | What It Does |
|---|---|
| **PR Autopilot™** | Complete PR descriptions from git diff |
| **Regex Whisperer™** | Natural language ↔ regex conversion |
| **QueryForge™** | SQL query optimizer with index recommendations |
| **APIContract™** | Auto-generate OpenAPI 3.0 specs |
| **ChangelogAI™** | Semantic changelogs from commit history |
| **DockerForge™** | Production Dockerfiles from tech stack description |
| **ErrorStudio™** | RFC 7807-compliant error message transformer |
| **LoadForge™** | k6 / Locust / Artillery load test script generator |

## API Reference

### `POST /agent/task` — Autonomous Agent Task

**Headers:** `X-API-Key: your-key` | `Content-Type: application/json`

**Request:**
```json
{
  "task": "Review all Python files for security issues and write tests for uncovered functions",
  "repo_path": "/path/to/my/project",
  "auto_commit": false,
  "run_tests": true
}
```

**Response:**
```json
{"task_id": "task-abc123", "status": "running", "ws_url": "ws://localhost:8000/ws"}
```

Connect to `ws://localhost:8000/ws` to receive live progress updates.

### `POST /review` — Code Review

```json
{"code": "...", "language": "python"}
```

### `POST /cyber/scam-shield` — Scam Detection

```json
{"message": "Congratulations! You have won RM5000. Click here to claim..."}
```

### `POST /cyber/threat-dna` — ThreatDNA™ Analysis

```json
{"ioc": "185.220.101.0/24", "type": "ip"}
```

### `GET /agent/task/{id}` — Task Status

### `GET /analytics` — Usage statistics and token cost summary

## API Tiers

| Endpoint | Free | Pro | Enterprise |
|---|---|---|---|
| `/review`, `/security/scan` | ✅ | ✅ | ✅ |
| `/agent/task` | ✅ | ✅ | ✅ |
| `/agent/team`, `/ultrawork` | ❌ | ✅ | ✅ |
| CyberShield Suite | ❌ | ✅ | ✅ |
| RedTeam Agent™, APT Attribution | ❌ | ❌ | ✅ |
| Rate limit | 10/min | 100/min | 1000/min |

## Configuration

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Required — your Anthropic API key |
| `ADMIN_SECRET` | Admin endpoint secret |
| `INITIAL_API_KEYS` | Comma-separated pre-loaded API keys |
| `STRIPE_SECRET_KEY` | Enables Stripe billing (optional) |
| `TOYYIBPAY_API_KEY` | Enables ToyyibPay billing — Malaysia (optional) |
| `PASSWORD_ANALYZER_URL` | Password Analyzer microservice URL (optional) |
| `PHISHING_DETECTOR_URL` | PhishGuard microservice URL (optional) |
| `SSL_ANALYZER_URL` | SSLGuard microservice URL (optional) |
| `EMAIL_ANALYZER_URL` | MailGuard microservice URL (optional) |

## Project Structure

```
cortex-ai/
├── main.py                 # FastAPI app & all route definitions
├── config.py               # Settings (loaded from .env)
├── auth.py                 # API key store & dependency helpers
├── models.py               # Pydantic request/response models
├── rate_limiter.py         # SlowAPI rate limiting
├── analytics.py            # Usage tracking
├── agents/
│   ├── core.py             # CoreAgent — single autonomous agent
│   ├── team.py             # TeamAgent — multi-agent orchestration
│   ├── memory.py           # TaskStore (in-memory task persistence)
│   ├── discipline.py       # Sisyphus orchestrator + discipline agents
│   ├── ultrawork.py        # UltraWorkEngine
│   ├── intent_gate.py      # IntentGate — true intent analyzer
│   ├── ralph_loop.py       # RalphLoop — zero-todo enforcer
│   ├── background.py       # BackgroundAgentManager
│   └── todo_enforcer.py    # TodoEnforcer
├── features/               # 50+ feature modules (one file per feature)
├── billing/
│   ├── stripe_billing.py
│   └── toyyibpay_billing.py
├── services/
│   └── proxy.py            # Suite microservice proxy
├── static/                 # Frontend assets
├── Dockerfile
└── docker-compose.yml
```

---

Built by **Abdul Quyyam** · MIT License

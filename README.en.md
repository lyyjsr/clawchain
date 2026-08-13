# ClawChain

[简体中文](README.md) · [中文详细版](README.zh-CN.md)

---

**ClawChain** is a tribute to [OpenClaw](https://github.com/openclaw/openclaw) — a local AI agent engineering project built with LangChain / LangGraph.

**Positioning**: local-first and engineering-oriented, with a Web frontend and an API backend.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    Web["Web frontend<br/>Next.js"] --> API["API backend<br/>FastAPI"]
    API --> Agent["LangGraph Agent"]
    Agent --> Tools["Tools<br/>Files / Web / Memory / Cron"]
    Agent --> Subagents["Sub-agents"]
    Agent --> Context["Context<br/>Memory / Skills"]
```

---

## ✨ UI Showcase

<table align="center">
  <tr align="center">
    <th><p align="center">🧭 Agent Workspace</p></th>
    <th><p align="center">🔀 Collaboration Panel</p></th>
    <th><p align="center">📊 Task Control Deck</p></th>
  </tr>
  <tr>
    <td align="center"><p align="center"><img src="images/screenshot-agent-intro.png" width="280" alt="Agent intro"></p></td>
    <td align="center"><p align="center"><img src="images/screenshot-subagents.png" width="280" alt="Sub-agents"></p></td>
    <td align="center"><p align="center"><img src="images/screenshot-report.png" width="280" alt="Report"></p></td>
  </tr>
  <tr>
    <td align="center">Outcome-driven chat and quick-start tasks</td>
    <td align="center">Inspect agents, progress and results</td>
    <td align="center">Manage tasks, files and runtime state</td>
  </tr>
</table>

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11+ · FastAPI · LangChain / LangGraph |
| Frontend | Next.js · React · TypeScript |
| Storage | Local filesystem (sessions/memory/config) |

---

## Quick Start

> [!WARNING]
> The backend can execute commands, read and write files, and update
> configuration without built-in user authentication. It binds to `127.0.0.1`
> by default; do not expose it directly to the public internet. Read
> [SECURITY.md](SECURITY.md) before any remote deployment.

### 1) One-command dev start (recommended)

```bash
python scripts/dev.py
```

First run: configure via Web UI after startup, or run `cd backend && python cli.py onboard` first.

Common options:

```bash
python scripts/dev.py --skip-install
python scripts/dev.py --backend-only
python scripts/dev.py --frontend-only
```

### 2) Backend only

```bash
cd backend
pip install -r requirements.txt
python cli.py start
```

Optional: use parameters for a non-interactive quick start

```bash
python cli.py start --provider deepseek --api-key "sk-xxx" --model deepseek-chat --doctor
```

### 3) Start frontend

```bash
cd frontend
npm ci
npm run dev
```

Open: <http://localhost:3000>

---

## Core Capabilities

### Agents and Sessions

- Isolated workspaces per agent (config, sessions, memory, skills)
- Session management and slash commands (`/new`, `/compact`, `/status`)
- Sub-agent orchestration (`sessions_spawn` / `subagents`)

### Memory and Scheduling

- Memory writes and retrieval (`MEMORY.md` + `memory/*.md`)
- Heartbeat background checks with silent ACK (`HEARTBEAT_OK`)
- Cron scheduling and reminder delivery

### Tools and Safety

- File, command, web, memory, and session toolchain
- Path and execution constraints through policy/config
- Approval APIs for high-risk operations

### Config and Observability

- Config center (models, tool policies, runtime behavior)
- Event streams and status APIs (SSE + REST)
- Runbook docs (setup, troubleshooting, cleanup)

---

## Documentation

- Docs hub: `docs/index.md`
- Getting started: `docs/start/getting-started.md`
- Configuration: `docs/configuration/index.md`
- Agent architecture: `docs/agents/architecture.md`
- Prompt and memory: `docs/agents/prompt-memory.md`
- API reference: `docs/api/reference.md`

## License

MIT

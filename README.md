# PRGuard

**AI-Powered GitHub Pull Request Review System**

PRGuard is an AI-powered GitHub Pull Request (PR) review system designed to automate code review using specialized AI agents. It analyzes pull request changes, identifies potential security vulnerabilities, detects code quality issues, and provides contextual feedback directly on GitHub.

The project uses **FastAPI, LangGraph, MCP, Celery, Redis, and PostgreSQL with pgvector** to build an asynchronous, multi-agent code review architecture.

> **Project Status:** Foundation setup completed. Core review automation and AI agent modules are under development.

## Key Features

Planned capabilities include:

- **Automated PR Reviews:** Trigger code reviews through GitHub webhooks.
- **Multi-Agent Architecture:** Specialized agents for security, code quality, and contextual analysis.
- **AI-Powered Code Analysis:** Identify potential bugs, vulnerabilities, and maintainability issues.
- **Parallel Agent Execution:** Analyze pull request changes through parallel review workflows.
- **Context-Aware Reviews:** Use relevant codebase context to improve review accuracy.
- **Intelligent Finding Synthesis:** Combine, prioritize, and filter findings before publishing.
- **GitHub Integration:** Publish review comments and summaries directly on pull requests.
- **Asynchronous Processing:** Process review jobs using Celery and Redis.
- **Evaluation and Observability:** Track review quality, performance, and reliability.

## Architecture

The planned processing workflow:

```text
GitHub Pull Request
        |
        v
GitHub Webhook
        |
        v
FastAPI API Gateway
        |
        v
Redis + Celery Task Queue
        |
        v
GitHub Integration Layer
        |
        v
LangGraph Orchestration
        |
        v
     Triage Agent
        |
        v
  Parallel Review Agents
    /       |        \
Security  Quality  Context
 Agent     Agent    Agent
    \       |        /
        v
   Synthesizer Agent
        |
        v
   GitHub Publisher
        |
        v
Review Comments + Summary
```

*Architecture represents the planned system design; components will be implemented incrementally.*

## Technology Stack

| Category | Technology |
|---|---|
| Backend Framework | FastAPI |
| Programming Language | Python 3.12+ |
| AI Orchestration | LangGraph |
| LLM Integration | LangChain |
| Agent Communication | Model Context Protocol (MCP) |
| Background Processing | Celery |
| Message Broker | Redis |
| Database | PostgreSQL |
| Vector Search | pgvector |
| Configuration | Pydantic Settings |
| Containerization | Docker & Docker Compose |
| Dependency Management | uv |
| Testing | Pytest |
| Code Quality | Ruff |

## Project Structure

```text
PRGuard/
│
├── docker/
│   └── postgres/
│       └── init/
│           └── 001-enable-pgvector.sql
│
├── src/
│   └── prguard/
│       ├── __init__.py
│       ├── api/
│       │   ├── __init__.py
│       │   └── main.py
│       │
│       └── core/
│           ├── __init__.py
│           └── config.py
│
├── tests/
│   └── unit/
│       └── test_config.py
│
├── .env.example
├── .gitignore
├── compose.yaml
├── pyproject.toml
├── uv.lock
└── README.md
```

*The structure will expand as additional modules are implemented.*

## Prerequisites

Make sure you have the following installed:

- Python 3.12 or higher
- [uv](https://docs.astral.sh/uv/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Git

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/MWaseem2212/PRGuard.git
cd PRGuard
```

### 2. Install Dependencies

```bash
uv sync --all-groups
```

### 3. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Update the environment variables with your local development configuration.

### 4. Start Infrastructure Services

Start PostgreSQL and Redis using Docker Compose:

```bash
docker compose up -d
```

Check container status:

```bash
docker compose ps
```

Both services should report a healthy status.

### 5. Run the FastAPI Application

```bash
uv run uvicorn prguard.api.main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check API health |

### Health Check

```http
GET /health
```

Example response:

```json
{
  "status": "healthy",
  "service": "PRGuard API"
}
```

### Interactive API Documentation

FastAPI automatically generates interactive API documentation.

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Infrastructure

### PostgreSQL + pgvector

PostgreSQL is used as the primary relational database. The pgvector extension provides vector storage and similarity search capabilities for future context-aware code analysis.

Default local port: `5432`

### Redis

Redis is used as the message broker for asynchronous background processing with Celery.

Default local port: `6379`

### Stop Infrastructure Services

```bash
docker compose down
```

Persistent database and Redis data are stored in Docker volumes.

## Development Guidelines

- Follow modular application architecture.
- Keep configuration and secrets outside source code.
- Use environment variables for application configuration.
- Follow framework-supported patterns and official integrations.
- Write automated tests for completed modules.
- Run Ruff to maintain code quality.
- Develop new modules using dedicated Git feature branches.

## Security

- Never commit `.env` or actual API credentials.
- Use `.env.example` for documenting required environment variables.
- Verify GitHub webhook signatures before processing events.
- Apply least-privilege permissions to GitHub integrations.
- Validate external input before processing.
- Keep AI-generated findings separate from trusted application decisions.

## Project Roadmap

PRGuard is being developed incrementally through the following modules:

1. Project Foundation
2. GitHub Webhook API Gateway
3. GitHub Integration Layer
4. Background Queue and Worker
5. Triage Agent
6. Security Reviewer
7. Quality Reviewer
8. Context Reviewer and Memory (RAG)
9. Finding Synthesizer
10. GitHub Review Publisher
11. LangGraph Orchestration
12. Guardrails and Security
13. Model Router and Cost Control
14. Observability
15. Evaluation Framework
16. CI/CD and Deployment
17. Admin and Configuration
18. Frontend and User Experience
19. Deployment Architecture
20. Real-World Testing and Private Beta

## Current Development Status

**Completed:**
- Project initialization and Python environment.
- FastAPI application foundation.
- Health check endpoint.
- Centralized configuration using Pydantic Settings.
- Docker Compose infrastructure.
- PostgreSQL with pgvector.
- Redis container and health check.

**Upcoming:**
- GitHub webhook integration.
- Celery worker architecture.
- GitHub API integration.
- Multi-agent code review workflows.

## License

This project is currently under active development. License details will be added when finalized.

---

**Built with Python, FastAPI, LangGraph, and MCP.**


## GitHub Integration

PRGuard integrates with GitHub through GitHub App authentication
and the GitHub REST API.

The integration layer supports:

- Secure installation token authentication
- Async GitHub API requests
- Pull Request metadata retrieval
- Changed files and diff retrieval
- Commit information retrieval
- Link-header-based pagination
- Transient error retries
- Rate-limit metadata handling

For setup, architecture, API operations, and verification
instructions, see the
[GitHub Integration Guide](docs/github-integration.md).

## Background Worker

PRGuard uses Celery and Redis to process GitHub Pull Request webhook events asynchronously.

### Start Redis and Worker

```bash
docker compose up -d --build redis worker
```

### View Worker Logs

```bash
docker compose logs -f worker
```

### Stop Worker

```bash
docker compose stop worker
```

See [Background Processing Documentation](docs/background-processing.md) for architecture and processing details.
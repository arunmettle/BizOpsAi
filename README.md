BizOps AI – FastAPI + MCP Backend

Overview

- FastAPI backend exposing SMB analytics + privacy endpoints.
- Minimal MCP-compatible server with tools for weekly summary, unpaid invoices, and task creation.
- SQLAlchemy 2.0 models, Alembic migrations. SQLite by default for local dev; easily switch to Postgres via `DATABASE_URL`.
- Security/privacy: env-based secrets, AES-GCM token encryption, retention purge, delete/export endpoints.

Setup (Local)

- Prereqs: Python 3.11+
- Create venv and install deps:
  - `bash setup_venv.sh`
  - `source .venv/bin/activate`
- Initialize DB (SQLite default):
  - `alembic upgrade head`

Run API

- `bash run.sh` → http://localhost:8000

Run MCP

- `bash run_mcp.sh`

Local Notes

- On Windows with Git Bash, use `bash ./run.sh` and `bash ./run_mcp.sh`.
- The app loads `.env` automatically (dotenv). Keep it out of version control.
- SQLite DB file lives at `./bizops.db` by default.

Local Dev

- Install: python -m pip install -U pip && python -m pip install -e .[dev]
- Migrate: make migrate
- Run API: uvicorn app.main:app --reload
- Run MCP server only: python -m app.mcp.server (serves on :8001)

Environment

- `DATABASE_URL` (default in `.env.example`: `sqlite:///./bizops.db`)
- `ENCRYPTION_KEY` (base64-encoded 32 bytes), `STRIPE/GOOGLE/TRELLO` creds, `APP_BASE_URL`, `OAUTH_REDIRECT_URL`, `RETENTION_DAYS`, `DEMO_MODE`.
- Fails fast on invalid/missing critical vars.

Database Models

- Tenant, User, Connection (encrypted tokens), KpiWeekly, ARAging, Task, AuditEvent.
- Alembic initial migration under app/data/migrations/versions/0001_initial.py

Privacy & Security

- Least privilege: connectors default to read-only scopes.
- Retention: app/data/retention.py purge_old_data().
- Delete-my-data: DELETE /v1/privacy/tenants/{tenant_id}
- Export: GET /v1/privacy/export/{tenant_id} -> ZIP bytes of aggregates + audit.
- CORS minimal, simple leaky-bucket rate-limit, HSTS in prod.

Integrations

- StripeClient (httpx + tenacity) list_payments/list_invoices.
- SheetsClient read-only fetch_sheet.
- TrelloClient create_card guarded by confirm in MCP tool.

Stripe without Connect (API key)

- If you don’t use Stripe Connect/OAuth, set `STRIPE_API_KEY=sk_test_...` in your `.env`.
- The app will use this key for read-only Stripe calls without OAuth linking.
- If both `STRIPE_API_KEY` and a stored Stripe connection exist, the env key is preferred.

Services

- KpiService compute WoW comparison, ReportService narrative.
- ARService aging buckets, TaskService idempotent key, PrivacyService revoke/purge/export.

MCP Server

- Endpoints: GET /mcp/list_tools, POST /mcp/call_tool/{name}
- Tools:
  - summarize_week: input {from,to}, outputs KPI metrics and kpi_card component.
  - unpaid_invoices: input {asOf}, outputs aging table + suggestedEmail and table component.
  - create_task: input {title,due,system,confirm}, soft-confirm flow; writes only when confirm=true.
- Health tool: ping.

FastAPI Endpoints

- GET /v1/health
- OAuth: /v1/auth/{provider}/start, /v1/auth/{provider}/callback
- Privacy: DELETE /v1/privacy/tenants/{tenant_id}, GET /v1/privacy/export/{tenant_id}

Tooling & CI

- Ruff+Black+isort, mypy strict, pytest (+ pytest-asyncio), pre-commit.
- GitHub Actions: lint, typecheck, tests.
- Makefile: `format`, `lint`, `type`, `test`, `migrate`.

Switching to Postgres later

- Set `DATABASE_URL=postgresql+psycopg://user:pass@host:5432/dbname` in `.env`.
- No other code changes required.

Production Deployment

- Requirements:
  - Python 3.11+
  - Postgres (recommended) or managed Postgres
  - A process manager (systemd) and a reverse proxy (Nginx/Caddy)

- Install
  - Create a venv and install:
    - `python -m venv /opt/bizops/venv`
    - `source /opt/bizops/venv/bin/activate`
    - `python -m pip install -U pip`
    - `python -m pip install .`  (omit `[dev]` in production)

- Configure
  - Set environment (via `/etc/bizops.env` or systemd `Environment=`):
    - `DATABASE_URL=postgresql+psycopg://user:pass@host:5432/dbname`
    - `APP_BASE_URL=https://your-domain`
    - Other secrets from `.env.example` (do not commit secrets)
  - Run migrations:
    - `alembic upgrade head`

- Run
  - With uvicorn directly:
    - `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4`
  - Or with gunicorn + uvicorn workers:
    - `gunicorn -k uvicorn.workers.UvicornWorker -w 4 -b 0.0.0.0:8000 app.main:app`
  - MCP as a separate service (optional):
    - `python -m app.mcp.server` (serves on port 8001 by default)

- Example systemd unit (uvicorn)

```
[Unit]
Description=BizOps AI API
After=network.target

[Service]
User=www-data
WorkingDirectory=/opt/bizops/app
EnvironmentFile=/etc/bizops.env
ExecStart=/opt/bizops/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
Restart=always

[Install]
WantedBy=multi-user.target
```

- Reverse proxy
  - Terminate TLS at Nginx/Caddy and proxy `https://your-domain` → `http://127.0.0.1:8000`.
  - Ensure timeouts allow for longer MCP tool calls if applicable.

Security/Privacy

- No change in posture. Token encryption, retention jobs, delete-my-data endpoints remain.
- Local dev uses SQLite on your machine; ensure `.env` is not committed.

MCP Endpoints & Services

- Where it runs
  - API mode (default): MCP is mounted under the main app → `http://localhost:8000/mcp/...`
  - Standalone MCP: `python -m app.mcp.server` serves on `http://localhost:8001/mcp/...`

- Endpoints
  - `GET /mcp/list_tools`
    - Server: `app/mcp/server.py`
    - Returns tool metadata from `app/mcp/schemas.py`.
  - `POST /mcp/call_tool/summarize_week`
    - Tool: `app/mcp/tools/summarize_week.py`
    - Services: `app/services/report_service.py` → `app/services/kpi_service.py` → DB via `app/data/repository.py`, models in `app/data/models.py`.
  - `POST /mcp/call_tool/unpaid_invoices`
    - Tool: `app/mcp/tools/unpaid_invoices.py`
    - Services: `app/services/ar_service.py` (pure aging calc). Tool provides demo invoices in local mode.
  - `POST /mcp/call_tool/create_task`
    - Tool: `app/mcp/tools/create_task.py`
    - Services/Integrations: `app/services/task_service.py` → `app/integrations/trello_client.py`; reads creds via `app/core/config.py`.
  - Health tool `ping` is inlined in `app/mcp/server.py` and returns `{status: "ok"}`.

- Google Sheets
  - `POST /mcp/call_tool/read_sheet`
    - Tool: `app/mcp/tools/read_sheet.py`
    - Integration: `app/integrations/sheets_client.py` via `make_sheets_client` (uses stored Google OAuth token)
    - Input: `{ spreadsheetId, range?, summarize? }` (range optional; if omitted, reads the first sheet)
    - Output: headers, rowCount, numericSummary, narrative, sampleRows + a table component
    - If not linked: returns `{ needsConnection: true, providers: ["google"] }`
    - Large sheets: returns `tooLarge: true`, includes samples and asks to specify a narrower `range` (e.g., `Sheet1!A1:F500`).

**Google Sheets Setup**
- Create OAuth client in Google Cloud
  - Create a project → configure OAuth consent (add your Google account as a test user if needed).
  - Create OAuth credentials (Web application).
  - Authorized redirect URI: `http://localhost:8000/v1/auth/google/callback`.
  - Enable the Google Sheets API for the project.

- Configure environment
  - Set in `.env`:
    - `GOOGLE_CLIENT_ID=<your_client_id>`
    - `GOOGLE_CLIENT_SECRET=<your_client_secret>`
    - `APP_BASE_URL=http://localhost:8000`
    - `OAUTH_REDIRECT_URL=http://localhost:8000/v1/auth/google/callback`
  - Restart the API (`bash run.sh`) to pick up changes.

- Link Google account (one‑time per tenant)
  - Open in a browser: `http://localhost:8000/v1/auth/google/start`.
  - After consent, you should see: `{ "status": "linked", "provider": "google" }`.

- Trigger MCP read_sheet
  - Spreadsheet ID: found in the URL between `/d/` and `/edit`.
  - cURL example:
    - `curl -X POST http://localhost:8000/mcp/call_tool/read_sheet \`
      `-H "Content-Type: application/json" \`
      `-d '{"tenantId":1,"args":{"spreadsheetId":"<sheet_id>","range":"Sheet1!A1:F","summarize":true}}'`
  - PowerShell example:
    - `$body = '{"tenantId":1,"args":{"spreadsheetId":"<sheet_id>","range":"Sheet1!A1:F","summarize":true}}'`
    - `(Invoke-RestMethod -Method Post -Uri http://localhost:8000/mcp/call_tool/read_sheet -ContentType application/json -Body $body).data.result | ConvertTo-Json -Depth 6`
  - Range is optional. If omitted, the first sheet is read. If the sheet is large, the response includes `tooLarge: true` and guidance to narrow the range (e.g., `Sheet1!A1:F500`).
  - In production, `tenantId` is derived from auth; in local dev pass `tenantId: 1` unless you’ve created more tenants.


ChatGPT Apps SDK Manifest (example)

```yaml
name: BizOps AI
description: SMB KPIs and actions for finance ops
oauth:
  providers:
    - stripe
    - google
mcp:
  endpoint: https://your-domain.example.com/mcp
  tools:
    - name: summarize_week
      inputSchema: { $ref: schemas.summarize_week_input }
      outputSchema: { $ref: schemas.summarize_week_output }
    - name: unpaid_invoices
      inputSchema: { $ref: schemas.unpaid_invoices_input }
      outputSchema: { $ref: schemas.unpaid_invoices_output }
    - name: create_task
      inputSchema: { $ref: schemas.create_task_input }
      outputSchema: { type: object }
capabilities:
  components: true
```

Notes

- If secrets are missing, the app starts but secure operations will raise clear config errors.
- If connectors are not linked, tools return {needsConnection: true, providers: [...] }.
- DEMO_MODE can be used to provide fake KPIs locally.

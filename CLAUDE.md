# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

> ⚠️ **This repository and any fork you create are PUBLIC.** Do not commit credentials, internal hostnames, or private registry URLs. `client/package-lock.json` is gitignored to prevent locally-configured registries from leaking into commits — leave it out of commits.

Factory Inventory Management System — a full-stack demo app (Claude Code workshop) for inventory tracking, order management, demand forecasting, and spending analytics. Vue 3 frontend, FastAPI backend, no database (in-memory JSON-backed mock data).

Each major directory has its own more detailed CLAUDE.md: `client/CLAUDE.md` (Vue 3 Composition API patterns) and `server/CLAUDE.md` (FastAPI patterns). This file covers cross-cutting setup, architecture, and tooling.

## Commands

Install:
```bash
cd server && uv sync      # backend deps (incl. pytest/httpx dev deps)
cd client && npm install  # frontend deps
```

Run dev servers (separate terminals):
```bash
cd server && uv run python main.py   # http://localhost:8002, docs at /docs
cd client && npm run dev             # http://localhost:3000
```

Build frontend for production: `cd client && npm run build` (output: `client/dist/`)

Run backend tests — **must be run from `server/`**, not `tests/`, because `tests/` has no `pyproject.toml` of its own (`uv run pytest` from `tests/` fails with "program not found"); `tests/backend/conftest.py` adds `server/` to `sys.path` and imports `main.app` directly:
```bash
cd server && uv run pytest ../tests/backend -v                                    # all tests
cd server && uv run pytest ../tests/backend/test_inventory.py -v                  # one file
cd server && uv run pytest ../tests/backend/test_inventory.py::TestInventoryEndpoints::test_get_all_inventory -v  # one test
```
There is no frontend test suite or linter currently configured.

## Architecture

**Backend is a single file.** All routes, Pydantic models, and filter helpers (`apply_filters`, `filter_by_month`) live in `server/main.py`. `server/mock_data.py` loads every dataset once at import time from JSON files in `server/data/`; nothing is re-read from disk after startup, so editing a JSON file requires a server restart to take effect.

**Two separate, non-synced purchase-order stores** — a frequent source of confusion when touching the Restocking/Backlog features:
- `server/data/purchase_orders.json` → loaded into `mock_data.purchase_orders`, used only by `GET /api/backlog` to set `has_purchase_order` on backlog items.
- `purchase_orders_store`, a plain Python list defined in `main.py`, which `POST /api/purchase-orders` appends to and `GET /api/purchase-orders` reads from.

Creating a PO through the API does **not** flip `has_purchase_order` on the matching backlog item, and anything created through the API is lost on restart (it's never written back to the JSON file).

**Frontend has no Vuex/Pinia** — shared state is module-level `ref`s in composables, reused as singletons across every component that imports them:
- `useFilters.js` — global filter state (period/warehouse/category/status), consumed by nearly every view via `getCurrentFilters()`.
- `useAuth.js` — mock current user, always authenticated; user display fields are derived from `useI18n`'s current locale.
- `useI18n.js` — en/ja locale switching.

**Data flow**: view → `client/src/api.js` (thin axios wrapper, one function per endpoint, hardcoded `API_BASE_URL`) → FastAPI applies filters over in-memory lists → Pydantic validates/serializes the response → component refs hold raw data → `computed()` properties derive filtered/display data. Routes are registered directly in `client/src/main.js` (no separate router file).

Auth and persistence are mocked throughout: there is no login flow, database, or server-side session — `isAuthenticated` in `useAuth.js` is hardcoded `true`.

## Critical Tool Usage Rules

### Subagents
- **vue-expert**: **MANDATORY** — any time you create or significantly modify a `.vue` file, delegate to this subagent.
- **code-reviewer**: use after writing significant code.
- **Explore**: use for understanding codebase structure or locating patterns.

### Skills
- **backend-api-test** skill: use when writing or modifying tests in `tests/backend/`.

### MCP Tools
- **ALWAYS use GitHub MCP tools** (`mcp__github__*`) for GitHub operations — except local-only branches, use `git checkout -b` instead of `mcp__github__create_branch`.
- **ALWAYS use Playwright MCP tools** (`mcp__playwright__*`) for browser testing, against `http://localhost:3000` (frontend) and `http://localhost:8002` (API).

## Known doc/code inconsistencies

- **Backend port**: `server/main.py` and `client/src/api.js` both use **8002** — trust these. `README.md`, `scripts/start.sh`, `run-dev.bat`, `.claude/commands/start.md`, and `server/CLAUDE.md`'s Quick Reference still say 8001; that's stale.
- `tests/README.md` documents a `test_orders.py` (15 tests) that doesn't currently exist in `tests/backend/`.

## Conventions

- When changing the shape of any `server/data/*.json` file, update the matching Pydantic model in `main.py` in the same change.
- No emojis in UI. Design system colors: slate/gray (`#0f172a`, `#64748b`, `#e2e8f0`); status colors green/blue/yellow/red; charts are hand-rolled SVG (no charting library).
- **Always document non-obvious logic changes with comments** — explain the WHY for complex implementations, workarounds, or unusual patterns. The code shows WHAT it does; comments explain WHY.

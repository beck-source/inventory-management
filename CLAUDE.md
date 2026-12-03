# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Factory Inventory Management System Demo with GitHub integration - Full-stack application with Vue 3 frontend, Python FastAPI backend, and in-memory mock data (no database). Built as a Claude Code workshop demo.

> ⚠️ **This repository and any fork you create are PUBLIC.** Do not commit credentials, internal hostnames, or private registry URLs. `client/.npmrc` pins the public npm registry and `client/package-lock.json` is gitignored to prevent locally-configured registries from leaking into commits — leave both in place.

## Critical Tool Usage Rules

### Subagents
Use the Task tool with these specialized subagents for appropriate tasks:

- **vue-expert**: Use for Vue 3 frontend features, UI components, styling, and client-side functionality
  - Examples: Creating components, fixing reactivity issues, performance optimization, complex state management
  - **MANDATORY RULE: ANY time you need to create or significantly modify a .vue file, you MUST delegate to vue-expert**
- **code-reviewer**: Use after writing significant code to review quality and best practices
- **Explore**: Use for understanding codebase structure, searching for patterns, or answering questions about how components work
- **general-purpose**: Use for complex multi-step tasks or when other agents don't fit

### Skills
- **backend-api-test** skill: Use when writing or modifying tests in `tests/backend` directory with pytest and FastAPI TestClient

### MCP Tools
- **ALWAYS use GitHub MCP tools** (`mcp__github__*`) for ALL GitHub operations
  - Exception: Local branches only - use `git checkout -b` instead of `mcp__github__create_branch`
- **ALWAYS use Playwright MCP tools** (`mcp__playwright__*`) for browser testing
  - Test against: `http://localhost:3000` (frontend), `http://localhost:8001` (API)

## Stack
- **Frontend**: Vue 3 + Composition API + Vue Router + Vite 8 (port 3000). Node `^20.19.0 || >=22.12.0`
- **Backend**: Python 3.11+ FastAPI (port 8001), managed with `uv`
- **Data**: JSON files in `server/data/` loaded via `server/mock_data.py`

## Commands

```bash
# Backend (from server/)
uv sync                      # install deps (incl. pytest dev deps)
uv run python main.py        # http://localhost:8001, docs at /docs

# Frontend (from client/)
npm install && npm run dev   # http://localhost:3000
npm run build                # output: client/dist/

# Tests (from tests/) — tests/ has no pyproject, so point uv at the server project
uv run --project ../server pytest
uv run --project ../server pytest backend/test_inventory.py::TestInventoryEndpoints::test_get_all_inventory
```

- `scripts/start.sh` / `scripts/stop.sh` start/stop both servers but are macOS/Linux only. On Windows, run each server manually.
- There is no frontend test suite, linter, or type checker configured.
- `/start` and `/stop` slash commands exist in `.claude/commands/`.

## Architecture

**Backend** is a single file: `server/main.py` holds the Pydantic models, the routes, and two filter helpers:
- `apply_filters()` handles warehouse, category, and status. A value of `'all'` or empty skips that filter. Category and status are compared case-insensitively; warehouse is matched exactly.
- `filter_by_month()` matches `order_date` against either `YYYY-MM` or `Q1-2025`..`Q4-2025`. Quarters are hardcoded in `QUARTER_MAP`, so they only cover 2025.

`mock_data.py` loads every JSON file once at import time. Changes made at runtime don't persist; restart the server to reload edited JSON. `server/generate_data.py` regenerates the data files.

**Frontend**:
- `client/src/main.js` defines the routes: `/`, `/inventory`, `/orders`, `/demand`, `/restocking`, `/spending`, `/reports`.
- `views/Backlog.vue` exists but has no route; backlog data appears on the Dashboard through `BacklogDetailModal`.
- Composables in `client/src/composables/` are module-level singletons: state is declared outside the exported function, so every component shares it.
  - `useFilters` holds the 4 global filters. The "Location" filter maps to the `warehouse` API param.
  - `useI18n` handles en/ja translations from `client/src/locales/` and stores the chosen locale in `localStorage` under `app-locale`. Product names are translated too (for example, `translateProductName`). Add new UI strings to **both** `en.js` and `ja.js`.
  - `useAuth` handles the mock user and profile.
- `client/src/utils/currency.js` handles USD/JPY formatting and conversion; use it instead of raw `toLocaleString` for money.
- All HTTP calls go through `client/src/api.js`, which hardcodes `http://localhost:8001/api`. CORS is `*`.

**Data flow**: Vue filters → `api.js` query params → FastAPI → in-memory filtering → Pydantic validation → computed properties in views.
**Reactivity**: raw data in refs (`allOrders`, `inventoryItems`), derived data in computed properties.

**Known frontend/backend mismatch**: `api.js` calls `/api/tasks` (GET/POST/DELETE/PATCH) and `/api/purchase-orders` (POST, and GET by backlog item ID), but `main.py` defines none of these. `CreatePurchaseOrderRequest` and the `purchase_orders` data are loaded but not exposed. Add the backend routes before relying on these calls.

## API Endpoints
- `GET /api/inventory` - Filters: warehouse, category. `GET /api/inventory/{item_id}`
- `GET /api/orders` - Filters: warehouse, category, status, month. `GET /api/orders/{order_id}`
- `GET /api/dashboard/summary` - All filters
- `GET /api/demand`, `/api/backlog` - No filters
- `GET /api/spending/{summary,monthly,categories,transactions}` - No filters
- `GET /api/reports/quarterly`, `/api/reports/monthly-trends` - No filters
- `GET /api/restocking/recommendations?budget=` - Ranks growing forecast items by % growth and fills each demand gap until the budget runs out. Uses `unit_cost` and `lead_time_days` from `demand_forecasts.json`.
- `POST /api/restocking/orders`, `GET /api/restocking/orders` - Submitted restocking orders, stored in memory (lost on restart). Prices come from the server, not the client; order lead time = slowest item's lead time.

## Code Conventions
- Always document non-obvious logic changes with comments.

## Common Issues
1. Use unique keys in v-for (not `index`) - use `sku`, `month`, etc.
2. Validate dates before `.getMonth()` calls
3. Update Pydantic models when changing JSON data structure
4. Inventory filters don't support month (no time dimension)
5. Revenue goals: $800K/month single, $9.6M YTD all months

## File Locations
- Views: `client/src/views/*.vue`; modals and shared UI: `client/src/components/`
- API Client: `client/src/api.js`
- Backend: `server/main.py`, `server/mock_data.py`
- Data: `server/data/*.json`
- Global styles: `client/src/App.vue`
- More detailed per-area guidance: `client/CLAUDE.md`, `server/CLAUDE.md`

## Design System
- Colors: Slate/gray (#0f172a, #64748b, #e2e8f0)
- Status: green/blue/yellow/red
- Charts: Custom SVG, CSS Grid for layouts
- No emojis in UI

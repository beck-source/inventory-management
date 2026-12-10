# Implementation: CSV export on the Inventory page

**Mode**: default | **Date**: 2026-12-10 | **Status**: Complete

## 1. Changes (5 files)
**Created**: `client/src/utils/csv.js` - `toCsv(rows, columns)` (RFC 4180 quoting, CSV-injection guard, raw numbers) and `downloadCsv(filename, text)` (Blob download with UTF-8 BOM)
**Modified**: `client/src/views/Inventory.vue` - "Export CSV" button in the card header; exports `filteredItems` (respects filters + search), disabled when empty; scoped `.export-btn` styles
**Modified**: `client/src/locales/en.js`, `client/src/locales/ja.js` - `inventory.exportCsv`, `inventory.exportCsvTitle`

## 2. Quality (Tests: manual + scripted | Security: CSV injection handled | Docs: inline)
**Tests**: no frontend test runner in the repo. `toCsv` checked with 5 assertions (quotes/commas, formula prefix, newlines, null/NaN, Japanese). E2E via Playwright: button renders, disabled on empty search, download `inventory-YYYY-MM-DD.csv` = header + 32 rows with BOM, Japanese label switches.
**Security**: cells starting with `= + - @ \t \r` are prefixed with `'` so spreadsheets don't execute them.
**Not verified**: export with a warehouse/category filter applied; opening the file in Excel.

## 3. Decisions
**Money as raw USD**: Unit Cost / Total Value exported as numbers with "(USD)" headers | Why: the table shows the yen symbol without converting amounts; the CSV shouldn't copy that bug | Alt: export the display strings
**Export what is shown**: `filteredItems`, not the full dataset | Why: matches what the user sees | Alt: separate "export all"
**Client-side generation**: no backend endpoint | Why: data is already loaded and small (32 items)

## 4. Handoff
**Run**: `/epcc-commit` when ready
**Blockers**: None
**TODOs**: Inventory.vue diff includes prettier reformatting from the new format-on-edit hook (see commit notes). Pre-existing console 404 on `GET /api/tasks`.

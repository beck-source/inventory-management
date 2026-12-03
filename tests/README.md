# API Tests

Comprehensive test suite for the Factory Inventory Management System backend APIs.

## Test Structure

```
tests/
├── pytest.ini          # Pytest configuration
├── backend/            # Backend API tests
│   ├── conftest.py     # Test fixtures and configuration
│   ├── test_inventory.py      # Inventory endpoint tests (10 tests)
│   ├── test_dashboard.py      # Dashboard endpoint tests (13 tests)
│   ├── test_misc_endpoints.py # Demand, backlog, spending, root tests (17 tests)
│   └── test_restocking.py     # Restocking recommendation and order tests (19 tests)
└── README.md           # This file
```

## Running Tests

`tests/` has no Python project of its own, so each command uses `--project ../server` to run pytest in the server's environment (install it first with `uv sync` in `server/`).

### Run all tests
```bash
cd tests
uv run --project ../server pytest -v
```

### Run specific test file
```bash
cd tests
uv run --project ../server pytest backend/test_inventory.py -v
```

### Run specific test class
```bash
cd tests
uv run --project ../server pytest backend/test_inventory.py::TestInventoryEndpoints -v
```

### Run specific test
```bash
cd tests
uv run --project ../server pytest backend/test_inventory.py::TestInventoryEndpoints::test_get_all_inventory -v
```

### Run with coverage (requires pytest-cov)
```bash
cd tests
uv run --project ../server pytest --cov=../server --cov-report=html
```

## Test Coverage

**Total: 59 tests** covering all API endpoints:

### Inventory Endpoints (10 tests)
- ✓ Get all inventory items
- ✓ Filter by warehouse
- ✓ Filter by category (including Power Supplies)
- ✓ Filter by multiple criteria
- ✓ Get specific item by ID
- ✓ Handle non-existent items (404)
- ✓ Validate field structure
- ✓ Validate data types

### Dashboard Endpoints (13 tests)
- ✓ Get dashboard summary
- ✓ Validate data types and non-negative values
- ✓ Filter by warehouse, category, status, month
- ✓ Multiple filter combinations
- ✓ Validate calculation accuracy:
  - Pending orders calculation
  - Low stock items calculation
  - Total inventory value calculation

### Miscellaneous Endpoints (17 tests)
- **Demand Forecasts (5 tests)**
  - ✓ Get demand forecasts
  - ✓ Validate trend values
  - ✓ Validate non-negative values
  - ✓ Stable-demand items have small changes
  - ✓ Newly added demand items are present

- **Backlog Items (4 tests)**
  - ✓ Get backlog items
  - ✓ Validate priority values
  - ✓ Validate quantity logic
  - ✓ Validate days delayed

- **Spending Data (6 tests)**
  - ✓ Get spending summary
  - ✓ Get monthly spending
  - ✓ Monthly spending includes all cost categories
  - ✓ Monthly spending varies across months
  - ✓ Get category spending
  - ✓ Get recent transactions

- **Root Endpoint (2 tests)**
  - ✓ API info endpoint
  - ✓ Validate response structure

### Restocking Endpoints (19 tests)
- **Recommendations (10 tests)**
  - ✓ Response structure
  - ✓ Total never exceeds budget
  - ✓ Line totals and total cost calculations
  - ✓ Prices and lead times match forecast data
  - ✓ Flat or decreasing items excluded
  - ✓ Quantity never exceeds demand gap
  - ✓ Large budget fills every gap
  - ✓ Highest-growth item ranked first
  - ✓ Zero budget returns no items
  - ✓ Budget required and non-negative (422)

- **Orders (9 tests)**
  - ✓ Empty list initially
  - ✓ Create order with server-side pricing
  - ✓ Lead time is slowest item, sets expected delivery
  - ✓ Orders listed newest first
  - ✓ Client-supplied prices ignored
  - ✓ Over-budget, unknown SKU, duplicate SKU rejected (400)
  - ✓ Empty order and zero quantity rejected (422)

## Test Features

- **FastAPI TestClient**: Uses FastAPI's built-in test client for fast, isolated testing
- **Fixtures**: Reusable test fixtures in `conftest.py`
- **Comprehensive Validation**: Tests data structure, types, calculations, and business logic
- **Filter Testing**: Validates all filter combinations and edge cases
- **Error Handling**: Tests 404 responses and edge cases
- **New Features**: Includes tests for Power Supplies category

## Dependencies

Tests require the following packages (installed by running `uv sync` in `server/`):
- pytest >= 8.0.0
- pytest-asyncio >= 0.23.0
- httpx >= 0.27.0
- pytest-cov >= 4.1.0 (optional, for coverage reports)

## Adding New Tests

1. Create test file in `tests/backend/` following naming convention `test_*.py`
2. Import `client` fixture from conftest.py
3. Create test class (optional but recommended for organization)
4. Write test functions starting with `test_`
5. Run tests to verify

Example:
```python
class TestNewEndpoint:
    def test_new_feature(self, client):
        response = client.get("/api/new-endpoint")
        assert response.status_code == 200
        data = response.json()
        assert "expected_field" in data
```

## CI/CD Integration

To integrate with CI/CD pipelines:

```yaml
# Example GitHub Actions
- name: Run API Tests
  run: |
    cd tests
    uv run --project ../server pytest -v --tb=short
```

## Notes

- All tests use in-memory mock data (no database required)
- Tests are independent and can run in any order
- FastAPI TestClient handles app lifecycle automatically
- The full suite runs in under a second

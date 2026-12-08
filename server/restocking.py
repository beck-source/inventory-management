"""Restocking recommendations and submitted restocking orders."""
import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from mock_data import demand_forecasts

# Created on the first order; gitignored because it holds runtime data
ORDERS_FILE = Path(__file__).parent / "data" / "restocking_orders.json"
# The slider maximum is rounded up to a multiple of this
MAX_BUDGET_ROUNDING = 500
# Upper bound so that converting a huge budget to cents cannot overflow
BUDGET_LIMIT = 1_000_000_000

router = APIRouter(prefix="/api/restocking", tags=["restocking"])


class RestockLine(BaseModel):
    item_sku: str
    item_name: str
    quantity: int
    unit_cost: float
    line_cost: float
    lead_time_days: int


class Recommendation(BaseModel):
    items: List[RestockLine]
    total_cost: float
    max_budget: int


class RestockOrderRequest(BaseModel):
    budget: float = Field(ge=0, le=BUDGET_LIMIT, allow_inf_nan=False)


class RestockOrder(BaseModel):
    id: str
    order_number: str
    status: str
    items: List[RestockLine]
    total_cost: float
    order_date: str
    lead_time_days: int
    expected_delivery: str


def _gap(forecast: dict) -> int:
    return forecast["forecasted_demand"] - forecast["current_demand"]


def _cents(amount: float) -> int:
    return round(amount * 100)


def recommend(forecasts: list, budget: float) -> list:
    """Spend the budget on demand gaps, fastest relative growth first."""
    growing = sorted(
        (f for f in forecasts if _gap(f) > 0),
        # A zero current demand would divide by zero; treat it as one unit
        key=lambda f: _gap(f) / max(f["current_demand"], 1),
        reverse=True,
    )

    # Whole cents avoid float drift rejecting a line that exactly fits the budget
    remaining = _cents(budget)
    lines = []
    for forecast in growing:
        price = _cents(forecast["unit_cost"])
        # Partial fill: buy what fits, then let cheaper items use the rest
        quantity = min(_gap(forecast), remaining // price)
        if quantity <= 0:
            continue
        remaining -= quantity * price
        lines.append({
            "item_sku": forecast["item_sku"],
            "item_name": forecast["item_name"],
            "quantity": quantity,
            "unit_cost": forecast["unit_cost"],
            "line_cost": quantity * price / 100,
            "lead_time_days": forecast["lead_time_days"],
        })
    return lines


def _total(lines: list) -> float:
    return sum(_cents(line["line_cost"]) for line in lines) / 100


def _max_budget(forecasts: list) -> int:
    """Cost of closing every gap, rounded up for the slider."""
    full_cost = sum(max(_gap(f), 0) * f["unit_cost"] for f in forecasts)
    return math.ceil(full_cost / MAX_BUDGET_ROUNDING) * MAX_BUDGET_ROUNDING


def load_orders() -> list:
    if not ORDERS_FILE.exists():
        return []
    return json.loads(ORDERS_FILE.read_text())


def save_orders(orders: list) -> None:
    ORDERS_FILE.write_text(json.dumps(orders, indent=2))


@router.get("/recommendations", response_model=Recommendation)
def get_recommendations(budget: float = Query(ge=0, le=BUDGET_LIMIT, allow_inf_nan=False)):
    lines = recommend(demand_forecasts, budget)
    return {"items": lines, "total_cost": _total(lines), "max_budget": _max_budget(demand_forecasts)}


@router.get("/orders", response_model=List[RestockOrder])
def get_restock_orders():
    """Submitted restocking orders, newest first."""
    return list(reversed(load_orders()))


@router.post("/orders", response_model=RestockOrder, status_code=201)
def create_restock_order(request: RestockOrderRequest):
    # Lines are recomputed here so a client can never set quantities or prices
    lines = recommend(demand_forecasts, request.budget)
    if not lines:
        raise HTTPException(status_code=400, detail="Budget is too low to order any item")

    orders = load_orders()
    number = len(orders) + 1
    now = datetime.now().replace(microsecond=0)
    # The order is complete only when its slowest line arrives
    lead_time = max(line["lead_time_days"] for line in lines)
    order = {
        "id": str(number),
        "order_number": f"RST-{number:04d}",
        "status": "Submitted",
        "items": lines,
        "total_cost": _total(lines),
        "order_date": now.isoformat(),
        "lead_time_days": lead_time,
        "expected_delivery": (now + timedelta(days=lead_time)).isoformat(),
    }
    save_orders(orders + [order])
    return order

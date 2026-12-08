from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from pydantic import BaseModel
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    unit_cost: Optional[float] = None
    quantity_on_hand: Optional[int] = None
    lead_time_days: Optional[int] = None

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po["backlog_item_id"] == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

def months_in_scope(month: Optional[str]) -> List[str]:
    """Months (YYYY-MM) covered by a month/quarter filter; every month of 2025 when unfiltered."""
    if month and month != 'all':
        if month in QUARTER_MAP:
            return QUARTER_MAP[month]
        return [month]
    return [m for months in QUARTER_MAP.values() for m in months]

def filter_orders_for_reports(
    warehouse: Optional[str],
    category: Optional[str],
    status: Optional[str],
    month: Optional[str]
) -> list:
    """Apply the global filter bar filters to orders (same semantics as /api/orders)"""
    filtered = apply_filters(orders, warehouse, category, status)
    return filter_by_month(filtered, month)

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports with optional filtering"""
    scope = set(months_in_scope(month))
    quarters = {
        quarter: {
            'quarter': quarter,
            'total_orders': 0,
            'total_revenue': 0.0,
            'delivered_orders': 0,
            'avg_order_value': 0.0,
            'fulfillment_rate': 0.0
        }
        for quarter, quarter_months in QUARTER_MAP.items()
        if scope.intersection(quarter_months)
    }
    quarter_by_month = {m: q for q, months in QUARTER_MAP.items() for m in months}

    for order in filter_orders_for_reports(warehouse, category, status, month):
        quarter = quarter_by_month.get(order.get('order_date', '')[:7])
        if quarter not in quarters:
            continue

        data = quarters[quarter]
        data['total_orders'] += 1
        data['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            data['delivered_orders'] += 1

    # Calculate averages and fulfillment rate
    for data in quarters.values():
        data['total_revenue'] = round(data['total_revenue'], 2)
        if data['total_orders'] > 0:
            data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
            data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)

    return sorted(quarters.values(), key=lambda x: x['quarter'])

@app.get("/api/reports/monthly-trends")
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends with optional filtering (months without orders are included with zeros)"""
    months = {
        m: {'month': m, 'order_count': 0, 'revenue': 0.0, 'delivered_count': 0}
        for m in months_in_scope(month)
    }

    for order in filter_orders_for_reports(warehouse, category, status, month):
        data = months.get(order.get('order_date', '')[:7])
        if data is None:
            continue

        data['order_count'] += 1
        data['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            data['delivered_count'] += 1

    for data in months.values():
        data['revenue'] = round(data['revenue'], 2)

    return sorted(months.values(), key=lambda x: x['month'])

# Restocking
class RestockRecommendation(BaseModel):
    item_sku: str
    item_name: str
    trend: str
    forecasted_demand: int
    quantity_on_hand: int
    shortfall: int
    quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int

class RestockRecommendations(BaseModel):
    budget: float
    total_cost: float
    remaining_budget: float
    items: List[RestockRecommendation]

class RestockOrderLine(BaseModel):
    sku: str
    quantity: int

class CreateRestockOrderRequest(BaseModel):
    budget: float
    items: List[RestockOrderLine]

class RestockOrderItem(BaseModel):
    sku: str
    name: str
    quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int

class RestockOrder(BaseModel):
    id: str
    order_number: str
    items: List[RestockOrderItem]
    total_value: float
    budget: float
    status: str
    submitted_date: str
    lead_time_days: int
    expected_delivery: str

# Submitted restocking orders live in memory only (reset on restart)
restock_orders: List[dict] = []

def _forecasts_with_pricing() -> list:
    """Forecast entries that carry the cost/stock/lead-time data needed to restock."""
    return [f for f in demand_forecasts
            if f.get("unit_cost") is not None
            and f.get("quantity_on_hand") is not None
            and f.get("lead_time_days") is not None]

@app.get("/api/restocking/recommendations", response_model=RestockRecommendations)
def get_restock_recommendations(budget: float = 0):
    """Recommend restock quantities from the demand forecast, largest shortfall first, within budget"""
    if budget < 0:
        raise HTTPException(status_code=400, detail="Budget must not be negative")

    candidates = []
    for f in _forecasts_with_pricing():
        shortfall = f["forecasted_demand"] - f["quantity_on_hand"]
        if shortfall > 0:
            candidates.append((shortfall, f))
    candidates.sort(key=lambda c: c[0], reverse=True)

    remaining = budget
    items = []
    for shortfall, f in candidates:
        # Buy as much of the shortfall as the remaining budget allows. A partially
        # affordable item is trimmed, and cheaper items further down can still fit.
        quantity = min(shortfall, int(remaining // f["unit_cost"]))
        if quantity <= 0:
            continue
        line_total = round(quantity * f["unit_cost"], 2)
        remaining -= line_total
        items.append({
            "item_sku": f["item_sku"],
            "item_name": f["item_name"],
            "trend": f["trend"],
            "forecasted_demand": f["forecasted_demand"],
            "quantity_on_hand": f["quantity_on_hand"],
            "shortfall": shortfall,
            "quantity": quantity,
            "unit_cost": f["unit_cost"],
            "line_total": line_total,
            "lead_time_days": f["lead_time_days"],
        })

    total_cost = round(sum(i["line_total"] for i in items), 2)
    return {
        "budget": budget,
        "total_cost": total_cost,
        "remaining_budget": round(budget - total_cost, 2),
        "items": items,
    }

@app.get("/api/restocking/orders", response_model=List[RestockOrder])
def get_restock_orders():
    """Get submitted restocking orders, newest first"""
    return list(reversed(restock_orders))

@app.post("/api/restocking/orders", response_model=RestockOrder, status_code=201)
def create_restock_order(request: CreateRestockOrderRequest):
    """Submit a restocking order. Prices and lead times come from server data, not the client."""
    if not request.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    pricing = {f["item_sku"]: f for f in _forecasts_with_pricing()}
    lines = []
    for line in request.items:
        forecast = pricing.get(line.sku)
        if forecast is None:
            raise HTTPException(status_code=400, detail=f"Unknown SKU {line.sku}")
        if line.quantity <= 0:
            raise HTTPException(status_code=400, detail=f"Quantity for {line.sku} must be positive")
        lines.append({
            "sku": line.sku,
            "name": forecast["item_name"],
            "quantity": line.quantity,
            "unit_cost": forecast["unit_cost"],
            "line_total": round(line.quantity * forecast["unit_cost"], 2),
            "lead_time_days": forecast["lead_time_days"],
        })

    total_value = round(sum(l["line_total"] for l in lines), 2)
    if total_value > request.budget:
        raise HTTPException(status_code=400, detail="Order total exceeds the budget")

    # The order arrives when its slowest item does
    lead_time_days = max(l["lead_time_days"] for l in lines)
    now = datetime.now()
    order = {
        "id": str(len(restock_orders) + 1),
        "order_number": f"RST-{now.year}-{len(restock_orders) + 1:04d}",
        "items": lines,
        "total_value": total_value,
        "budget": request.budget,
        "status": "Submitted",
        "submitted_date": now.isoformat(timespec="seconds"),
        "lead_time_days": lead_time_days,
        "expected_delivery": (now + timedelta(days=lead_time_days)).date().isoformat(),
    }
    restock_orders.append(order)
    return order

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

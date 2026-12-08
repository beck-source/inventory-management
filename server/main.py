from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import datetime, timedelta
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
    # Restocking fields are Optional so older data without them still validates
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

class RestockingRecommendation(BaseModel):
    sku: str
    name: str
    trend: str
    shortfall: int
    recommended_quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int

class RestockingRecommendationsResponse(BaseModel):
    budget: float
    total_cost: float
    remaining_budget: float
    # Cost of covering every shortfall; the UI uses it as the slider maximum
    full_restock_cost: float
    items: List[RestockingRecommendation]

class RestockingOrderLine(BaseModel):
    sku: str
    quantity: int

class CreateRestockingOrderRequest(BaseModel):
    items: List[RestockingOrderLine]

class RestockingOrderItem(BaseModel):
    sku: str
    name: str
    quantity: int
    unit_price: float
    lead_time_days: int

class RestockingOrder(BaseModel):
    id: str
    order_number: str
    status: str
    order_date: str
    lead_time_days: int
    expected_delivery: str
    total_value: float
    items: List[RestockingOrderItem]

# Trend priority for restocking: rising demand is served first
TREND_PRIORITY = {'increasing': 0, 'stable': 1, 'decreasing': 2}

# Orders submitted from the Restocking tab; in memory only, lost on restart
submitted_orders: List[dict] = []

def compute_shortfall(forecast: dict) -> int:
    """Units still missing to meet forecasted demand (0 when stock already covers it)"""
    return max(0, forecast["forecasted_demand"] - (forecast.get("quantity_on_hand") or 0))

def restockable_forecasts() -> list:
    """Forecasts that carry cost data and have a positive shortfall"""
    return [f for f in demand_forecasts
            if f.get("unit_cost") is not None and compute_shortfall(f) > 0]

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

@app.get("/api/restocking/recommendations", response_model=RestockingRecommendationsResponse)
def get_restocking_recommendations(budget: float = 0):
    """Recommend items to restock within a budget, rising-demand items first"""
    if budget < 0:
        raise HTTPException(status_code=400, detail="Budget must be non-negative")

    candidates = restockable_forecasts()
    full_restock_cost = sum(compute_shortfall(f) * f["unit_cost"] for f in candidates)

    # Greedy fill: trend first, then the largest shortfall. An item that cannot be
    # afforded in full is bought partially; one that cannot afford a single unit is
    # skipped so cheaper items further down the list can still use the remainder.
    candidates.sort(key=lambda f: (TREND_PRIORITY.get(f["trend"], 3), -compute_shortfall(f)))

    remaining = budget
    items = []
    for f in candidates:
        shortfall = compute_shortfall(f)
        quantity = min(shortfall, int(remaining // f["unit_cost"]))
        if quantity <= 0:
            continue
        line_total = round(quantity * f["unit_cost"], 2)
        remaining = round(remaining - line_total, 2)
        items.append({
            "sku": f["item_sku"],
            "name": f["item_name"],
            "trend": f["trend"],
            "shortfall": shortfall,
            "recommended_quantity": quantity,
            "unit_cost": f["unit_cost"],
            "line_total": line_total,
            "lead_time_days": f["lead_time_days"],
        })

    return {
        "budget": budget,
        "total_cost": round(budget - remaining, 2),
        "remaining_budget": remaining,
        "full_restock_cost": round(full_restock_cost, 2),
        "items": items,
    }

@app.post("/api/restocking/orders", response_model=RestockingOrder, status_code=201)
def create_restocking_order(request: CreateRestockingOrderRequest):
    """Submit a restocking order; prices and lead times come from the server catalog, not the client"""
    if not request.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    catalog = {f["item_sku"]: f for f in demand_forecasts if f.get("unit_cost") is not None}
    lines = []
    for line in request.items:
        forecast = catalog.get(line.sku)
        if forecast is None:
            raise HTTPException(status_code=400, detail=f"Unknown SKU: {line.sku}")
        if line.quantity <= 0:
            raise HTTPException(status_code=400, detail=f"Quantity must be positive for {line.sku}")
        lines.append({
            "sku": line.sku,
            "name": forecast["item_name"],
            "quantity": line.quantity,
            "unit_price": forecast["unit_cost"],
            "lead_time_days": forecast["lead_time_days"],
        })

    # The order arrives when its slowest item does
    lead_time_days = max(line["lead_time_days"] for line in lines)
    now = datetime.now()
    order = {
        "id": f"RST-{len(submitted_orders) + 1}",
        "order_number": f"RST-{now.year}-{len(submitted_orders) + 1:04d}",
        "status": "Submitted",
        "order_date": now.isoformat(timespec="seconds"),
        "lead_time_days": lead_time_days,
        "expected_delivery": (now + timedelta(days=lead_time_days)).isoformat(timespec="seconds"),
        "total_value": round(sum(l["quantity"] * l["unit_price"] for l in lines), 2),
        "items": lines,
    }
    submitted_orders.append(order)
    return order

@app.get("/api/restocking/orders", response_model=List[RestockingOrder])
def get_restocking_orders():
    """Get submitted restocking orders, newest first"""
    return list(reversed(submitted_orders))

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

def quarter_of(order_date: str) -> Optional[str]:
    """Return the quarter key (e.g. 'Q1-2025') an order date falls in, or None if outside QUARTER_MAP"""
    return next((q for q, months in QUARTER_MAP.items() if any(m in order_date for m in months)), None)

def filtered_orders_for_reports(warehouse: Optional[str], category: Optional[str],
                                status: Optional[str], month: Optional[str]) -> list:
    """Orders narrowed by the same global filters the other pages use"""
    return filter_by_month(apply_filters(orders, warehouse, category, status), month)

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports, honouring the global filters"""
    quarters = {}

    for order in filtered_orders_for_reports(warehouse, category, status, month):
        quarter = quarter_of(order.get('order_date', ''))
        if quarter is None:
            continue

        if quarter not in quarters:
            quarters[quarter] = {
                'quarter': quarter,
                'total_orders': 0,
                'total_revenue': 0,
                'delivered_orders': 0,
                'avg_order_value': 0,
                'fulfillment_rate': 0
            }

        quarters[quarter]['total_orders'] += 1
        quarters[quarter]['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            quarters[quarter]['delivered_orders'] += 1

    # Only quarters with at least one order exist here, so the divisions are safe
    result = []
    for data in quarters.values():
        data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
        data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends, honouring the global filters"""
    months = {}

    for order in filtered_orders_for_reports(warehouse, category, status, month):
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD)
        order_month = order_date[:7]  # Gets YYYY-MM

        if order_month not in months:
            months[order_month] = {
                'month': order_month,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[order_month]['order_count'] += 1
        months[order_month]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[order_month]['delivered_count'] += 1

    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

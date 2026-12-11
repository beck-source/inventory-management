import math
import threading
from datetime import date, timedelta
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from pydantic import BaseModel, Field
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

class QuarterlyReport(BaseModel):
    quarter: str
    total_orders: int
    total_revenue: float
    delivered_orders: int
    avg_order_value: float
    fulfillment_rate: float

class MonthlyTrend(BaseModel):
    month: str
    order_count: int
    revenue: float
    delivered_count: int

def get_filtered_report_orders(warehouse: Optional[str], category: Optional[str],
                               status: Optional[str], month: Optional[str]) -> list:
    """Orders narrowed by the same global filters the /api/orders endpoint accepts"""
    filtered = apply_filters(orders, warehouse, category, status)
    return filter_by_month(filtered, month)

@app.get("/api/reports/quarterly", response_model=List[QuarterlyReport])
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports with optional filtering"""
    # Reverse QUARTER_MAP once so each order's YYYY-MM resolves to its quarter directly
    month_to_quarter = {m: q for q, months in QUARTER_MAP.items() for m in months}
    quarters = {}

    for order in get_filtered_report_orders(warehouse, category, status, month):
        quarter = month_to_quarter.get(order.get('order_date', '')[:7])
        if not quarter:
            continue

        data = quarters.setdefault(quarter, {
            'quarter': quarter,
            'total_orders': 0,
            'total_revenue': 0.0,
            'delivered_orders': 0
        })
        data['total_orders'] += 1
        data['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            data['delivered_orders'] += 1

    # Every quarter in the dict has at least one order, so the divisions are safe
    result = []
    for data in quarters.values():
        data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
        data['fulfillment_rate'] = round(data['delivered_orders'] / data['total_orders'] * 100, 1)
        # Round after the average so summing many floats doesn't leak noise like .089999996 to the UI
        data['total_revenue'] = round(data['total_revenue'], 2)
        result.append(data)

    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends", response_model=List[MonthlyTrend])
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends with optional filtering"""
    months = {}

    for order in get_filtered_report_orders(warehouse, category, status, month):
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Order dates are YYYY-MM-DD; the first 7 characters are the month
        order_month = order_date[:7]
        data = months.setdefault(order_month, {
            'month': order_month,
            'order_count': 0,
            'revenue': 0.0,
            'delivered_count': 0
        })
        data['order_count'] += 1
        data['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            data['delivered_count'] += 1

    result = sorted(months.values(), key=lambda x: x['month'])
    for data in result:
        data['revenue'] = round(data['revenue'], 2)
    return result

# Restocking

# Supplier lead time in days per inventory category (no lead-time data exists in the JSON files)
CATEGORY_LEAD_TIME_DAYS = {
    'Power Supplies': 7,
    'Sensors': 10,
    'Controllers': 12,
    'Circuit Boards': 14,
    'Actuators': 21
}
DEFAULT_LEAD_TIME_DAYS = 7

# Submitted restocking orders, kept in memory like the rest of the mock data (reset on restart)
restock_orders: list = []
# Sync endpoints run in a threadpool; the lock keeps order numbering unique under concurrent POSTs
restock_orders_lock = threading.Lock()

class RestockRecommendation(BaseModel):
    sku: str
    name: str
    category: str
    warehouse: str
    trend: str
    quantity_on_hand: int
    reorder_point: int
    forecasted_demand: int
    shortfall: int
    recommended_quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int

class RestockPlan(BaseModel):
    budget: float
    max_budget: float
    total_cost: float
    remaining_budget: float
    items: List[RestockRecommendation]

class RestockLineRequest(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

class RestockOrderRequest(BaseModel):
    budget: float = Field(ge=0, allow_inf_nan=False)
    items: List[RestockLineRequest] = Field(min_length=1)

class RestockOrderItem(BaseModel):
    sku: str
    name: str
    category: str
    warehouse: str
    quantity: int
    unit_cost: float
    line_total: float

class RestockOrder(BaseModel):
    id: str
    order_number: str
    submitted_date: str
    items: List[RestockOrderItem]
    total_value: float
    budget: float
    lead_time_days: int
    expected_delivery: str
    status: str

def get_lead_time_days(category: str) -> int:
    return CATEGORY_LEAD_TIME_DAYS.get(category, DEFAULT_LEAD_TIME_DAYS)

def build_restock_candidates() -> list:
    """Join demand forecasts to inventory by SKU and keep items that need restocking"""
    inventory_by_sku = {item["sku"]: item for item in inventory_items}
    candidates = []
    for forecast in demand_forecasts:
        item = inventory_by_sku.get(forecast["item_sku"])
        if not item:
            continue
        # Restock enough to cover next-period demand and still sit at the reorder point
        # (safety stock) afterwards: forecast + reorder_point - on_hand, floored at 0
        shortfall = forecast["forecasted_demand"] + item["reorder_point"] - item["quantity_on_hand"]
        if shortfall <= 0:
            continue
        candidates.append({
            "sku": item["sku"],
            "name": item["name"],
            "category": item["category"],
            "warehouse": item["warehouse"],
            "trend": forecast["trend"],
            "quantity_on_hand": item["quantity_on_hand"],
            "reorder_point": item["reorder_point"],
            "forecasted_demand": forecast["forecasted_demand"],
            "shortfall": shortfall,
            "unit_cost": item["unit_cost"],
            "lead_time_days": get_lead_time_days(item["category"])
        })
    return candidates

def recommend_restock(budget: Optional[float] = None) -> dict:
    """Fill the budget greedily, biggest shortfall first; None means the full restock cost"""
    candidates = build_restock_candidates()
    full_cost = sum(c["shortfall"] * c["unit_cost"] for c in candidates)
    # Round up to the nearest $1,000 so the slider maximum is a clean number that covers everything
    max_budget = float(math.ceil(full_cost / 1000) * 1000)
    if budget is None:
        budget = max_budget

    # Work in integer cents: float division like 0.3 / 0.1 = 2.999... would drop a unit that fits
    remaining_cents = math.floor(round(budget * 100, 6))
    items = []
    for c in sorted(candidates, key=lambda c: (-c["shortfall"], c["sku"])):
        unit_cents = round(c["unit_cost"] * 100)
        # Take as many units as still fit; an item that only partly fits gets a partial quantity,
        # and the loop continues so cheaper items further down can use the leftover budget
        quantity = min(c["shortfall"], remaining_cents // unit_cents)
        if quantity <= 0:
            continue
        remaining_cents -= quantity * unit_cents
        items.append({**c, "recommended_quantity": quantity, "line_total": quantity * unit_cents / 100})

    total_cost = round(sum(i["line_total"] for i in items), 2)
    return {
        "budget": budget,
        "max_budget": max_budget,
        "total_cost": total_cost,
        "remaining_budget": round(budget - total_cost, 2),
        "items": items
    }

@app.get("/api/restocking/recommendations", response_model=RestockPlan)
def get_restock_recommendations(budget: Optional[float] = Query(None, ge=0, allow_inf_nan=False)):
    """Get restocking recommendations that fit within the budget"""
    return recommend_restock(budget)

@app.post("/api/restocking/orders", response_model=RestockOrder, status_code=201)
def create_restock_order(request: RestockOrderRequest):
    """Submit a restocking order; prices are taken from inventory, not from the client"""
    skus = [line.sku for line in request.items]
    if len(skus) != len(set(skus)):
        raise HTTPException(status_code=400, detail="Each SKU may appear only once per order")

    inventory_by_sku = {item["sku"]: item for item in inventory_items}
    order_items = []
    for line in request.items:
        item = inventory_by_sku.get(line.sku)
        if not item:
            raise HTTPException(status_code=404, detail=f"Inventory item {line.sku} not found")
        order_items.append({
            "sku": item["sku"],
            "name": item["name"],
            "category": item["category"],
            "warehouse": item["warehouse"],
            "quantity": line.quantity,
            "unit_cost": item["unit_cost"],
            "line_total": round(line.quantity * item["unit_cost"], 2)
        })

    total_value = round(sum(i["line_total"] for i in order_items), 2)
    if total_value > request.budget:
        raise HTTPException(status_code=400, detail="Order total exceeds budget")

    # The order arrives in one shipment, so it waits for its slowest category
    lead_time_days = max(get_lead_time_days(i["category"]) for i in order_items)
    today = date.today()
    with restock_orders_lock:
        sequence = len(restock_orders) + 1
        order = {
            "id": f"restock-{sequence}",
            "order_number": f"RST-{sequence:04d}",
            "submitted_date": today.isoformat(),
            "items": order_items,
            "total_value": total_value,
            "budget": request.budget,
            "lead_time_days": lead_time_days,
            "expected_delivery": (today + timedelta(days=lead_time_days)).isoformat(),
            "status": "Submitted"
        }
        restock_orders.append(order)
    return order

@app.get("/api/restocking/orders", response_model=List[RestockOrder])
def get_restock_orders():
    """Get submitted restocking orders, newest first"""
    return list(reversed(restock_orders))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import datetime, timedelta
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
    unit_cost: Optional[float] = None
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
    # ID of the PO raised for this item, so the dashboard can show "View PO" after a reload
    purchase_order_id: Optional[str] = None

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

class PurchaseOrderCreate(BaseModel):
    """Client payload for raising a PO against a backlog item; id, status and dates are set server-side."""
    backlog_item_id: str
    supplier_name: str = Field(min_length=1, max_length=200)
    quantity: int = Field(gt=0)
    unit_cost: float = Field(ge=0)
    expected_delivery_date: str
    notes: Optional[str] = Field(default=None, max_length=1000)
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

class RestockLine(BaseModel):
    sku: str
    quantity: int

class RestockOrderRequest(BaseModel):
    items: List[RestockLine]
    budget: Optional[float] = None

# Submitted restocking orders; in-memory only, cleared on backend restart
restocking_orders: list = []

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
        po = find_purchase_order(item["id"])
        item_dict["has_purchase_order"] = po is not None
        item_dict["purchase_order_id"] = po["id"] if po else None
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

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports, honouring the global filters"""
    # Calculate quarterly statistics from orders
    quarters = {}
    filtered = apply_filters(orders, warehouse, category, status)
    filtered = filter_by_month(filtered, month)

    for order in filtered:
        order_date = order.get('order_date', '')
        # Derive the quarter from the YYYY-MM prefix of the order date
        if len(order_date) < 7 or not order_date[:4].isdigit() or not order_date[5:7].isdigit():
            continue
        year = order_date[:4]
        month_num = int(order_date[5:7])
        if not 1 <= month_num <= 12:
            continue
        quarter = f"Q{(month_num - 1) // 3 + 1}-{year}"

        if quarter not in quarters:
            quarters[quarter] = {
                'quarter': quarter,
                'total_orders': 0,
                'total_revenue': 0,
                'delivered_orders': 0,
                'avg_order_value': 0
            }

        quarters[quarter]['total_orders'] += 1
        quarters[quarter]['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            quarters[quarter]['delivered_orders'] += 1

    # Calculate averages and fulfillment rate
    result = []
    for q, data in quarters.items():
        if data['total_orders'] > 0:
            data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
            data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    # Sort chronologically: plain string sort of 'Qn-YYYY' would put Q1-2026 before Q2-2025
    result.sort(key=lambda x: (x['quarter'][3:], x['quarter'][:2]))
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
    filtered = apply_filters(orders, warehouse, category, status)
    filtered = filter_by_month(filtered, month)

    for order in filtered:
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD); named month_key so it doesn't shadow the `month` filter param
        month_key = order_date[:7]  # Gets YYYY-MM

        if month_key not in months:
            months[month_key] = {
                'month': month_key,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[month_key]['order_count'] += 1
        months[month_key]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[month_key]['delivered_count'] += 1

    # Convert to list and sort
    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result



# ---- Purchase orders ----

def find_purchase_order(backlog_item_id: str) -> Optional[dict]:
    """Return the PO raised for a backlog item, or None. One PO per backlog item."""
    return next((po for po in purchase_orders if po["backlog_item_id"] == backlog_item_id), None)

@app.get("/api/purchase-orders", response_model=List[PurchaseOrder])
def get_purchase_orders():
    """Get all purchase orders, newest first"""
    return list(reversed(purchase_orders))

@app.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order_by_backlog_item(backlog_item_id: str):
    """Get the purchase order raised for a backlog item"""
    po = find_purchase_order(backlog_item_id)
    if not po:
        raise HTTPException(status_code=404, detail=f"Purchase order for backlog item {backlog_item_id} not found")
    return po

@app.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: PurchaseOrderCreate):
    """Raise a purchase order for a backlog item (in memory; lost on restart)"""
    if not any(b["id"] == request.backlog_item_id for b in backlog_items):
        raise HTTPException(status_code=404, detail=f"Backlog item {request.backlog_item_id} not found")
    if find_purchase_order(request.backlog_item_id):
        raise HTTPException(status_code=409, detail=f"Backlog item {request.backlog_item_id} already has a purchase order")
    supplier = request.supplier_name.strip()
    if not supplier:
        raise HTTPException(status_code=400, detail="Supplier name is required")
    try:
        delivery = datetime.strptime(request.expected_delivery_date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="expected_delivery_date must be YYYY-MM-DD")
    today = datetime.now().date()
    if delivery < today:
        raise HTTPException(status_code=400, detail="Expected delivery date cannot be in the past")

    po = {
        # Sequential IDs are safe here: POs are only ever appended, never deleted
        "id": f"PO-{len(purchase_orders) + 1:04d}",
        "backlog_item_id": request.backlog_item_id,
        "supplier_name": supplier,
        "quantity": request.quantity,
        "unit_cost": request.unit_cost,
        "expected_delivery_date": delivery.isoformat(),
        "status": "pending",
        "created_date": today.isoformat(),
        "notes": (request.notes or "").strip() or None,
    }
    purchase_orders.append(po)
    return po

# ---- Restocking ----

def build_restock_recommendations(budget: float) -> dict:
    """Rank forecast items by demand gap and fill the budget in that order.

    Only items whose forecast exceeds current demand (gap > 0) are candidates.
    The largest gaps are funded first; the item that crosses the budget line is
    partially funded (quantity floored to what the remaining budget buys), and
    later items that cannot afford even one unit are left out.
    """
    candidates = []
    for f in demand_forecasts:
        gap = f["forecasted_demand"] - f["current_demand"]
        if gap > 0 and f.get("unit_cost"):
            candidates.append((gap, f))
    candidates.sort(key=lambda c: c[0], reverse=True)

    remaining = budget
    recommendations = []
    for gap, f in candidates:
        affordable = int(remaining // f["unit_cost"])
        qty = min(gap, affordable)
        if qty <= 0:
            continue
        total = round(qty * f["unit_cost"], 2)
        remaining -= total
        recommendations.append({
            "sku": f["item_sku"],
            "name": f["item_name"],
            "trend": f["trend"],
            "demand_gap": gap,
            "quantity": qty,
            "fully_funded": qty == gap,
            "unit_cost": f["unit_cost"],
            "total_cost": total,
            "lead_time_days": f["lead_time_days"],
        })
    total_cost = round(sum(r["total_cost"] for r in recommendations), 2)
    return {
        "budget": budget,
        "total_cost": total_cost,
        "remaining_budget": round(budget - total_cost, 2),
        "items": recommendations,
    }

@app.get("/api/restocking/recommendations")
def get_restocking_recommendations(budget: float = 0):
    """Recommend forecast items to restock within the given budget"""
    if budget < 0:
        raise HTTPException(status_code=400, detail="Budget must be non-negative")
    return build_restock_recommendations(budget)

@app.get("/api/restocking/orders")
def get_restocking_orders():
    """Get submitted restocking orders, newest first"""
    return list(reversed(restocking_orders))

@app.post("/api/restocking/orders", status_code=201)
def create_restocking_order(request: RestockOrderRequest):
    """Submit a restocking order.

    Prices and lead times are looked up server-side from the forecast data
    rather than trusted from the client.
    """
    if not request.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")
    forecasts = {f["item_sku"]: f for f in demand_forecasts}
    lines = []
    for line in request.items:
        f = forecasts.get(line.sku)
        if not f or not f.get("unit_cost"):
            raise HTTPException(status_code=400, detail=f"Unknown SKU: {line.sku}")
        if line.quantity <= 0:
            raise HTTPException(status_code=400, detail=f"Invalid quantity for {line.sku}")
        lines.append({
            "sku": line.sku,
            "name": f["item_name"],
            "quantity": line.quantity,
            "unit_cost": f["unit_cost"],
            "total_cost": round(line.quantity * f["unit_cost"], 2),
            "lead_time_days": f["lead_time_days"],
        })
    total = round(sum(l["total_cost"] for l in lines), 2)
    if request.budget is not None and total > request.budget + 0.005:
        raise HTTPException(status_code=400, detail="Order total exceeds budget")

    now = datetime.now()
    # Delivery lead time of the whole order is set by its slowest item
    lead_time = max(l["lead_time_days"] for l in lines)
    order = {
        "id": f"R{len(restocking_orders) + 1}",
        "order_number": f"RST-{now.year}-{len(restocking_orders) + 1:04d}",
        "items": lines,
        "total_value": total,
        "budget": request.budget,
        "status": "Submitted",
        "submitted_at": now.isoformat(timespec="seconds"),
        "lead_time_days": lead_time,
        "expected_delivery": (now + timedelta(days=lead_time)).isoformat(timespec="seconds"),
    }
    restocking_orders.append(order)
    return order

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

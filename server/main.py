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

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

# Restocking models
class RestockRecommendation(BaseModel):
    sku: str
    name: str
    category: str
    trend: str
    shortfall: int
    quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int

class RestockRecommendations(BaseModel):
    budget: float
    items: List[RestockRecommendation]
    total_cost: float
    remaining_budget: float

class RestockOrderItemRequest(BaseModel):
    sku: str
    quantity: int

class PlaceRestockOrderRequest(BaseModel):
    budget: float
    items: List[RestockOrderItemRequest]

class SubmittedOrder(BaseModel):
    id: str
    order_number: str
    items: List[dict]
    status: str
    submitted_at: str
    total_value: float
    budget: float
    lead_time_days: int
    expected_delivery: str

# Lead time (days) is not present in the data files, so it is derived per category
LEAD_TIME_DAYS_BY_CATEGORY = {
    'Sensors': 7,
    'Circuit Boards': 10,
    'Power Supplies': 10,
    'Controllers': 14,
    'Actuators': 21,
}
DEFAULT_LEAD_TIME_DAYS = 14

# Restock orders live in their own in-memory list (not in `orders`) because `orders`
# feeds the dashboard and reports, and these are supplier orders, not customer orders.
submitted_orders: list = []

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
        po = next((p for p in purchase_orders if p["backlog_item_id"] == item["id"]), None)
        item_dict["has_purchase_order"] = po is not None
        # The Dashboard picks "Create PO" vs "View PO" from this id, so it must survive a reload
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

def quarter_of(order_date: str) -> Optional[str]:
    """Quarter label such as 'Q3-2025' for a YYYY-MM-DD... date, or None if it can't be parsed."""
    try:
        year, month = int(order_date[0:4]), int(order_date[5:7])
    except (ValueError, TypeError):
        return None
    if not 1 <= month <= 12:
        return None
    return f"Q{(month - 1) // 3 + 1}-{year}"

def filtered_orders(warehouse: Optional[str], category: Optional[str],
                    status: Optional[str], month: Optional[str]) -> list:
    """Orders after the same global filters the other pages use (warehouse, category, status, month)."""
    return filter_by_month(apply_filters(orders, warehouse, category, status), month)

@app.get("/api/reports/quarterly", response_model=List[QuarterlyReport])
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports, honoring the global filters"""
    quarters = {}

    for order in filtered_orders(warehouse, category, status, month):
        quarter = quarter_of(order.get('order_date', ''))
        if quarter is None:
            continue

        data = quarters.setdefault(quarter, {
            'quarter': quarter,
            'total_orders': 0,
            'total_revenue': 0.0,
            'delivered_orders': 0,
        })
        data['total_orders'] += 1
        data['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            data['delivered_orders'] += 1

    result = []
    for data in quarters.values():
        # Every quarter here has at least one order, so the divisions are safe
        data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
        data['fulfillment_rate'] = round(data['delivered_orders'] / data['total_orders'] * 100, 1)
        # Summing floats leaves noise such as 7551977.410000001
        data['total_revenue'] = round(data['total_revenue'], 2)
        result.append(data)

    # 'Q1-2025' sorts by quarter first, so sort by year then quarter number instead
    result.sort(key=lambda x: (x['quarter'].split('-')[1], x['quarter']))
    return result

@app.get("/api/reports/monthly-trends", response_model=List[MonthlyTrend])
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends, honoring the global filters"""
    months = {}

    for order in filtered_orders(warehouse, category, status, month):
        order_date = order.get('order_date', '')
        if quarter_of(order_date) is None:
            continue

        key = order_date[:7]  # YYYY-MM
        data = months.setdefault(key, {
            'month': key,
            'order_count': 0,
            'revenue': 0.0,
            'delivered_count': 0,
        })
        data['order_count'] += 1
        data['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            data['delivered_count'] += 1

    result = list(months.values())
    for data in result:
        data['revenue'] = round(data['revenue'], 2)
    result.sort(key=lambda x: x['month'])
    return result

def lead_time_for(category: str) -> int:
    return LEAD_TIME_DAYS_BY_CATEGORY.get(category, DEFAULT_LEAD_TIME_DAYS)

def inventory_by_sku() -> dict:
    """Aggregate inventory per SKU. The same SKU can exist in several warehouses, so
    stock is summed; unit cost and category are taken from the first record."""
    by_sku: dict = {}
    for item in inventory_items:
        entry = by_sku.setdefault(item['sku'], {
            'sku': item['sku'],
            'name': item['name'],
            'category': item['category'],
            'unit_cost': item['unit_cost'],
            'reorder_point': 0,
            'stock': 0,
        })
        entry['stock'] += item['quantity_on_hand']
        entry['reorder_point'] += item['reorder_point']
    return by_sku

TREND_PRIORITY = {'increasing': 0, 'stable': 1, 'decreasing': 2}

@app.get("/api/restocking/recommendations", response_model=RestockRecommendations)
def get_restock_recommendations(budget: float = 0):
    """Recommend items to restock from the demand forecast within a budget.

    Urgency order: increasing trend first, then the largest shortfall (forecasted
    demand minus stock on hand). Each item gets min(shortfall, what the remaining
    budget can buy); items that cannot afford even one unit are skipped.
    """
    if budget < 0:
        raise HTTPException(status_code=400, detail="Budget must be non-negative")

    stock = inventory_by_sku()
    candidates = []
    for forecast in demand_forecasts:
        inv = stock.get(forecast['item_sku'])
        if not inv:
            continue  # forecast without a matching inventory record has no cost to price
        shortfall = max(0, forecast['forecasted_demand'] - inv['stock'])
        if shortfall > 0:
            candidates.append((forecast, inv, shortfall))

    candidates.sort(key=lambda c: (TREND_PRIORITY.get(c[0]['trend'], 3), -c[2]))

    remaining = budget
    items = []
    for forecast, inv, shortfall in candidates:
        if inv['unit_cost'] <= 0:
            continue
        quantity = min(shortfall, int(remaining // inv['unit_cost']))
        if quantity <= 0:
            continue
        line_total = round(quantity * inv['unit_cost'], 2)
        remaining = round(remaining - line_total, 2)
        items.append({
            'sku': inv['sku'],
            'name': inv['name'],
            'category': inv['category'],
            'trend': forecast['trend'],
            'shortfall': shortfall,
            'quantity': quantity,
            'unit_cost': inv['unit_cost'],
            'line_total': line_total,
            'lead_time_days': lead_time_for(inv['category']),
        })

    total_cost = round(sum(i['line_total'] for i in items), 2)
    return {
        'budget': budget,
        'items': items,
        'total_cost': total_cost,
        'remaining_budget': round(budget - total_cost, 2),
    }

@app.post("/api/restocking/orders", response_model=SubmittedOrder, status_code=201)
def place_restock_order(request: PlaceRestockOrderRequest):
    """Submit a restocking order. Prices come from inventory, never from the client."""
    if request.budget < 0:
        raise HTTPException(status_code=400, detail="Budget must be non-negative")
    if not request.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    stock = inventory_by_sku()
    order_items = []
    lead_times = []
    for line in request.items:
        if line.quantity <= 0:
            raise HTTPException(status_code=400, detail=f"Quantity for {line.sku} must be positive")
        inv = stock.get(line.sku)
        if not inv:
            raise HTTPException(status_code=404, detail=f"SKU {line.sku} not found")
        order_items.append({
            'sku': inv['sku'],
            'name': inv['name'],
            'quantity': line.quantity,
            'unit_price': inv['unit_cost'],
        })
        lead_times.append(lead_time_for(inv['category']))

    total_value = round(sum(i['quantity'] * i['unit_price'] for i in order_items), 2)
    if total_value > request.budget:
        raise HTTPException(
            status_code=400,
            detail=f"Order total {total_value} exceeds budget {request.budget}"
        )

    # The order arrives when its slowest item does
    lead_time_days = max(lead_times)
    now = datetime.now()
    number = len(submitted_orders) + 1
    order = {
        'id': str(number),
        'order_number': f"RST-{number:04d}",
        'items': order_items,
        'status': 'Submitted',
        'submitted_at': now.strftime('%Y-%m-%d'),
        'total_value': total_value,
        'budget': request.budget,
        'lead_time_days': lead_time_days,
        'expected_delivery': (now + timedelta(days=lead_time_days)).strftime('%Y-%m-%d'),
    }
    submitted_orders.append(order)
    return order

@app.get("/api/restocking/orders", response_model=List[SubmittedOrder])
def get_submitted_orders():
    """List submitted restocking orders, most recent first."""
    return list(reversed(submitted_orders))

# Tasks (in-memory, used by the Tasks modal)
class Task(BaseModel):
    id: int
    title: str
    priority: str
    dueDate: str
    status: str

class CreateTaskRequest(BaseModel):
    title: str
    priority: str = "medium"
    dueDate: str

# The frontend merges these with per-user mock tasks and tells them apart by id
# (mock tasks use small integers), so API ids start high to never collide with them.
TASK_ID_START = 1000
tasks: list = []

@app.get("/api/tasks", response_model=List[Task])
def get_tasks():
    """List tasks, most recent first."""
    return list(reversed(tasks))

@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(request: CreateTaskRequest):
    title = request.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Title must not be empty")
    if request.priority not in ("high", "medium", "low"):
        raise HTTPException(status_code=400, detail="Priority must be high, medium or low")
    task = {
        "id": TASK_ID_START + len(tasks),
        "title": title,
        "priority": request.priority,
        "dueDate": request.dueDate,
        "status": "pending",
    }
    tasks.append(task)
    return task

def find_task(task_id: int) -> dict:
    task = next((t for t in tasks if t["id"] == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@app.patch("/api/tasks/{task_id}", response_model=Task)
def toggle_task(task_id: int):
    """Toggle a task between pending and completed."""
    task = find_task(task_id)
    task["status"] = "completed" if task["status"] == "pending" else "pending"
    return task

@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int):
    task = find_task(task_id)
    tasks.remove(task)
    return {"deleted": task_id}

# Purchase orders for backlog items (in-memory, seeded from purchase_orders.json)
@app.get("/api/purchase-orders", response_model=List[PurchaseOrder])
def get_purchase_orders():
    return purchase_orders

@app.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order_for_backlog_item(backlog_item_id: str):
    """Get the purchase order raised for a backlog item."""
    po = next((p for p in purchase_orders if p["backlog_item_id"] == backlog_item_id), None)
    if not po:
        raise HTTPException(status_code=404, detail=f"No purchase order found for backlog item {backlog_item_id}")
    return po

@app.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: CreatePurchaseOrderRequest):
    if not any(str(item["id"]) == request.backlog_item_id for item in backlog_items):
        raise HTTPException(status_code=404, detail=f"Backlog item {request.backlog_item_id} not found")
    if request.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be positive")
    if request.unit_cost < 0:
        raise HTTPException(status_code=400, detail="Unit cost must be non-negative")
    # get_backlog() flags items with a PO, so a second PO would be ambiguous
    if any(po["backlog_item_id"] == request.backlog_item_id for po in purchase_orders):
        raise HTTPException(status_code=409, detail="Backlog item already has a purchase order")
    po = {
        "id": f"PO-{len(purchase_orders) + 1:04d}",
        "backlog_item_id": request.backlog_item_id,
        "supplier_name": request.supplier_name,
        "quantity": request.quantity,
        "unit_cost": request.unit_cost,
        "expected_delivery_date": request.expected_delivery_date,
        "status": "Pending",
        "created_date": datetime.now().strftime('%Y-%m-%d'),
        "notes": request.notes,
    }
    purchase_orders.append(po)
    return po

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

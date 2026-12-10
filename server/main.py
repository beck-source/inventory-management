import itertools
import math
from datetime import date, datetime, timedelta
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
    unit_cost: float
    lead_time_days: int

class RestockRecommendation(BaseModel):
    sku: str
    name: str
    trend: str
    current_demand: int
    forecasted_demand: int
    shortfall: int
    unit_cost: float
    lead_time_days: int
    recommended_qty: int
    line_total: float

class RestockRecommendationResponse(BaseModel):
    budget: float
    items: List[RestockRecommendation]
    total_cost: float
    remaining_budget: float
    full_restock_cost: float

class RestockOrderItemRequest(BaseModel):
    sku: str
    quantity: int

class CreateRestockOrderRequest(BaseModel):
    budget: float = Field(..., ge=0, allow_inf_nan=False)
    items: List[RestockOrderItemRequest]

class RestockOrderLine(BaseModel):
    sku: str
    name: str
    quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int

class RestockOrder(BaseModel):
    id: str
    order_number: str
    items: List[RestockOrderLine]
    total_cost: float
    budget: float
    status: str
    submitted_date: str
    lead_time_days: int
    expected_delivery: str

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
    # The Dashboard branches on this to show "Create PO" vs "View PO".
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
    # Bounds keep a direct API caller from storing huge values or crashing
    # arithmetic with hundreds-of-digits integers (audit SEC-5/SEC-6).
    backlog_item_id: str = Field(..., min_length=1, max_length=50)
    supplier_name: str = Field(..., min_length=1, max_length=100)
    quantity: int = Field(..., ge=1, le=1_000_000)
    unit_cost: float = Field(..., gt=0, le=1_000_000, allow_inf_nan=False)
    expected_delivery_date: date
    notes: Optional[str] = Field(None, max_length=500)

class Task(BaseModel):
    id: str
    title: str
    priority: str
    # camelCase matches what the client (TasksModal) already sends and reads.
    dueDate: str
    status: str

class CreateTaskRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    priority: str = Field('medium', pattern='^(high|medium|low)$')
    dueDate: date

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

# Submitted restocking orders. Kept in memory only, like the rest of the mock
# data, so they are lost when the server restarts.
restock_orders: list = []
# Sync endpoints run in a thread pool; next() on a counter is atomic in CPython,
# unlike len(restock_orders) + 1, so concurrent POSTs never share a number.
restock_order_numbers = itertools.count(1)

# Lower rank = restocked first. Rising demand is the most urgent to cover.
TREND_PRIORITY = {'increasing': 0, 'stable': 1, 'decreasing': 2}

def build_restock_recommendations(budget: float) -> dict:
    """Pick forecast items to restock within a budget.

    Each item's need is its shortfall: forecasted demand minus current demand.
    Items with no shortfall are skipped. The rest are ranked by trend
    (increasing first), then by largest shortfall, and filled greedily. When an
    item does not fit fully, it gets as many whole units as the remaining money
    buys, and the loop keeps going so cheaper items further down can still use
    what is left.
    """
    candidates = []
    for f in demand_forecasts:
        shortfall = f['forecasted_demand'] - f['current_demand']
        if shortfall > 0:
            candidates.append((f, shortfall))

    candidates.sort(key=lambda c: (TREND_PRIORITY.get(c[0]['trend'], len(TREND_PRIORITY)), -c[1]))

    full_restock_cost = round(sum(f['unit_cost'] * s for f, s in candidates), 2)
    remaining = budget
    items = []
    for f, shortfall in candidates:
        affordable = math.floor(remaining / f['unit_cost'] + 1e-9)  # epsilon guards float error at exact fits
        qty = min(shortfall, affordable)
        if qty < 1:
            continue
        line_total = round(qty * f['unit_cost'], 2)
        remaining = round(remaining - line_total, 2)
        items.append({
            'sku': f['item_sku'],
            'name': f['item_name'],
            'trend': f['trend'],
            'current_demand': f['current_demand'],
            'forecasted_demand': f['forecasted_demand'],
            'shortfall': shortfall,
            'unit_cost': f['unit_cost'],
            'lead_time_days': f['lead_time_days'],
            'recommended_qty': qty,
            'line_total': line_total,
        })

    total_cost = round(sum(i['line_total'] for i in items), 2)
    return {
        'budget': budget,
        'items': items,
        'total_cost': total_cost,
        'remaining_budget': round(budget - total_cost, 2),
        'full_restock_cost': full_restock_cost,
    }

@app.get("/api/restock/recommendations", response_model=RestockRecommendationResponse)
def get_restock_recommendations(budget: float = Query(..., ge=0, allow_inf_nan=False)):
    """Recommend forecast items to restock within the given budget"""
    return build_restock_recommendations(budget)

@app.post("/api/restock-orders", response_model=RestockOrder, status_code=201)
def create_restock_order(request: CreateRestockOrderRequest):
    """Submit a restocking order. Prices and lead times come from server data, never the client."""
    if not request.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    forecasts_by_sku = {f['item_sku']: f for f in demand_forecasts}
    lines = []
    seen_skus = set()
    for item in request.items:
        if item.sku in seen_skus:
            raise HTTPException(status_code=400, detail=f"Duplicate SKU: {item.sku}")
        seen_skus.add(item.sku)
        forecast = forecasts_by_sku.get(item.sku)
        if not forecast:
            raise HTTPException(status_code=400, detail=f"Unknown SKU: {item.sku}")
        if item.quantity <= 0:
            raise HTTPException(status_code=400, detail=f"Quantity must be positive for {item.sku}")
        lines.append({
            'sku': item.sku,
            'name': forecast['item_name'],
            'quantity': item.quantity,
            'unit_cost': forecast['unit_cost'],
            'line_total': round(item.quantity * forecast['unit_cost'], 2),
            'lead_time_days': forecast['lead_time_days'],
        })

    total_cost = round(sum(line['line_total'] for line in lines), 2)
    if total_cost > request.budget + 1e-9:
        raise HTTPException(status_code=400, detail="Order total exceeds budget")

    # The order arrives complete only when its slowest item does.
    lead_time_days = max(line['lead_time_days'] for line in lines)
    now = datetime.now()
    next_number = next(restock_order_numbers)
    order = {
        'id': f"rst-{next_number}",
        'order_number': f"RST-{next_number:04d}",
        'items': lines,
        'total_cost': total_cost,
        'budget': request.budget,
        'status': 'Submitted',
        'submitted_date': now.isoformat(timespec='seconds'),
        'lead_time_days': lead_time_days,
        'expected_delivery': (now + timedelta(days=lead_time_days)).isoformat(timespec='seconds'),
    }
    restock_orders.append(order)
    return order

@app.get("/api/restock-orders", response_model=List[RestockOrder])
def get_restock_orders():
    """List submitted restocking orders, newest first"""
    return list(reversed(restock_orders))

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    # One pass over the POs instead of one scan per backlog item.
    po_by_backlog = {po["backlog_item_id"]: po["id"] for po in purchase_orders}
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        po_id = po_by_backlog.get(item["id"])
        item_dict["has_purchase_order"] = po_id is not None
        item_dict["purchase_order_id"] = po_id
        result.append(item_dict)
    return result

# Purchase orders start from data/purchase_orders.json and new ones live in
# memory only, like restock orders. Each backlog item can have at most one PO.
purchase_order_numbers = itertools.count(len(purchase_orders) + 1)

@app.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: CreatePurchaseOrderRequest):
    """Create a purchase order for a backlog item"""
    if not any(b["id"] == request.backlog_item_id for b in backlog_items):
        raise HTTPException(status_code=404, detail="Backlog item not found")
    if any(po["backlog_item_id"] == request.backlog_item_id for po in purchase_orders):
        raise HTTPException(status_code=409, detail="Backlog item already has a purchase order")

    po = {
        'id': f"po-{next(purchase_order_numbers)}",
        'backlog_item_id': request.backlog_item_id,
        'supplier_name': request.supplier_name.strip(),
        'quantity': request.quantity,
        'unit_cost': request.unit_cost,
        'expected_delivery_date': request.expected_delivery_date.isoformat(),
        'status': 'Pending',
        'created_date': datetime.now().isoformat(timespec='seconds'),
        'notes': request.notes,
    }
    purchase_orders.append(po)
    return po

@app.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order_by_backlog_item(backlog_item_id: str):
    """Get the purchase order for a backlog item"""
    for po in purchase_orders:
        if po["backlog_item_id"] == backlog_item_id:
            return po
    raise HTTPException(status_code=404, detail="Purchase order not found")

# Tasks created through the profile menu. In memory only; the client also
# shows a few built-in mock tasks that never reach the server.
tasks: list = []
task_numbers = itertools.count(1)
# Caps the in-memory list so a script can't grow server memory without limit.
MAX_TASKS = 500

def find_task(task_id: str) -> dict:
    for task in tasks:
        if task['id'] == task_id:
            return task
    raise HTTPException(status_code=404, detail="Task not found")

@app.get("/api/tasks", response_model=List[Task])
def get_tasks():
    """List tasks, newest first"""
    return list(reversed(tasks))

@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(request: CreateTaskRequest):
    """Create a task"""
    if len(tasks) >= MAX_TASKS:
        raise HTTPException(status_code=400, detail="Task limit reached")
    title = request.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Title must not be blank")
    task = {
        'id': f"task-{next(task_numbers)}",
        'title': title,
        'priority': request.priority,
        'dueDate': request.dueDate.isoformat(),
        'status': 'pending',
    }
    tasks.append(task)
    return task

@app.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: str):
    """Delete a task"""
    tasks.remove(find_task(task_id))

@app.patch("/api/tasks/{task_id}", response_model=Task)
def toggle_task(task_id: str):
    """Toggle a task between pending and completed"""
    task = find_task(task_id)
    task['status'] = 'completed' if task['status'] == 'pending' else 'pending'
    return task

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
def get_quarterly_reports():
    """Get quarterly performance reports"""
    # Calculate quarterly statistics from orders
    quarters = {}

    for order in orders:
        order_date = order.get('order_date', '')
        # Determine quarter
        if '2025-01' in order_date or '2025-02' in order_date or '2025-03' in order_date:
            quarter = 'Q1-2025'
        elif '2025-04' in order_date or '2025-05' in order_date or '2025-06' in order_date:
            quarter = 'Q2-2025'
        elif '2025-07' in order_date or '2025-08' in order_date or '2025-09' in order_date:
            quarter = 'Q3-2025'
        elif '2025-10' in order_date or '2025-11' in order_date or '2025-12' in order_date:
            quarter = 'Q4-2025'
        else:
            continue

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

    # Sort by quarter
    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends():
    """Get month-over-month trends"""
    months = {}

    for order in orders:
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD)
        month = order_date[:7]  # Gets YYYY-MM

        if month not in months:
            months[month] = {
                'month': month,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[month]['order_count'] += 1
        months[month]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[month]['delivered_count'] += 1

    # Convert to list and sort
    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

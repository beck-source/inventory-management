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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

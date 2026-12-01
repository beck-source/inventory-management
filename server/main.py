from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import math
import threading
from datetime import datetime, timedelta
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
    warehouse: str
    quantity_on_hand: int
    forecasted_demand: int
    trend: str
    shortfall: int
    recommended_quantity: int
    unit_cost: float
    line_cost: float
    lead_time_days: int

class RestockPlan(BaseModel):
    budget: float
    max_budget: float  # cost of covering every shortfall; used as the slider upper bound
    total_cost: float
    remaining_budget: float
    recommendations: List[RestockRecommendation]
    skipped: List[RestockRecommendation]  # shortfalls the budget could not fund at all

class PlaceRestockOrderRequest(BaseModel):
    budget: float
    warehouse: Optional[str] = None
    category: Optional[str] = None

class SubmittedOrder(BaseModel):
    id: str
    created_at: str
    items: List[RestockRecommendation]
    total_cost: float
    lead_time_days: int
    expected_delivery_date: str
    status: str

# Delivery lead time per inventory category (days). No supplier data exists, so lead time
# is modelled per category; unknown categories fall back to the default.
LEAD_TIME_DAYS_BY_CATEGORY = {
    'circuit boards': 14,
    'sensors': 10,
    'actuators': 21,
    'controllers': 18,
    'power supplies': 12,
}
DEFAULT_LEAD_TIME_DAYS = 14

# Orders placed through the restocking tool. In memory only, like the rest of the data.
submitted_orders: List[dict] = []
# Endpoints are sync and run in a threadpool, so id generation + append must be atomic
submitted_orders_lock = threading.Lock()

def build_restock_plan(budget: float, warehouse: Optional[str] = None,
                       category: Optional[str] = None) -> dict:
    """Join forecasts to inventory and fill the budget with the most urgent shortfalls first."""
    inventory_by_sku = {item['sku']: item for item in apply_filters(inventory_items, warehouse, category)}

    candidates = []
    for forecast in demand_forecasts:
        item = inventory_by_sku.get(forecast['item_sku'])
        if not item:
            continue  # forecast SKU not stocked in the selected warehouse/category
        # Target stock = forecasted demand plus the safety buffer (reorder point)
        shortfall = max(forecast['forecasted_demand'] + item['reorder_point'] - item['quantity_on_hand'], 0)
        if shortfall == 0 or item['unit_cost'] <= 0:
            continue
        candidates.append({
            'sku': item['sku'],
            'name': item['name'],
            'category': item['category'],
            'warehouse': item['warehouse'],
            'quantity_on_hand': item['quantity_on_hand'],
            'forecasted_demand': forecast['forecasted_demand'],
            'trend': forecast['trend'],
            'shortfall': shortfall,
            'unit_cost': item['unit_cost'],
            'lead_time_days': LEAD_TIME_DAYS_BY_CATEGORY.get(item['category'].lower(), DEFAULT_LEAD_TIME_DAYS),
            # coverage < 1 means stock cannot meet forecast demand; lowest coverage is most urgent
            '_coverage': item['quantity_on_hand'] / max(forecast['forecasted_demand'], 1),
            '_trend_rank': 0 if forecast['trend'] == 'increasing' else 1,
        })

    candidates.sort(key=lambda c: (c['_coverage'], c['_trend_rank'], c['sku']))

    # Work in integer cents: float floor-division drifts (0.3 // 0.1 == 2.0) and would
    # buy one unit too few or too many right at the budget boundary.
    remaining_cents = round(budget * 100)
    recommendations, skipped = [], []
    for c in candidates:
        unit_cents = round(c['unit_cost'] * 100)
        quantity = min(c['shortfall'], remaining_cents // unit_cents)
        row = {k: v for k, v in c.items() if not k.startswith('_')}
        row['recommended_quantity'] = quantity
        row['line_cost'] = round(quantity * unit_cents / 100, 2)
        if quantity > 0:
            recommendations.append(row)
            remaining_cents -= quantity * unit_cents
        else:
            skipped.append(row)

    total_cost = round(sum(r['line_cost'] for r in recommendations), 2)
    return {
        'budget': budget,
        'max_budget': round(sum(c['shortfall'] * c['unit_cost'] for c in candidates), 2),
        'total_cost': total_cost,
        'remaining_budget': round(budget - total_cost, 2),
        'recommendations': recommendations,
        'skipped': skipped,
    }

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

@app.get("/api/restocking/recommendations", response_model=RestockPlan)
def get_restocking_recommendations(
    budget: float,
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Recommend restock quantities from demand forecasts that fit within a budget"""
    # nan/inf pass float parsing and comparisons, so reject them explicitly
    if not math.isfinite(budget) or budget < 0:
        raise HTTPException(status_code=400, detail="Budget must be a non-negative number")
    return build_restock_plan(budget, warehouse, category)

@app.post("/api/restocking/orders", response_model=SubmittedOrder, status_code=201)
def place_restocking_order(request: PlaceRestockOrderRequest):
    """Submit the restocking order for a budget. The plan is recomputed server-side from current data."""
    if not math.isfinite(request.budget) or request.budget <= 0:
        raise HTTPException(status_code=400, detail="Budget must be greater than zero")
    plan = build_restock_plan(request.budget, request.warehouse, request.category)
    if not plan['recommendations']:
        raise HTTPException(status_code=400, detail="Nothing to order for this budget")

    # The whole order arrives when its slowest item does
    lead_time = max(r['lead_time_days'] for r in plan['recommendations'])
    now = datetime.now()
    with submitted_orders_lock:
        order = {
            'id': f"RST-{len(submitted_orders) + 1:04d}",
            'created_at': now.isoformat(timespec='seconds'),
            'items': plan['recommendations'],
            'total_cost': plan['total_cost'],
            'lead_time_days': lead_time,
            'expected_delivery_date': (now.date() + timedelta(days=lead_time)).isoformat(),
            'status': 'Submitted',
        }
        submitted_orders.append(order)
    return order

@app.get("/api/restocking/orders", response_model=List[SubmittedOrder])
def get_submitted_orders():
    """Get orders placed through the restocking tool, newest first"""
    return list(reversed(submitted_orders))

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

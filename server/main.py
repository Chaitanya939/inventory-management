from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime, timedelta
import itertools
import math
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders, tasks, restock_catalog, restock_orders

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

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports, honouring the global filter bar"""
    # Same filters as /api/orders so the Reports page matches the rest of the app
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    # Calculate quarterly statistics from the filtered orders
    quarters = {}

    for order in filtered_orders:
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
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends, honouring the global filter bar"""
    # Same filters as /api/orders so the Reports page matches the rest of the app
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    months = {}

    for order in filtered_orders:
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

# ---- Restocking ----

# Supplier delivery lead time in days, per receiving warehouse
WAREHOUSE_LEAD_TIME_DAYS = {
    'San Francisco': 4,
    'London': 6,
    'Tokyo': 9
}

class RestockLine(BaseModel):
    sku: str
    name: str
    warehouse: str
    trend: str
    forecasted_demand: int
    quantity_on_hand: int
    shortfall: int          # units needed to cover forecast
    quantity: int           # units recommended within budget
    unit_cost: float
    line_total: float
    lead_time_days: int
    is_partial: bool        # True when budget only covers part of the shortfall

class RestockRecommendation(BaseModel):
    budget: float
    max_budget: float       # cost of covering every shortfall; upper bound for the slider
    total_cost: float
    remaining_budget: float
    lead_time_days: int
    items: List[RestockLine]

class RestockOrderRequest(BaseModel):
    budget: float

class RestockOrder(BaseModel):
    id: str
    budget: float
    total_cost: float
    lead_time_days: int
    submitted_at: str
    expected_delivery: str
    status: str
    items: List[RestockLine]

def build_restock_recommendation(budget: float) -> dict:
    """Pick forecast items to restock, largest unmet demand first, within the budget."""
    catalog = {c['sku']: c for c in restock_catalog}

    candidates = []
    for forecast in demand_forecasts:
        entry = catalog.get(forecast['item_sku'])
        if not entry:
            continue  # no cost data, cannot be priced
        shortfall = forecast['forecasted_demand'] - entry['quantity_on_hand']
        if shortfall > 0:
            candidates.append((shortfall, forecast, entry))

    # Largest gap first; sku as tiebreaker keeps results deterministic
    candidates.sort(key=lambda c: (-c[0], c[1]['item_sku']))

    max_budget = sum(shortfall * entry['unit_cost'] for shortfall, _, entry in candidates)

    remaining = budget
    lines = []
    for shortfall, forecast, entry in candidates:
        # Greedy fill: a partial quantity is allowed so a large item doesn't block cheaper ones
        quantity = min(shortfall, int(remaining // entry['unit_cost']))
        if quantity <= 0:
            continue
        line_total = round(quantity * entry['unit_cost'], 2)
        remaining -= line_total
        lines.append({
            'sku': forecast['item_sku'],
            'name': forecast['item_name'],
            'warehouse': entry['warehouse'],
            'trend': forecast['trend'],
            'forecasted_demand': forecast['forecasted_demand'],
            'quantity_on_hand': entry['quantity_on_hand'],
            'shortfall': shortfall,
            'quantity': quantity,
            'unit_cost': entry['unit_cost'],
            'line_total': line_total,
            'lead_time_days': WAREHOUSE_LEAD_TIME_DAYS[entry['warehouse']],
            'is_partial': quantity < shortfall
        })

    total_cost = round(sum(line['line_total'] for line in lines), 2)
    return {
        'budget': budget,
        'max_budget': float(math.ceil(max_budget / 100) * 100),  # round up to a clean slider end
        'total_cost': total_cost,
        'remaining_budget': round(budget - total_cost, 2),
        # Order arrives when its slowest line arrives
        'lead_time_days': max((line['lead_time_days'] for line in lines), default=0),
        'items': lines
    }

@app.get("/api/restocking/recommendations", response_model=RestockRecommendation)
def get_restock_recommendations(budget: float = 0):
    """Recommend forecast items to restock for the given budget"""
    if budget < 0:
        raise HTTPException(status_code=400, detail="Budget must not be negative")
    return build_restock_recommendation(budget)

@app.post("/api/restocking/orders", response_model=RestockOrder, status_code=201)
def create_restock_order(request: RestockOrderRequest):
    """Submit a restocking order. Items are recomputed server-side from the budget."""
    if request.budget <= 0:
        raise HTTPException(status_code=400, detail="Budget must be greater than zero")

    recommendation = build_restock_recommendation(request.budget)
    if not recommendation['items']:
        raise HTTPException(status_code=400, detail="Budget is too low to restock any item")

    now = datetime.now()
    order = {
        'id': f"RST-{len(restock_orders) + 1:04d}",
        'budget': request.budget,
        'total_cost': recommendation['total_cost'],
        'lead_time_days': recommendation['lead_time_days'],
        'submitted_at': now.isoformat(timespec='seconds'),
        'expected_delivery': (now + timedelta(days=recommendation['lead_time_days'])).isoformat(timespec='seconds'),
        'status': 'Submitted',
        'items': recommendation['items']
    }
    restock_orders.append(order)
    return order

@app.get("/api/restocking/orders", response_model=List[RestockOrder])
def get_restock_orders():
    """Get submitted restocking orders, newest first"""
    return list(reversed(restock_orders))

# --- Tasks ---------------------------------------------------------------
# Tasks added from the profile menu. In memory only, cleared on restart.
# Field names are camelCase (dueDate) because the existing client and the
# mock tasks in useAuth.js already use that shape.
task_id_counter = itertools.count(1)
purchase_order_id_counter = itertools.count(1)

TASK_PRIORITIES = ("low", "medium", "high")

class Task(BaseModel):
    id: str
    title: str
    priority: str
    dueDate: str
    status: str

class CreateTaskRequest(BaseModel):
    title: str
    priority: str = "medium"
    dueDate: str

def parse_iso_date(value: str, field: str) -> datetime:
    """Parse YYYY-MM-DD or a full ISO timestamp, or raise a 400 naming the field."""
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail=f"{field} must be an ISO 8601 date (YYYY-MM-DD)")

def find_task(task_id: str) -> dict:
    task = next((t for t in tasks if t["id"] == task_id), None)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return task

@app.get("/api/tasks", response_model=List[Task])
def get_tasks():
    """Get tasks, newest first (the client prepends new tasks the same way)"""
    return list(reversed(tasks))

@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(request: CreateTaskRequest):
    """Create a pending task"""
    title = request.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="title must not be empty")
    priority = request.priority.lower()
    if priority not in TASK_PRIORITIES:
        raise HTTPException(status_code=400, detail=f"priority must be one of {', '.join(TASK_PRIORITIES)}")
    parse_iso_date(request.dueDate, "dueDate")

    # Ids come from a monotonic counter, not len(tasks), so deleting a task
    # can never cause a later task to reuse an existing id.
    task = {
        "id": f"task-{next(task_id_counter):04d}",
        "title": title,
        "priority": priority,
        "dueDate": request.dueDate,
        "status": "pending",
    }
    tasks.append(task)
    return task

@app.patch("/api/tasks/{task_id}", response_model=Task)
def toggle_task(task_id: str):
    """Flip a task between pending and completed"""
    task = find_task(task_id)
    task["status"] = "completed" if task["status"] == "pending" else "pending"
    return task

@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: str):
    """Delete a task"""
    task = find_task(task_id)
    tasks.remove(task)
    return {"message": f"Task {task_id} deleted"}

# --- Purchase orders -------------------------------------------------------
# A purchase order covers one backlog (inventory shortage) item. Models are
# defined above; orders live in memory and are cleared on restart.

@app.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: CreatePurchaseOrderRequest):
    """Create a purchase order for a backlog item"""
    if not any(item["id"] == request.backlog_item_id for item in backlog_items):
        raise HTTPException(status_code=404, detail=f"Backlog item {request.backlog_item_id} not found")
    # One PO per backlog item: GET /api/purchase-orders/{backlog_item_id} and the
    # has_purchase_order flag on /api/backlog both assume there is at most one.
    if any(po["backlog_item_id"] == request.backlog_item_id for po in purchase_orders):
        raise HTTPException(status_code=409, detail=f"Backlog item {request.backlog_item_id} already has a purchase order")
    if not request.supplier_name.strip():
        raise HTTPException(status_code=400, detail="supplier_name must not be empty")
    if request.quantity <= 0:
        raise HTTPException(status_code=400, detail="quantity must be greater than 0")
    if request.unit_cost < 0:
        raise HTTPException(status_code=400, detail="unit_cost must not be negative")
    parse_iso_date(request.expected_delivery_date, "expected_delivery_date")

    purchase_order = {
        "id": f"PO-{next(purchase_order_id_counter):04d}",
        "backlog_item_id": request.backlog_item_id,
        "supplier_name": request.supplier_name.strip(),
        "quantity": request.quantity,
        "unit_cost": request.unit_cost,
        "expected_delivery_date": request.expected_delivery_date,
        "status": "Submitted",
        "created_date": datetime.now().strftime("%Y-%m-%d"),
        "notes": request.notes,
    }
    purchase_orders.append(purchase_order)
    return purchase_order

@app.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order_by_backlog_item(backlog_item_id: str):
    """Get the purchase order raised for a backlog item"""
    purchase_order = next((po for po in purchase_orders if po["backlog_item_id"] == backlog_item_id), None)
    if purchase_order is None:
        raise HTTPException(status_code=404, detail=f"No purchase order for backlog item {backlog_item_id}")
    return purchase_order

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

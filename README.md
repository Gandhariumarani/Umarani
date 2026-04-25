# Smart Order Fulfillment & Dispatch Optimization System

A Python project that decides from which warehouse/plant an order should be fulfilled, using which transport mode, at what cost, and with what delivery-risk level.

## Features

- Order allocation engine
- Warehouse stock validation
- Transport mode selection
- Distance-based logistics cost calculation
- Delivery SLA risk prediction using machine learning
- Inventory balancing using warehouse dispatch capacity
- Streamlit dashboard
- CSV output export

## Project Structure

```text
smart_order_fulfillment/
├── app/
│   └── dashboard.py
├── data/
│   ├── orders.csv
│   ├── warehouses.csv
│   ├── inventory.csv
│   ├── transport.csv
│   └── dispatch_history.csv
├── outputs/
├── src/
│   ├── __init__.py
│   └── engine.py
├── requirements.txt
└── README.md
```

## Install

```bash
cd smart_order_fulfillment
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
```

## Run Optimization in Console

```bash
python src/engine.py
```

## Run Dashboard

```bash
streamlit run app/dashboard.py
```

## Input Tables

### Orders
OrderID, Customer, Location, Latitude, Longitude, Product, Qty, OrderDate, DeliveryDate, Priority

### Warehouses
WarehouseID, WarehouseName, Location, Latitude, Longitude, MaxDailyDispatch

### Inventory
WarehouseID, Product, Stock

### Transport
Mode, CostPerKm, AvgSpeedKmph, HandlingCost

### Dispatch History
OrderID, DistanceKm, Qty, Priority, Mode, PlannedDays, DeliveryTimeDays, Delay

## Core Logic

For every order:

1. Check warehouses with available stock.
2. Calculate distance from warehouse to customer.
3. Select transport mode based on quantity and priority.
4. Estimate transport cost.
5. Predict delivery delay probability.
6. Add SLA and warehouse-load penalties.
7. Select the warehouse with the lowest recommendation score.
8. Reduce inventory after allocation.

## Output

The project generates:

- `outputs/allocation_results.csv`
- `outputs/inventory_after_allocation.csv`

## Next Advanced Upgrade

This project can be extended into a full Vehicle Routing Problem solution using Google OR-Tools with:

- vehicle capacity constraints
- delivery time windows
- multi-order batching
- route sequencing
- driver/vehicle availability

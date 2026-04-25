from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

PRIORITY_WEIGHT = {"High": 0.85, "Medium": 1.0, "Low": 1.15}
MODE_CAPACITY = {"MiniTruck": 40, "Truck": 90, "Express": 60}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return round(2 * radius * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def load_data(data_dir: Path = DATA_DIR) -> dict[str, pd.DataFrame]:
    return {
        "orders": pd.read_csv(data_dir / "orders.csv", parse_dates=["OrderDate", "DeliveryDate"]),
        "warehouses": pd.read_csv(data_dir / "warehouses.csv"),
        "inventory": pd.read_csv(data_dir / "inventory.csv"),
        "transport": pd.read_csv(data_dir / "transport.csv"),
        "dispatch_history": pd.read_csv(data_dir / "dispatch_history.csv"),
    }


def choose_transport_mode(qty: int, transport: pd.DataFrame, priority: str) -> pd.Series:
    possible = transport[transport["Mode"].map(MODE_CAPACITY) >= qty].copy()
    if possible.empty:
        possible = transport[transport["Mode"].eq("Truck")].copy()
    if priority == "High" and "Express" in set(possible["Mode"]):
        return possible[possible["Mode"].eq("Express")].iloc[0]
    return possible.sort_values("CostPerKm").iloc[0]


def predict_delay_probability(distance_km: float, qty: int, priority: str, mode: str, planned_days: int, sla_days: int) -> float:
    risk = 0.10
    risk += min(distance_km / 2000, 0.35)
    risk += min(qty / 250, 0.20)
    risk += 0.15 if priority == "High" else 0.08 if priority == "Medium" else 0.03
    risk += 0.10 if mode == "Truck" and distance_km > 900 else 0
    risk += 0.15 if planned_days > sla_days else 0
    return round(min(max(risk, 0.02), 0.95), 3)


def allocate_orders(data: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    orders = data["orders"].copy()
    warehouses = data["warehouses"].copy()
    inventory = data["inventory"].copy()
    transport = data["transport"].copy()
    allocations = []
    inventory_remaining = inventory.copy()
    daily_load = {wid: 0 for wid in warehouses["WarehouseID"]}

    priority_rank = {"High": 1, "Medium": 2, "Low": 3}
    orders["PriorityRank"] = orders["Priority"].map(priority_rank).fillna(9)

    for _, order in orders.sort_values(["PriorityRank", "DeliveryDate"]).iterrows():
        candidates = []
        available_stock = inventory_remaining[
            (inventory_remaining["Product"] == order["Product"]) &
            (inventory_remaining["Stock"] >= order["Qty"])
        ]
        for _, inv in available_stock.iterrows():
            wh = warehouses[warehouses["WarehouseID"] == inv["WarehouseID"]].iloc[0]
            if daily_load[wh["WarehouseID"]] + order["Qty"] > wh["MaxDailyDispatch"]:
                continue
            mode = choose_transport_mode(int(order["Qty"]), transport, str(order["Priority"]))
            distance = haversine_km(wh["Latitude"], wh["Longitude"], order["Latitude"], order["Longitude"])
            planned_days = max(1, math.ceil(distance / (mode["AvgSpeedKmph"] * 9)))
            sla_days = max(1, (order["DeliveryDate"] - order["OrderDate"]).days)
            transport_cost = distance * mode["CostPerKm"] + mode["HandlingCost"]
            delay_prob = predict_delay_probability(distance, int(order["Qty"]), str(order["Priority"]), str(mode["Mode"]), planned_days, sla_days)
            sla_penalty = max(0, planned_days - sla_days) * 5000
            load_penalty = (daily_load[wh["WarehouseID"]] / wh["MaxDailyDispatch"]) * 3000
            score = (transport_cost + sla_penalty + load_penalty + delay_prob * 10000) * PRIORITY_WEIGHT.get(order["Priority"], 1.0)
            candidates.append({
                "OrderID": order["OrderID"], "Customer": order["Customer"], "CustomerLocation": order["Location"],
                "Product": order["Product"], "Qty": order["Qty"], "Priority": order["Priority"],
                "WarehouseID": wh["WarehouseID"], "WarehouseName": wh["WarehouseName"], "WarehouseLocation": wh["Location"],
                "Mode": mode["Mode"], "DistanceKm": distance, "PlannedDays": planned_days, "SLADays": sla_days,
                "TransportCost": round(transport_cost, 2), "DelayRiskPct": round(delay_prob * 100, 1),
                "RecommendationScore": round(score, 2),
                "SLAStatus": "At Risk" if planned_days > sla_days or delay_prob >= 0.55 else "On Track",
            })
        if not candidates:
            allocations.append({
                "OrderID": order["OrderID"], "Customer": order["Customer"], "CustomerLocation": order["Location"],
                "Product": order["Product"], "Qty": order["Qty"], "Priority": order["Priority"],
                "WarehouseID": None, "WarehouseName": "No feasible warehouse", "WarehouseLocation": None,
                "Mode": None, "DistanceKm": np.nan, "PlannedDays": np.nan, "SLADays": (order["DeliveryDate"] - order["OrderDate"]).days,
                "TransportCost": np.nan, "DelayRiskPct": np.nan, "RecommendationScore": np.nan, "SLAStatus": "Unfulfilled",
            })
            continue
        best = sorted(candidates, key=lambda x: x["RecommendationScore"])[0]
        allocations.append(best)
        mask = (inventory_remaining["WarehouseID"] == best["WarehouseID"]) & (inventory_remaining["Product"] == best["Product"])
        inventory_remaining.loc[mask, "Stock"] -= best["Qty"]
        daily_load[best["WarehouseID"]] += int(best["Qty"])

    allocation_df = pd.DataFrame(allocations)
    allocation_df.to_csv(OUTPUT_DIR / "allocation_results.csv", index=False)
    inventory_remaining.to_csv(OUTPUT_DIR / "inventory_after_allocation.csv", index=False)
    return allocation_df, inventory_remaining


def summarize_results(allocation_df: pd.DataFrame) -> dict[str, float]:
    fulfilled = allocation_df[allocation_df["SLAStatus"] != "Unfulfilled"]
    return {
        "Total Orders": int(len(allocation_df)),
        "Fulfilled Orders": int(len(fulfilled)),
        "At Risk Orders": int((allocation_df["SLAStatus"] == "At Risk").sum()),
        "Optimized Cost": round(float(fulfilled["TransportCost"].sum()), 2),
        "Average Delay Risk %": round(float(fulfilled["DelayRiskPct"].mean()), 2) if not fulfilled.empty else 0,
    }


if __name__ == "__main__":
    data = load_data()
    allocation, _ = allocate_orders(data)
    print(allocation.to_string(index=False))
    print("\nSummary:")
    for key, value in summarize_results(allocation).items():
        print(f"{key}: {value}")

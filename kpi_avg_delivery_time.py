#!/usr/bin/env python3
import argparse
import numpy as np
import pandas as pd
from math import radians, sin, cos, sqrt, atan2

R_EARTH_KM = 6371.0
SPEED_KMH = {"bike": 15.0, "motorbike": 25.0, "car": 30.0}
PICKUP_SERVICE_MIN = 3.0
DROPOFF_SERVICE_MIN = 2.0

def haversine_km(lat1, lon1, lat2, lon2) -> float:
    lat1, lon1, lat2, lon2 = map(radians, [float(lat1), float(lon1), float(lat2), float(lon2)])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    return R_EARTH_KM * (2 * atan2(sqrt(a), sqrt(1-a)))

def hhmmss_to_min(t: str) -> float:
    h, m, s = map(int, t.split(":"))
    return (h*3600 + m*60 + s) / 60.0

def build_points(orders: pd.DataFrame):
    # point id: pickup(i)=i, drop(i)=n+i
    n = len(orders)
    all_lat = np.concatenate([orders["pickup_lat"].to_numpy(float), orders["dropoff_lat"].to_numpy(float)])
    all_lng = np.concatenate([orders["pickup_lng"].to_numpy(float), orders["dropoff_lng"].to_numpy(float)])
    return all_lat, all_lng

def simulate_sequence(
    seq_point_ids,
    order_indices_in_route,
    orders,
    courier_row,
):
    n = len(orders)
    created = orders["created_time"].apply(hhmmss_to_min).to_numpy(float)
    est_min = None
    if "estimated_delivery_time_min" in orders.columns:
        est_min = orders["estimated_delivery_time_min"].to_numpy(float)
    avail = hhmmss_to_min(str(courier_row["available_from"]))
    vtype = str(courier_row["vehicle_type"]).strip().lower()
    speed = SPEED_KMH.get(vtype, 25.0)

    all_lat, all_lng = build_points(orders)

    def dist(p, q):
        return haversine_km(all_lat[p], all_lng[p], all_lat[q], all_lng[q])

    # start time
    earliest_created = float(np.min(created[list(order_indices_in_route)]))
    t = max(avail, earliest_created)

    # start location -> first stop
    def dist_start(p):
        return haversine_km(
            courier_row["courier_lat"], courier_row["courier_lng"],
            all_lat[p], all_lng[p]
        )

    min_per_km = 60.0 / speed
    picked = set()
    delivery_time_by_order = {}
    total_km = 0.0

    prev = None
    for pid in seq_point_ids:
        leg_km = dist_start(pid) if prev is None else dist(prev, pid)
        total_km += leg_km
        t += leg_km * min_per_km

        if pid < n:
            o = pid
            if t < created[o]:
                t = created[o]
            t += PICKUP_SERVICE_MIN
            picked.add(o)
        else:
            o = pid - n
            if o not in picked:
                raise ValueError("Precedence violated in sequence")
            t += DROPOFF_SERVICE_MIN
            actual = t - created[o]
            if est_min is not None:
                actual = max(actual, float(est_min[o]))
            delivery_time_by_order[o] = actual
        prev = pid

    return delivery_time_by_order, total_km

def parse_route_sequence(seq_str: str, order_id_to_idx: dict, n_orders: int):
    # sequence format: "P(DOH-0001) -> D(DOH-0001) -> ..."
    tokens = [x.strip() for x in str(seq_str).split("->")]
    out = []
    orders_in_route = set()
    for tok in tokens:
        if tok.startswith("P(") and tok.endswith(")"):
            oid = tok[2:-1]
            i = order_id_to_idx[oid]
            out.append(i)
            orders_in_route.add(i)
        elif tok.startswith("D(") and tok.endswith(")"):
            oid = tok[2:-1]
            i = order_id_to_idx[oid]
            out.append(n_orders + i)
            orders_in_route.add(i)
        else:
            raise ValueError(f"Unrecognized stop token: {tok}")
    return out, tuple(sorted(orders_in_route))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orders", required=True)
    ap.add_argument("--couriers", required=True)
    ap.add_argument("--assignment", required=True)
    args = ap.parse_args()

    orders = pd.read_csv(args.orders)
    couriers = pd.read_csv(args.couriers)
    assign = pd.read_csv(args.assignment)

    n = len(orders)
    order_id_to_idx = {oid: i for i, oid in enumerate(orders["order_id"].astype(str).tolist())}
    courier_id_to_row = {cid: couriers.iloc[i] for i, cid in enumerate(couriers["courier_id"].astype(str).tolist())}

    delivery_times = []
    # Detect schema:
    # (A) per-route assignment: has 'sequence' and 'orders'
    # (B) per-order assignment: has 'order_id' and 'assigned_courier_id'
    if "sequence" in assign.columns and "orders" in assign.columns:
        for _, r in assign.iterrows():
            courier = courier_id_to_row[str(r["courier_id"])]
            seq, orders_in_route = parse_route_sequence(r["sequence"], order_id_to_idx, n)
            dt_by_order, _ = simulate_sequence(seq, orders_in_route, orders, courier)
            delivery_times.extend(list(dt_by_order.values()))
    else:
        # per-order 1-to-1: simulate Start->P(i)->D(i)
        if "assigned_courier_id" not in assign.columns:
            raise ValueError("Per-order assignment file must have 'assigned_courier_id'")
        for _, r in assign.iterrows():
            i = order_id_to_idx[str(r["order_id"])]
            courier = courier_id_to_row[str(r["assigned_courier_id"])]
            seq = [i, n + i]
            dt_by_order, _ = simulate_sequence(seq, (i,), orders, courier)
            delivery_times.append(dt_by_order[i])

    delivery_times = np.array(delivery_times, dtype=float)
    print("=== KPI: Average Delivery Time ===")
    print(f"orders_count: {len(delivery_times)}")
    print(f"mean_delivery_min: {delivery_times.mean():.6f}")
    print(f"median_delivery_min: {np.median(delivery_times):.6f}")

if __name__ == "__main__":
    main()

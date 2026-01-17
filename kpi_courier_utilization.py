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
    a = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    return R_EARTH_KM * (2 * atan2(sqrt(a), sqrt(1-a)))

def hhmmss_to_min(t: str) -> float:
    h, m, s = map(int, t.split(":"))
    return (h*3600 + m*60 + s)/60.0

def build_points(orders: pd.DataFrame):
    n = len(orders)
    all_lat = np.concatenate([orders["pickup_lat"].to_numpy(float), orders["dropoff_lat"].to_numpy(float)])
    all_lng = np.concatenate([orders["pickup_lng"].to_numpy(float), orders["dropoff_lng"].to_numpy(float)])
    return all_lat, all_lng

def parse_route_sequence(seq_str: str, order_id_to_idx: dict, n_orders: int):
    tokens = [x.strip() for x in str(seq_str).split("->")]
    seq = []
    orders_in_route = set()
    for tok in tokens:
        if tok.startswith("P(") and tok.endswith(")"):
            oid = tok[2:-1]
            i = order_id_to_idx[oid]
            seq.append(i)
            orders_in_route.add(i)
        elif tok.startswith("D(") and tok.endswith(")"):
            oid = tok[2:-1]
            i = order_id_to_idx[oid]
            seq.append(n_orders + i)
            orders_in_route.add(i)
        else:
            raise ValueError(f"Bad token: {tok}")
    return seq, tuple(sorted(orders_in_route))

def simulate_route_active_time_min(seq_point_ids, orders_in_route, orders, courier_row):
    n = len(orders)
    created = orders["created_time"].apply(hhmmss_to_min).to_numpy(float)
    avail = hhmmss_to_min(str(courier_row["available_from"]))
    vtype = str(courier_row["vehicle_type"]).strip().lower()
    speed = SPEED_KMH.get(vtype, 25.0)

    all_lat, all_lng = build_points(orders)

    def dist(p, q):
        return haversine_km(all_lat[p], all_lng[p], all_lat[q], all_lng[q])

    def dist_start(p):
        return haversine_km(courier_row["courier_lat"], courier_row["courier_lng"], all_lat[p], all_lng[p])

    earliest_created = float(np.min(created[list(orders_in_route)]))
    t0 = max(avail, earliest_created)
    t = t0
    min_per_km = 60.0 / speed

    picked = set()
    prev = None
    for pid in seq_point_ids:
        leg_km = dist_start(pid) if prev is None else dist(prev, pid)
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
                raise ValueError("Precedence violated")
            t += DROPOFF_SERVICE_MIN
        prev = pid

    active = t - t0
    return float(active)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orders", required=True)
    ap.add_argument("--couriers", required=True)
    ap.add_argument("--assignment", required=True)
    ap.add_argument("--horizon_buffer_min", type=float, default=30.0)  # buffer after last order
    args = ap.parse_args()

    orders = pd.read_csv(args.orders)
    couriers = pd.read_csv(args.couriers)
    assign = pd.read_csv(args.assignment)

    n = len(orders)
    order_id_to_idx = {oid: i for i, oid in enumerate(orders["order_id"].astype(str).tolist())}
    courier_id_to_row = {cid: couriers.iloc[i] for i, cid in enumerate(couriers["courier_id"].astype(str).tolist())}

    created_min = orders["created_time"].apply(hhmmss_to_min).to_numpy(float)
    horizon = (created_min.max() - created_min.min()) + float(args.horizon_buffer_min)

    used_couriers = set()
    active_times = []
    order_count = 0

    if "sequence" in assign.columns and "orders" in assign.columns:
        for _, r in assign.iterrows():
            cid = str(r["courier_id"])
            courier = courier_id_to_row[cid]
            seq, orders_in_route = parse_route_sequence(r["sequence"], order_id_to_idx, n)
            used_couriers.add(cid)
            active = simulate_route_active_time_min(seq, orders_in_route, orders, courier)
            active_times.append(active)
            order_count += len(orders_in_route)
    else:
        if "assigned_courier_id" not in assign.columns:
            raise ValueError("Per-order assignment requires 'assigned_courier_id'")
        for _, r in assign.iterrows():
            cid = str(r["assigned_courier_id"])
            courier = courier_id_to_row[cid]
            oi = order_id_to_idx[str(r["order_id"])]
            seq = [oi, n + oi]
            used_couriers.add(cid)
            active = simulate_route_active_time_min(seq, (oi,), orders, courier)
            active_times.append(active)
            order_count += 1

    used = len(used_couriers)
    active_times = np.array(active_times, dtype=float)

    orders_per_used = order_count / used if used > 0 else 0.0
    avg_active = active_times.mean() if len(active_times) else 0.0
    util = (active_times.sum() / (used * horizon)) if used > 0 else 0.0
    idle_fraction = 1.0 - util if used > 0 else 1.0

    print("=== KPI: Courier Utilization ===")
    print(f"couriers_used: {used}")
    print(f"orders_served: {order_count}")
    print(f"orders_per_used_courier: {orders_per_used:.6f}")
    print(f"avg_route_active_min: {avg_active:.6f}")
    print(f"horizon_min: {horizon:.6f}")
    print(f"active_time_fraction: {util:.6f}")
    print(f"idle_fraction: {idle_fraction:.6f}")

if __name__ == "__main__":
    main()

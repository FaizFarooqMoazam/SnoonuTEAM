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
    a = (sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2)
    return R_EARTH_KM * (2 * atan2(sqrt(a), sqrt(1-a)))

def build_points(orders: pd.DataFrame):
    n = len(orders)
    all_lat = np.concatenate([orders["pickup_lat"].to_numpy(float), orders["dropoff_lat"].to_numpy(float)])
    all_lng = np.concatenate([orders["pickup_lng"].to_numpy(float), orders["dropoff_lng"].to_numpy(float)])
    return all_lat, all_lng

def parse_route_sequence(seq_str: str, order_id_to_idx: dict, n_orders: int):
    tokens = [x.strip() for x in str(seq_str).split("->")]
    seq = []
    for tok in tokens:
        if tok.startswith("P(") and tok.endswith(")"):
            oid = tok[2:-1]
            i = order_id_to_idx[oid]
            seq.append(i)
        elif tok.startswith("D(") and tok.endswith(")"):
            oid = tok[2:-1]
            i = order_id_to_idx[oid]
            seq.append(n_orders + i)
        else:
            raise ValueError(f"Bad token: {tok}")
    return seq

def route_distance_km(seq_point_ids, orders, courier_row):
    n = len(orders)
    all_lat, all_lng = build_points(orders)

    def dist(p, q):
        return haversine_km(all_lat[p], all_lng[p], all_lat[q], all_lng[q])

    def dist_start(p):
        return haversine_km(
            courier_row["courier_lat"], courier_row["courier_lng"],
            all_lat[p], all_lng[p]
        )

    total = 0.0
    prev = None
    for pid in seq_point_ids:
        total += dist_start(pid) if prev is None else dist(prev, pid)
        prev = pid
    return float(total)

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

    total_km = 0.0

    if "sequence" in assign.columns and "orders" in assign.columns:
        for _, r in assign.iterrows():
            courier = courier_id_to_row[str(r["courier_id"])]
            seq = parse_route_sequence(r["sequence"], order_id_to_idx, n)
            total_km += route_distance_km(seq, orders, courier)
    else:
        if "assigned_courier_id" not in assign.columns:
            raise ValueError("Per-order assignment requires 'assigned_courier_id'")
        for _, r in assign.iterrows():
            oi = order_id_to_idx[str(r["order_id"])]
            courier = courier_id_to_row[str(r["assigned_courier_id"])]
            seq = [oi, n + oi]  # Start->Pickup->Drop
            total_km += route_distance_km(seq, orders, courier)

    print("=== KPI: Total Distance Traveled ===")
    print(f"total_km: {total_km:.6f}")
    print(f"km_per_order: {total_km/len(orders):.6f}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Exact (optimal) multi-order batching assignment via MILP (set partitioning).

This is designed for the Snoonu Doha hackathon datasets.

Key idea
--------
1) Generate candidate batches (routes) of size 1..MAX_BATCH_SIZE using simple geo+time rules.
2) For each feasible (courier, batch), compute the *best* pickup/drop sequence (exact for that batch)
   by enumerating all precedence-feasible permutations.
3) Solve an exact MILP that chooses one route per courier (or none) such that:
     - every order is covered exactly once
     - each courier is used at most once
   minimizing total cost.

"Optimal" guarantee
-------------------
The solver returns a *globally optimal* solution for the MILP model as written (solved by HiGHS
through scipy.optimize.milp). If you widen candidate generation enough to include all batches
up to MAX_BATCH_SIZE, the solution is optimal under those constraints.

Outputs
-------
- Prints a courier -> orders mapping, plus per-route stop sequence.
- Writes a CSV with assignments and route details.

Dependencies: pandas, numpy, scipy (HiGHS via scipy.optimize.milp).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional

import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint
from scipy.sparse import csr_matrix


# -----------------------------
# Config (tuneable)
# -----------------------------
SPEED_KMH = {
    "bike": 15.0,
    "motorbike": 25.0,
    "car": 30.0,
}

PICKUP_SERVICE_MIN = 3.0
DROPOFF_SERVICE_MIN = 2.0

# Candidate batch generation
MAX_BATCH_SIZE = 3                # 2 or 3 is usually tractable; 4 increases route permutations a lot.
TIME_WINDOW_MIN = 5.0             # orders must be created within this window to batch
PICKUP_RADIUS_KM = 0.7            # pickups must be within this radius to batch
DROPOFF_RADIUS_KM = 1.2           # dropoffs must be within this radius to batch
MAX_BATCHES_TOTAL = 1200          # safety cap (avoid exploding candidate counts)

# Route feasibility / freshness guardrails
MAX_LATE_MIN = 10.0               # disallow routes where any order is > (ETA_est + MAX_LATE_MIN)

# Objective weights
ALPHA_KM = 0.15                   # weight per km (in "minutes" units)
BETA_LATE = 4.0                   # penalty per minute late vs estimated_delivery_time_min
GAMMA_MAX = 0.3                   # weight on max delivery time within a route (proxy tail risk)


# -----------------------------
# Geometry + time helpers
# -----------------------------
R_EARTH_KM = 6371.0


def hhmmss_to_min(t: str) -> float:
    h, m, s = map(int, t.split(":"))
    return (h * 3600 + m * 60 + s) / 60.0


def haversine_matrix(lat: np.ndarray, lng: np.ndarray) -> np.ndarray:
    """All-pairs Haversine distances in km for points (lat[i],lng[i])."""
    lat = np.asarray(lat, dtype=float)
    lng = np.asarray(lng, dtype=float)
    lat1 = np.radians(lat)[:, None]
    lat2 = np.radians(lat)[None, :]
    lon1 = np.radians(lng)[:, None]
    lon2 = np.radians(lng)[None, :]

    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * (np.sin(dlon / 2.0) ** 2)
    c = 2.0 * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))
    return R_EARTH_KM * c


def haversine_point_to_points(lat0: float, lng0: float, lat: np.ndarray, lng: np.ndarray) -> np.ndarray:
    """Haversine distances in km from one point to many points."""
    lat = np.asarray(lat, dtype=float)
    lng = np.asarray(lng, dtype=float)
    lat0r = np.radians(lat0)
    lon0r = np.radians(lng0)
    latr = np.radians(lat)
    lonr = np.radians(lng)

    dlat = latr - lat0r
    dlon = lonr - lon0r
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat0r) * np.cos(latr) * (np.sin(dlon / 2.0) ** 2)
    c = 2.0 * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))
    return R_EARTH_KM * c


# -----------------------------
# Route enumeration + evaluation
# -----------------------------
def generate_precedence_sequences(batch_orders: Tuple[int, ...], n_orders: int) -> List[Tuple[int, ...]]:
    """
    Generate all precedence-feasible sequences for a batch.
    Point IDs:
      pickup(i) = i
      drop(i)   = n_orders + i
    """
    orders = list(batch_orders)
    picked = set()
    dropped = set()
    seq: List[int] = []
    out: List[Tuple[int, ...]] = []

    def backtrack():
        if len(seq) == 2 * len(orders):
            out.append(tuple(seq))
            return

        # pick any not-yet-picked pickup
        for o in orders:
            if o not in picked:
                picked.add(o)
                seq.append(o)  # pickup id
                backtrack()
                seq.pop()
                picked.remove(o)

        # drop any picked but not dropped
        for o in orders:
            if o in picked and o not in dropped:
                dropped.add(o)
                seq.append(n_orders + o)  # drop id
                backtrack()
                seq.pop()
                dropped.remove(o)

    backtrack()
    return out


@dataclass
class RouteEval:
    cost: float
    sum_delivery_min: float
    max_delivery_min: float
    late_total_min: float
    total_km: float
    sequence: Tuple[int, ...]
    delivery_times: Dict[int, float]


def evaluate_sequence(
    seq: Tuple[int, ...],
    batch_orders: Tuple[int, ...],
    n_orders: int,
    created_min: np.ndarray,
    est_min: np.ndarray,
    courier_available_min: float,
    speed_kmh: float,
    start_to_points_km: np.ndarray,
    points_dist_km: np.ndarray,
) -> Optional[RouteEval]:
    """Simulate time along a sequence; return RouteEval if feasible under guardrails."""
    earliest_created = float(np.min(created_min[list(batch_orders)]))
    t = max(float(courier_available_min), earliest_created)

    factor_min_per_km = 60.0 / float(speed_kmh)

    picked = set()
    delivery_times: Dict[int, float] = {}

    total_km = 0.0
    prev_pid: Optional[int] = None

    for pid in seq:
        # travel
        if prev_pid is None:
            dist_km = float(start_to_points_km[pid])
        else:
            dist_km = float(points_dist_km[prev_pid, pid])

        total_km += dist_km
        t += dist_km * factor_min_per_km

        if pid < n_orders:
            o = pid
            # release time (created_time)
            if t < float(created_min[o]):
                t = float(created_min[o])
            t += PICKUP_SERVICE_MIN
            picked.add(o)
        else:
            o = pid - n_orders
            if o not in picked:
                return None  # precedence violated
            t += DROPOFF_SERVICE_MIN
            delivery_times[o] = t - float(created_min[o])

        prev_pid = pid

    # Guardrails (freshness)
    max_delivery = max(delivery_times.values())
    # lateness vs estimated
    late_total = 0.0
    for o in batch_orders:
        late = max(0.0, float(delivery_times[o]) - float(est_min[o]))
        late_total += late
        if late > MAX_LATE_MIN:
            return None

    sum_delivery = float(sum(delivery_times.values()))

    # Objective
    cost = (
        sum_delivery
        + BETA_LATE * late_total
        + GAMMA_MAX * max_delivery
        + ALPHA_KM * total_km
    )

    return RouteEval(
        cost=float(cost),
        sum_delivery_min=float(sum_delivery),
        max_delivery_min=float(max_delivery),
        late_total_min=float(late_total),
        total_km=float(total_km),
        sequence=tuple(seq),
        delivery_times=delivery_times,
    )


# -----------------------------
# Candidate batches
# -----------------------------
def generate_candidate_batches(
    created_min: np.ndarray,
    pickup_dist_km: np.ndarray,
    drop_dist_km: np.ndarray,
    max_batch_size: int,
) -> List[Tuple[int, ...]]:
    """Generate candidate batches of orders using geo+time overlap rules."""
    n = len(created_min)

    batches: List[Tuple[int, ...]] = []

    # Singles
    for i in range(n):
        batches.append((i,))

    # Neighbors for pairs
    neighbor_sets: List[set] = [set() for _ in range(n)]

    if max_batch_size >= 2:
        for i in range(n):
            for j in range(i + 1, n):
                if abs(float(created_min[i]) - float(created_min[j])) > TIME_WINDOW_MIN:
                    continue
                if float(pickup_dist_km[i, j]) > PICKUP_RADIUS_KM:
                    continue
                if float(drop_dist_km[i, j]) > DROPOFF_RADIUS_KM:
                    continue
                batches.append((i, j))
                neighbor_sets[i].add(j)
                neighbor_sets[j].add(i)

    if max_batch_size >= 3:
        # Triples: i<j<k where (i,j), (i,k), (j,k) are all valid pairs
        triples = set()
        for i in range(n):
            for j in sorted([x for x in neighbor_sets[i] if x > i]):
                common = neighbor_sets[i].intersection(neighbor_sets[j])
                for k in [x for x in common if x > j]:
                    triples.add((i, j, k))
        batches.extend(sorted(triples))

    if max_batch_size >= 4:
        # Optional: quadruples (can explode). Keep very conservative.
        quads = set()
        for i in range(n):
            for j in sorted([x for x in neighbor_sets[i] if x > i]):
                for k in sorted([x for x in neighbor_sets[i].intersection(neighbor_sets[j]) if x > j]):
                    common3 = neighbor_sets[i].intersection(neighbor_sets[j]).intersection(neighbor_sets[k])
                    for l in [x for x in common3 if x > k]:
                        quads.add((i, j, k, l))
        # cap
        quads_list = sorted(quads)[:200]
        batches.extend(quads_list)

    # Safety cap
    if len(batches) > MAX_BATCHES_TOTAL:
        singles = [b for b in batches if len(b) == 1]
        others = [b for b in batches if len(b) > 1]
        others = sorted(others, key=lambda x: (len(x), x))
        batches = singles + others[: (MAX_BATCHES_TOTAL - len(singles))]

    return batches


# -----------------------------
# MILP model build + solve
# -----------------------------
@dataclass
class VarInfo:
    courier_idx: int
    batch_idx: int


def solve_optimal_batched_assignment(orders: pd.DataFrame, couriers: pd.DataFrame) -> pd.DataFrame:
    """Return a DataFrame describing the chosen optimal courier->batch assignment."""

    required_orders = [
        "order_id", "created_time",
        "pickup_lat", "pickup_lng",
        "dropoff_lat", "dropoff_lng",
        "estimated_delivery_time_min",
    ]
    required_couriers = [
        "courier_id", "available_from",
        "courier_lat", "courier_lng",
        "vehicle_type", "bundle_capacity",
    ]
    for c in required_orders:
        if c not in orders.columns:
            raise ValueError(f"Orders CSV missing column: {c}")
    for c in required_couriers:
        if c not in couriers.columns:
            raise ValueError(f"Couriers CSV missing column: {c}")

    orders = orders.copy().reset_index(drop=True)
    couriers = couriers.copy().reset_index(drop=True)

    n_orders = len(orders)
    n_couriers = len(couriers)

    created_min = orders["created_time"].apply(hhmmss_to_min).to_numpy(dtype=float)
    est_min = orders["estimated_delivery_time_min"].to_numpy(dtype=float)

    # Points: all pickups then all drops
    p_lat = orders["pickup_lat"].to_numpy(dtype=float)
    p_lng = orders["pickup_lng"].to_numpy(dtype=float)
    d_lat = orders["dropoff_lat"].to_numpy(dtype=float)
    d_lng = orders["dropoff_lng"].to_numpy(dtype=float)

    all_lat = np.concatenate([p_lat, d_lat])
    all_lng = np.concatenate([p_lng, d_lng])

    # Precompute distances
    pickup_dist_km = haversine_matrix(p_lat, p_lng)
    drop_dist_km = haversine_matrix(d_lat, d_lng)
    points_dist_km = haversine_matrix(all_lat, all_lng)  # (2n,2n)

    # Candidate batches
    batches = generate_candidate_batches(created_min, pickup_dist_km, drop_dist_km, MAX_BATCH_SIZE)

    # Precompute all precedence-feasible sequences per batch (shared across couriers)
    batch_sequences: List[List[Tuple[int, ...]]] = []
    for b in batches:
        seqs = generate_precedence_sequences(b, n_orders)
        batch_sequences.append(seqs)

    # Build MILP variables: one var per feasible (courier, batch) pair
    costs: List[float] = []
    var_infos: List[VarInfo] = []
    var_best_route: List[RouteEval] = []

    courier_available = couriers["available_from"].apply(hhmmss_to_min).to_numpy(dtype=float)
    courier_lat = couriers["courier_lat"].to_numpy(dtype=float)
    courier_lng = couriers["courier_lng"].to_numpy(dtype=float)
    courier_vehicle = couriers["vehicle_type"].astype(str).str.strip().str.lower().to_list()
    courier_capacity = couriers["bundle_capacity"].to_numpy(dtype=int)

    for c_idx in range(n_couriers):
        vtype = courier_vehicle[c_idx]
        if vtype not in SPEED_KMH:
            raise ValueError(f"Unknown vehicle_type '{vtype}' for courier {couriers.loc[c_idx, 'courier_id']}")
        speed = float(SPEED_KMH[vtype])

        start_to_points_km = haversine_point_to_points(
            courier_lat[c_idx], courier_lng[c_idx], all_lat, all_lng
        )

        for b_idx, batch in enumerate(batches):
            if len(batch) > int(courier_capacity[c_idx]):
                continue

            best: Optional[RouteEval] = None
            for seq in batch_sequences[b_idx]:
                ev = evaluate_sequence(
                    seq=seq,
                    batch_orders=batch,
                    n_orders=n_orders,
                    created_min=created_min,
                    est_min=est_min,
                    courier_available_min=float(courier_available[c_idx]),
                    speed_kmh=speed,
                    start_to_points_km=start_to_points_km,
                    points_dist_km=points_dist_km,
                )
                if ev is None:
                    continue
                if best is None or ev.cost < best.cost:
                    best = ev

            if best is None:
                continue

            var_infos.append(VarInfo(courier_idx=c_idx, batch_idx=b_idx))
            costs.append(best.cost)
            var_best_route.append(best)

    n_vars = len(costs)
    if n_vars == 0:
        raise RuntimeError("No feasible courier-batch variables were generated.")

    c_vec = np.array(costs, dtype=float)

    # Constraints:
    # 1) Each order covered exactly once
    # 2) Each courier used at most once

    rows = []
    cols = []
    data = []

    # Order cover constraints (n_orders rows)
    for var_idx, info in enumerate(var_infos):
        batch = batches[info.batch_idx]
        for o in batch:
            rows.append(o)
            cols.append(var_idx)
            data.append(1.0)

    # Courier constraints appended after orders
    courier_row_offset = n_orders
    for var_idx, info in enumerate(var_infos):
        r = courier_row_offset + info.courier_idx
        rows.append(r)
        cols.append(var_idx)
        data.append(1.0)

    A = csr_matrix((data, (rows, cols)), shape=(n_orders + n_couriers, n_vars))

    lb = np.concatenate([
        np.ones(n_orders),             # each order exactly once
        -np.inf * np.ones(n_couriers)  # courier lower bound
    ])
    ub = np.concatenate([
        np.ones(n_orders),             # each order exactly once
        np.ones(n_couriers)            # each courier at most one route
    ])

    constraints = LinearConstraint(A, lb, ub)

    integrality = np.ones(n_vars, dtype=int)  # integer vars
    bounds = (0.0, 1.0)                       # binary via bounds + integrality

    res = milp(c=c_vec, constraints=constraints, integrality=integrality, bounds=bounds)

    if res.status != 0:
        raise RuntimeError(f"MILP did not solve to optimality. status={res.status}, message={res.message}")

    x = res.x
    chosen = np.where(x > 0.5)[0].tolist()

    # Build output assignment
    rows_out = []
    for var_idx in chosen:
        info = var_infos[var_idx]
        c_idx = info.courier_idx
        b_idx = info.batch_idx
        batch = batches[b_idx]
        ev = var_best_route[var_idx]

        stops = []
        for pid in ev.sequence:
            if pid < n_orders:
                stops.append(f"P({orders.loc[pid, 'order_id']})")
            else:
                o = pid - n_orders
                stops.append(f"D({orders.loc[o, 'order_id']})")

        rows_out.append({
            "courier_id": couriers.loc[c_idx, "courier_id"],
            "vehicle_type": couriers.loc[c_idx, "vehicle_type"],
            "bundle_capacity": int(couriers.loc[c_idx, "bundle_capacity"]),
            "orders": ";".join([orders.loc[o, "order_id"] for o in batch]),
            "batch_size": len(batch),
            "sequence": " -> ".join(stops),
            "cost": ev.cost,
            "sum_delivery_min": ev.sum_delivery_min,
            "max_delivery_min": ev.max_delivery_min,
            "late_total_min": ev.late_total_min,
            "total_km": ev.total_km,
        })

    out = pd.DataFrame(rows_out)
    if out.empty:
        raise RuntimeError("Solver returned no chosen routes (unexpected with equality order constraints).")

    # Sanity checks: each order exactly once
    covered = []
    for s in out["orders"].tolist():
        covered.extend(s.split(";"))
    if len(covered) != len(set(covered)):
        raise RuntimeError("Some orders were assigned more than once.")
    if len(set(covered)) != n_orders:
        missing = set(orders["order_id"].tolist()) - set(covered)
        raise RuntimeError(f"Some orders were not assigned: {sorted(missing)}")

    out = out.sort_values(["batch_size", "max_delivery_min"], ascending=[False, False]).reset_index(drop=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orders", type=str, default="doha_test_orders_50.csv")
    ap.add_argument("--couriers", type=str, default="doha_couriers_50.csv")
    ap.add_argument("--out", type=str, default="optimal_batched_assignment.csv")
    args = ap.parse_args()

    orders = pd.read_csv(args.orders)
    couriers = pd.read_csv(args.couriers)

    assignment = solve_optimal_batched_assignment(orders, couriers)

    total_km = assignment["total_km"].sum()
    mean_delivery = assignment["sum_delivery_min"].sum() / len(orders)
    max_delivery = assignment["max_delivery_min"].max()
    used_couriers = assignment.shape[0]
    mean_batch = assignment["batch_size"].mean()

    print("\n=== Optimal batched assignment (MILP, exact) ===")
    print(f"Orders: {len(orders)} | Couriers: {len(couriers)}")
    print(f"Routes used: {used_couriers} | Mean batch size: {mean_batch:.3f}")
    print(f"Mean delivery minutes (avg over orders): {mean_delivery:.3f}")
    print(f"Worst (max) delivery minutes among routes: {max_delivery:.3f}")
    print(f"Total km (deadhead+linehaul+intra-route): {total_km:.3f}")

    print("\nTop 10 routes (largest batches / worst max delivery first):")
    print(assignment.head(10).to_string(index=False))

    assignment.to_csv(args.out, index=False)
    print(f"\nSaved: {args.out}")


if __name__ == "__main__":
    main()

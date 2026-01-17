import numpy as np
import pandas as pd

from dispatch_ml.synth import add_synthetic_columns
from dispatch_ml.demand import compute_demand_index
from dispatch_ml.batching import feasible_batches
from dispatch_ml.models import (
    heuristic_batch_score,
    featurize_batch,
    train_ridge_model,
)
from dispatch_ml.routing import best_sequence_for_batch
from kpi_avg_delivery_time import simulate_sequence
from kpi_courier_utilization import (
    simulate_route_active_time_min,
)


def recommend_for_courier(
    orders_df: pd.DataFrame,
    couriers_df: pd.DataFrame,
    courier_id: str,
    model=None,
    allow_batching: bool = True,
    max_candidates: int = 30,
    heuristic_weights: dict | None = None,
):
    """
    Recommend which orders a courier should take and in which sequence.

    Returns:
        {
            "courier_id": ...,
            "orders": [...],
            "sequence": "P(order)->D(order)->..."
        }
    """

    courier_row = couriers_df[
        couriers_df["courier_id"] == courier_id
    ].iloc[0]

    # --- Synthetic features ---
    orders_df = add_synthetic_columns(orders_df)

    # --- Demand signal ---
    demand_index = compute_demand_index(
        orders_df,
        couriers_df,
        now_time=courier_row["available_from"],
    )

    # --- Candidate batches ---
    if allow_batching:
        batches = feasible_batches(
            orders_df, courier_row
        )
    else:
        batches = [
            [oid]
            for oid in orders_df["order_id"]
        ]

    # Subsample for speed
    if len(batches) > max_candidates:
        rng = np.random.default_rng(0)
        idx = rng.choice(
            len(batches), size=max_candidates, replace=False
        )
        batches = [batches[i] for i in idx]

    # --- Score batches ---
    scored = []
    for batch in batches:
        if model is None:
            score = heuristic_batch_score(
                orders_df,
                batch,
                demand_index,
                courier_row,
                **(heuristic_weights or {}),
            )
        else:
            feats = featurize_batch(
                orders_df, batch, demand_index, courier_row
            ).reshape(1, -1)
            score = model.predict(feats)[0]

        scored.append((score, batch))

    scored.sort(key=lambda x: x[0])
    best_batch = scored[0][1]

    # --- Routing ---
    seq = best_sequence_for_batch(
        orders_df, courier_row, best_batch
    )

    # Serialize sequence
    seq_str = " -> ".join(
        f"{k}({oid})" for k, oid in seq
    )

    return {
        "courier_id": courier_id,
        "orders": best_batch,
        "sequence": seq_str,
    }


def train_learned_model(
    orders_df: pd.DataFrame,
    couriers_df: pd.DataFrame,
    courier_id: str,
    n_samples: int = 200,
):
    """
    Train a ridge model to minimize a balanced KPI score.
    """

    courier_row = couriers_df[
        couriers_df["courier_id"] == courier_id
    ].iloc[0]

    orders_df = add_synthetic_columns(orders_df)
    demand_index = compute_demand_index(
        orders_df,
        couriers_df,
        now_time=courier_row["available_from"],
    )

    orders_kpi = orders_df.copy()
    orders_kpi["created_time"] = pd.to_datetime(
        orders_kpi["created_time"], format="%H:%M:%S"
    ).dt.strftime("%H:%M:%S")
    order_id_to_idx = {
        oid: i
        for i, oid in enumerate(
            orders_kpi["order_id"].astype(str).tolist()
        )
    }

    def batch_kpis(batch):
        seq = best_sequence_for_batch(
            orders_kpi, courier_row, batch
        )
        n = len(orders_kpi)
        seq_point_ids = []
        orders_in_route = set()
        for kind, oid in seq:
            i = order_id_to_idx[str(oid)]
            orders_in_route.add(i)
            seq_point_ids.append(
                i if kind == "P" else n + i
            )

        delivery_time_by_order, total_km = (
            simulate_sequence(
                seq_point_ids,
                tuple(sorted(orders_in_route)),
                orders_kpi,
                courier_row,
            )
        )
        arr = np.array(
            list(delivery_time_by_order.values()),
            dtype=float,
        )
        avg_delivery = float(arr.mean())
        p95_delivery = float(
            np.percentile(arr, 95)
        )
        active_time = float(
            simulate_route_active_time_min(
                seq_point_ids,
                tuple(sorted(orders_in_route)),
                orders_kpi,
                courier_row,
            )
        )
        return avg_delivery, p95_delivery, float(total_km), active_time

    batches = feasible_batches(
        orders_df, courier_row
    )

    rng = np.random.default_rng(0)
    sample_size = min(len(batches), n_samples)
    idx = rng.choice(len(batches), size=sample_size, replace=False)
    batches = [batches[i] for i in idx]

    X = []
    metrics = []

    for batch in batches:
        X.append(
            featurize_batch(
                orders_df, batch, demand_index, courier_row
            )
        )
        metrics.append(batch_kpis(batch))

    X = np.vstack(X)
    metrics = np.array(metrics, dtype=float)

    mins = metrics.min(axis=0)
    maxs = metrics.max(axis=0)
    ranges = np.where(
        (maxs - mins) < 1e-9, 1.0, maxs - mins
    )
    norm = (metrics - mins) / ranges

    avg_norm = norm[:, 0]
    p95_norm = norm[:, 1]
    dist_norm = norm[:, 2]
    util_norm = norm[:, 3]

    y = avg_norm + p95_norm + dist_norm + (1.0 - util_norm)

    return train_ridge_model(X, y)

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


def recommend_for_courier(
    orders_df: pd.DataFrame,
    couriers_df: pd.DataFrame,
    courier_id: str,
    model=None,
    allow_batching: bool = True,
    max_candidates: int = 30,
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
    Train a ridge model to imitate the heuristic scorer.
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

    batches = feasible_batches(
        orders_df, courier_row
    )

    rng = np.random.default_rng(0)
    sample_size = min(len(batches), n_samples)
    idx = rng.choice(len(batches), size=sample_size, replace=False)
    batches = [batches[i] for i in idx]

    X = []
    y = []

    for batch in batches:
        X.append(
            featurize_batch(
                orders_df, batch, demand_index, courier_row
            )
        )
        y.append(
            heuristic_batch_score(
                orders_df,
                batch,
                demand_index,
                courier_row,
            )
        )

    X = np.vstack(X)
    y = np.array(y)

    return train_ridge_model(X, y)

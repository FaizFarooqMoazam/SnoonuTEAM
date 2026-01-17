import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

from dispatch_ml.routing import best_sequence_for_batch
from kpi_avg_delivery_time import haversine_km, simulate_sequence

from dispatch_ml.batching import batch_mixup_risk


def _kpi_batch_metrics(orders_df, batch, courier_row):
    orders_kpi = orders_df.copy().reset_index(drop=True)
    orders_kpi["created_time"] = pd.to_datetime(
        orders_kpi["created_time"], format="%H:%M:%S"
    ).dt.strftime("%H:%M:%S")

    order_id_to_idx = {
        oid: i
        for i, oid in enumerate(
            orders_kpi["order_id"].astype(str).tolist()
        )
    }

    seq = best_sequence_for_batch(
        orders_kpi, courier_row, batch
    )

    n = len(orders_kpi)
    seq_point_ids = []
    orders_in_route = set()
    for kind, oid in seq:
        i = order_id_to_idx[str(oid)]
        orders_in_route.add(i)
        seq_point_ids.append(i if kind == "P" else n + i)

    first_kind, first_oid = seq[0]
    first_idx = order_id_to_idx[str(first_oid)]
    if first_kind == "P":
        first_lat = orders_kpi.iloc[first_idx]["pickup_lat"]
        first_lng = orders_kpi.iloc[first_idx]["pickup_lng"]
    else:
        first_lat = orders_kpi.iloc[first_idx]["dropoff_lat"]
        first_lng = orders_kpi.iloc[first_idx]["dropoff_lng"]

    deadhead_km = haversine_km(
        courier_row["courier_lat"],
        courier_row["courier_lng"],
        first_lat,
        first_lng,
    )

    delivery_time_by_order, total_km = simulate_sequence(
        seq_point_ids,
        tuple(sorted(orders_in_route)),
        orders_kpi,
        courier_row,
    )

    return (
        float(total_km),
        float(sum(delivery_time_by_order.values())),
        float(deadhead_km),
    )


def heuristic_batch_score(
    orders_df,
    batch,
    demand_index,
    courier_row,
    w_dist=1.0,
    w_time=1.0,
    w_deadhead=0.5,
    w_risk=2.0,
    w_demand=1.5,
):
    """
    Lower score = better batch.
    """
    dist_cost, time_pen, deadhead_km = _kpi_batch_metrics(
        orders_df, batch, courier_row
    )
    risk_pen = batch_mixup_risk(orders_df, batch)

    demand_reward = np.mean(
        demand_index[
            orders_df["order_id"].isin(batch)
        ]
    )

    score = (
        w_dist * dist_cost
        + w_time * time_pen
        + w_deadhead * deadhead_km
        + w_risk * risk_pen
        - w_demand * demand_reward
    )

    return score


def featurize_batch(
    orders_df, batch, demand_index, courier_row
):
    """
    Convert a batch into numeric features.
    """
    rows = orders_df.set_index("order_id").loc[batch]

    dist_cost, time_pen, deadhead_km = _kpi_batch_metrics(
        orders_df, batch, courier_row
    )

    features = [
        len(batch),
        dist_cost,
        time_pen,
        deadhead_km,
        batch_mixup_risk(orders_df, batch),
        rows["order_total_qar"].sum(),
        np.mean(
            demand_index[
                orders_df["order_id"].isin(batch)
            ]
        ),
    ]

    return np.array(features, dtype=float)


def train_ridge_model(X, y, alpha=1.0):
    """
    Train a ridge regression model.
    """
    model = Ridge(alpha=alpha)
    model.fit(X, y)
    return model

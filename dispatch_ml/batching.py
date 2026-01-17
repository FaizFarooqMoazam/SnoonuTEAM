import itertools
import numpy as np

from dispatch_ml.distance import road_distance_km


def feasible_batches(
    orders_df,
    courier_row,
    max_batch_size: int | None = None,
):
    """
    Generate all feasible order batches for a courier
    subject to bundle capacity.
    """
    capacity = (
        max_batch_size
        if max_batch_size is not None
        else int(courier_row["bundle_capacity"])
    )

    order_ids = list(orders_df["order_id"])

    batches = []
    for k in range(1, capacity + 1):
        for combo in itertools.combinations(order_ids, k):
            batches.append(list(combo))

    return batches


def batch_distance_cost(orders_df, batch):
    """
    Approximate distance cost of batching by summing
    pairwise pickup + dropoff distances.
    """
    if len(batch) == 1:
        return 0.0

    rows = orders_df.set_index("order_id").loc[batch]

    cost = 0.0
    for i in range(len(rows) - 1):
        # pickup-to-pickup
        cost += road_distance_km(
            rows.iloc[i]["pickup_lat"],
            rows.iloc[i]["pickup_lng"],
            rows.iloc[i + 1]["pickup_lat"],
            rows.iloc[i + 1]["pickup_lng"],
        )
        # dropoff-to-dropoff
        cost += road_distance_km(
            rows.iloc[i]["dropoff_lat"],
            rows.iloc[i]["dropoff_lng"],
            rows.iloc[i + 1]["dropoff_lat"],
            rows.iloc[i + 1]["dropoff_lng"],
        )

    return cost


def batch_time_penalty(orders_df, batch):
    """
    Penalize batches with large ready-time spreads.
    """
    if len(batch) == 1:
        return 0.0

    rows = orders_df.set_index("order_id").loc[batch]
    ready_times = rows["ready_time"]

    spread_min = (
        ready_times.max() - ready_times.min()
    ).total_seconds() / 60

    return spread_min


def batch_mixup_risk(orders_df, batch):
    """
    Mixup risk grows super-linearly with batch size
    and order value.
    """
    rows = orders_df.set_index("order_id").loc[batch]

    base_risk = rows["base_mixup_risk"].sum()
    size_multiplier = 1.0 + 0.3 * (len(batch) - 1)

    return base_risk * size_multiplier

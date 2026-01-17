import numpy as np
import pandas as pd


def add_synthetic_columns(
    orders: pd.DataFrame,
    seed: int = 42,
    min_prep: int = 5,
    max_prep: int = 20,
):
    """
    Adds synthetic but realistic columns needed for batching / ML experiments.

    New columns:
    - prep_time_min
    - ready_time
    - order_total_qar
    - items_count
    - base_mixup_risk
    """

    rng = np.random.default_rng(seed)
    orders = orders.copy()

    # --- Prep time (restaurant preparation) ---
    orders["prep_time_min"] = rng.integers(
        min_prep, max_prep + 1, size=len(orders)
    )

    # --- Ready time ---
    orders["created_time"] = pd.to_datetime(
        orders["created_time"], format="%H:%M:%S"
    )
    orders["ready_time"] = orders["created_time"] + pd.to_timedelta(
        orders["prep_time_min"], unit="m"
    )

    # --- Order value (QAR) ---
    # Right-skewed: many small orders, few large ones
    orders["order_total_qar"] = (
        rng.gamma(shape=2.0, scale=25.0, size=len(orders)) + 20
    ).round(2)

    # --- Item count ---
    orders["items_count"] = rng.integers(1, 7, size=len(orders))

    # --- Base mixup risk ---
    # Increases with item count and order value
    orders["base_mixup_risk"] = (
        0.05
        + 0.02 * orders["items_count"]
        + 0.001 * orders["order_total_qar"]
    ).clip(0, 0.5)

    return orders

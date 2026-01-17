import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN


def _get_coord_columns(df, lat_candidates, lng_candidates, label):
    lat_col = next((c for c in lat_candidates if c in df.columns), None)
    lng_col = next((c for c in lng_candidates if c in df.columns), None)
    if lat_col is None or lng_col is None:
        raise KeyError(
            f"{label} missing lat/lng columns. Expected one of "
            f"{lat_candidates} and {lng_candidates}."
        )
    return lat_col, lng_col


def _to_seconds(value):
    if hasattr(value, "dt"):
        dt = pd.to_datetime(value, format="%H:%M:%S", errors="coerce")
        dt = dt.fillna(pd.to_datetime(value, errors="coerce"))
        return (
            dt.dt.hour * 3600
            + dt.dt.minute * 60
            + dt.dt.second
        )
    dt = pd.to_datetime(value, format="%H:%M:%S", errors="coerce")
    if pd.isna(dt):
        dt = pd.to_datetime(value, errors="coerce")
    return int(dt.hour * 3600 + dt.minute * 60 + dt.second)


def compute_demand_index(
    orders_df,
    couriers_df,
    eps_km: float = 2.0,
    min_samples: int = 3,
    now_time: str | None = None,
):
    """
    Computes a demand index for each order's dropoff location.

    demand_index ~ (# orders in region) / (# couriers near region)

    Regions are formed dynamically using DBSCAN over dropoff points.
    """

    order_lat_col, order_lng_col = _get_coord_columns(
        orders_df,
        ("dropoff_lat", "lat"),
        ("dropoff_lng", "lng"),
        "orders_df",
    )
    courier_lat_col, courier_lng_col = _get_coord_columns(
        couriers_df,
        ("courier_lat", "lat"),
        ("courier_lng", "lng"),
        "couriers_df",
    )

    if now_time is not None and "created_time" in orders_df.columns:
        created_sec = _to_seconds(orders_df["created_time"])
        now_sec = _to_seconds(now_time)
        active_mask = created_sec <= now_sec
        active_orders = orders_df[active_mask]
    else:
        active_mask = None
        active_orders = orders_df

    if len(active_orders) == 0:
        return np.zeros(len(orders_df))

    # Dropoff coordinates
    X = active_orders[[order_lat_col, order_lng_col]].values

    # Rough lat/lng -> km conversion for clustering scale
    kms_per_degree = 111.0
    eps_deg = eps_km / kms_per_degree

    clustering = DBSCAN(
        eps=eps_deg, min_samples=min_samples
    ).fit(X)

    labels = clustering.labels_
    active_orders = active_orders.copy()
    active_orders["demand_cluster"] = labels

    demand_index = np.zeros(len(orders_df))

    for label in set(labels):
        if label == -1:
            continue
        order_mask = active_orders["demand_cluster"] == label
        region_orders = active_orders[order_mask]

        # Couriers near the region centroid
        centroid_lat = region_orders[order_lat_col].mean()
        centroid_lng = region_orders[order_lng_col].mean()

        dists = (
            (couriers_df[courier_lat_col] - centroid_lat) ** 2
            + (couriers_df[courier_lng_col] - centroid_lng) ** 2
        ) ** 0.5

        nearby_couriers = (dists < eps_deg).sum()

        demand_index[region_orders.index] = (
            len(region_orders) / max(nearby_couriers, 1)
        )

    return demand_index

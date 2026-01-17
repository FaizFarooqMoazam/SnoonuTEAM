import pandas as pd
import numpy as np

from kpi_avg_delivery_time import (
    simulate_sequence,
    parse_route_sequence,
)
from kpi_total_distance import route_distance_km
from kpi_courier_utilization import simulate_route_active_time_min


def evaluate_assignment_df(
    assignments: pd.DataFrame,
    orders: pd.DataFrame,
    couriers: pd.DataFrame,
):
    """
    Evaluate a dispatch assignment using hackathon KPI primitives.

    Returns a dict with:
        - avg_delivery_time_min
        - p95_delivery_time_min
        - total_distance_km
        - fleet_utilization
    """
    orders = orders.copy()
    couriers = couriers.copy()
    assignments = assignments.copy()

    # Ensure time parsing
    orders["created_time"] = pd.to_datetime(
        orders["created_time"], format="%H:%M:%S"
    ).dt.strftime("%H:%M:%S")

    delivery_times = []
    distances = []
    active_times = []

    n = len(orders)
    order_id_to_idx = {
        oid: i
        for i, oid in enumerate(
            orders["order_id"].astype(str).tolist()
        )
    }
    courier_id_to_row = {
        cid: couriers.iloc[i]
        for i, cid in enumerate(
            couriers["courier_id"].astype(str).tolist()
        )
    }

    if "sequence" in assignments.columns:
        # Evaluate each courier route
        for _, row in assignments.iterrows():
            courier = courier_id_to_row[
                str(row["courier_id"])
            ]
            seq, orders_in_route = parse_route_sequence(
                row["sequence"], order_id_to_idx, n
            )

            dt_by_order, _ = simulate_sequence(
                seq, orders_in_route, orders, courier
            )
            delivery_times.extend(
                list(dt_by_order.values())
            )

            distances.append(
                route_distance_km(seq, orders, courier)
            )

            active_times.append(
                simulate_route_active_time_min(
                    seq, orders_in_route, orders, courier
                )
            )
    else:
        if "assigned_courier_id" not in assignments.columns:
            raise ValueError(
                "Assignment file must include 'sequence' or "
                "'assigned_courier_id'."
            )
        for _, row in assignments.iterrows():
            i = order_id_to_idx[str(row["order_id"])]
            courier = courier_id_to_row[
                str(row["assigned_courier_id"])
            ]
            seq = [i, n + i]
            dt_by_order, _ = simulate_sequence(
                seq, (i,), orders, courier
            )
            delivery_times.append(dt_by_order[i])
            distances.append(
                route_distance_km(seq, orders, courier)
            )
            active_times.append(
                simulate_route_active_time_min(
                    seq, (i,), orders, courier
                )
            )

    return {
        "avg_delivery_time_min": float(
            np.mean(delivery_times)
        ),
        "p95_delivery_time_min": float(
            np.percentile(delivery_times, 95)
        ),
        "total_distance_km": float(
            np.sum(distances)
        ),
        "fleet_utilization": float(
            np.sum(active_times)
            / (len(couriers) * 60)
        ),
    }


def evaluate_assignment(
    assignment_csv: str,
    orders_csv: str,
    couriers_csv: str,
):
    """
    Evaluate a dispatch assignment using hackathon KPI primitives.

    Parameters
    ----------
    assignment_csv : str
        Path to assignment_*.csv
    orders_csv : str
        Path to doha_test_orders_50.csv
    couriers_csv : str
        Path to doha_couriers_50.csv
    """
    orders = pd.read_csv(orders_csv)
    couriers = pd.read_csv(couriers_csv)
    assignments = pd.read_csv(assignment_csv)
    return evaluate_assignment_df(assignments, orders, couriers)

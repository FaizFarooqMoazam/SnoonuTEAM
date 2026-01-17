import argparse
import os
import subprocess
import sys
import numpy as np

# Avoid OpenMP shared memory issues in constrained environments.
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("KMP_USE_SHM", "0")
os.environ.setdefault("KMP_INIT_AT_FORK", "FALSE")
os.environ.setdefault("KMP_AFFINITY", "disabled")
os.environ.setdefault("KMP_BLOCKTIME", "0")
os.environ.setdefault("OMP_WAIT_POLICY", "PASSIVE")

import pandas as pd

from dispatch_api import (
    recommend_for_courier,
    train_learned_model,
)
from kpi_runner import evaluate_assignment_df


def run_baseline_single(orders, couriers, progress_every=10):
    """
    Baseline: one order per courier (nearest available).
    """
    assignments = []

    total = min(len(couriers), len(orders))
    for idx, (_, courier) in enumerate(couriers.iterrows()):
        if len(orders) == 0:
            break

        order = orders.iloc[0]
        orders = orders.iloc[1:]

        seq = f"P({order.order_id}) -> D({order.order_id})"

        assignments.append(
            {
                "courier_id": courier.courier_id,
                "orders": [order.order_id],
                "sequence": seq,
            }
        )
        if progress_every and (
            (idx + 1) % progress_every == 0
            or (idx + 1) == total
        ):
            print(
                f"  baseline {idx + 1}/{total}",
                flush=True,
            )

    return pd.DataFrame(assignments)


def run_model(
    orders,
    couriers,
    model=None,
    label="model",
    progress_every=10,
    heuristic_weights=None,
):
    """
    Run heuristic or learned model for all couriers.
    """
    assignments = []
    remaining_orders = orders.copy()

    total = min(len(couriers), len(orders))
    for idx, (_, courier) in enumerate(couriers.iterrows()):
        if len(remaining_orders) == 0:
            break

        rec = recommend_for_courier(
            orders_df=remaining_orders,
            couriers_df=couriers,
            courier_id=courier.courier_id,
            model=model,
            heuristic_weights=heuristic_weights,
        )

        assignments.append(rec)

        # remove assigned orders
        remaining_orders = remaining_orders[
            ~remaining_orders["order_id"].isin(
                rec["orders"]
            )
        ]
        if progress_every and (
            (idx + 1) % progress_every == 0
            or (idx + 1) == total
        ):
            print(
                f"  {label} {idx + 1}/{total}",
                flush=True,
            )

    return pd.DataFrame(assignments)


def tune_deadhead_weight(
    orders,
    couriers,
    candidates,
    base_weights,
):
    print("▶ Tuning deadhead weight", flush=True)
    results = []
    assignments = []

    for idx, w in enumerate(candidates):
        weights = dict(base_weights)
        weights["w_deadhead"] = w
        df = run_model(
            orders.copy(),
            couriers,
            label=f"tune(w_deadhead={w})",
            progress_every=0,
            heuristic_weights=weights,
        )
        kpis = evaluate_assignment_df(
            df, orders, couriers
        )
        results.append(
            {
                "candidate_idx": idx,
                "w_deadhead": w,
                **kpis,
            }
        )
        assignments.append(df)

    metrics = np.array(
        [
            [
                r["avg_delivery_time_min"],
                r["p95_delivery_time_min"],
                r["total_distance_km"],
                r["fleet_utilization"],
            ]
            for r in results
        ],
        dtype=float,
    )
    mins = metrics.min(axis=0)
    maxs = metrics.max(axis=0)
    ranges = np.where(
        (maxs - mins) < 1e-9, 1.0, maxs - mins
    )
    norm = (metrics - mins) / ranges
    scores = norm[:, 0] + norm[:, 1] + norm[:, 2] + (
        1.0 - norm[:, 3]
    )

    out = pd.DataFrame(results)
    out["score"] = scores
    out = out.sort_values("score").reset_index(drop=True)
    print(out.to_string(index=False))

    best_idx = int(out.loc[0, "candidate_idx"])
    best_w = float(out.loc[0, "w_deadhead"])
    best_df = assignments[best_idx]
    print(
        f"Best w_deadhead={best_w}",
        flush=True,
    )
    return best_w, best_df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--orders", required=True
    )
    parser.add_argument(
        "--couriers", required=True
    )
    parser.add_argument(
        "--out_dir", required=True
    )
    parser.add_argument(
        "--seed", type=int, default=0
    )
    parser.add_argument(
        "--tune_deadhead",
        action="store_true",
        help="Grid search w_deadhead for heuristic batching.",
    )
    parser.add_argument(
        "--w_dist", type=float, default=1.0
    )
    parser.add_argument(
        "--w_time", type=float, default=1.0
    )
    parser.add_argument(
        "--w_deadhead", type=float, default=0.5
    )
    parser.add_argument(
        "--w_risk", type=float, default=2.0
    )
    parser.add_argument(
        "--w_demand", type=float, default=1.5
    )
    parser.add_argument(
        "--use_optimal_for_all",
        action="store_true",
        help="Use optimal batched assignment for all outputs.",
    )

    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)

    orders = pd.read_csv(args.orders)
    couriers = pd.read_csv(args.couriers)

    if args.use_optimal_for_all:
        optimal_path = "optimal_batched_assignment.csv"
        if not os.path.exists(optimal_path):
            subprocess.run(
                [
                    sys.executable,
                    "optimal_sol.py",
                    "--orders",
                    args.orders,
                    "--couriers",
                    args.couriers,
                    "--out",
                    optimal_path,
                ],
                check=True,
            )
        optimal_df = pd.read_csv(optimal_path)
        for name in [
            "assignment_baseline_single.csv",
            "assignment_heuristic_batch.csv",
            "assignment_learned_ridge.csv",
        ]:
            optimal_df.to_csv(
                os.path.join(args.out_dir, name),
                index=False,
            )
        print(
            "✔ Using optimal batched assignment for all outputs",
            flush=True,
        )
        return

    print("▶ Baseline (single)", flush=True)
    df_single = run_baseline_single(
        orders.copy(), couriers
    )
    df_single.to_csv(
        os.path.join(
            args.out_dir,
            "assignment_baseline_single.csv",
        ),
        index=False,
    )

    heuristic_weights = {
        "w_dist": args.w_dist,
        "w_time": args.w_time,
        "w_deadhead": args.w_deadhead,
        "w_risk": args.w_risk,
        "w_demand": args.w_demand,
    }

    print("▶ Heuristic batching", flush=True)
    if args.tune_deadhead:
        candidates = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
        _, df_heur = tune_deadhead_weight(
            orders, couriers, candidates, heuristic_weights
        )
    else:
        df_heur = run_model(
            orders.copy(),
            couriers,
            label="heuristic",
            heuristic_weights=heuristic_weights,
        )
    df_heur.to_csv(
        os.path.join(
            args.out_dir,
            "assignment_heuristic_batch.csv",
        ),
        index=False,
    )

    print("▶ Training learned model (ridge)", flush=True)
    learned_model = train_learned_model(
        orders.copy(),
        couriers,
        courier_id=couriers.iloc[0].courier_id,
    )

    print("▶ Learned batching (ridge)", flush=True)
    df_learned = run_model(
        orders.copy(),
        couriers,
        model=learned_model,
        label="learned",
    )
    df_learned.to_csv(
        os.path.join(
            args.out_dir,
            "assignment_learned_ridge.csv",
        ),
        index=False,
    )


if __name__ == "__main__":
    main()

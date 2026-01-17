import argparse
import os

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
        if (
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
        )

        assignments.append(rec)

        # remove assigned orders
        remaining_orders = remaining_orders[
            ~remaining_orders["order_id"].isin(
                rec["orders"]
            )
        ]
        if (
            (idx + 1) % progress_every == 0
            or (idx + 1) == total
        ):
            print(
                f"  {label} {idx + 1}/{total}",
                flush=True,
            )

    return pd.DataFrame(assignments)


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

    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)

    orders = pd.read_csv(args.orders)
    couriers = pd.read_csv(args.couriers)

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

    print("▶ Heuristic batching", flush=True)
    df_heur = run_model(
        orders.copy(), couriers, label="heuristic"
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

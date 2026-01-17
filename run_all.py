import os
import subprocess

# Ensure Matplotlib and fontconfig caches are writable.
root_dir = os.path.dirname(__file__) or "."
cache_dir = os.path.join(root_dir, ".cache")
mpl_cache = os.path.join(cache_dir, "mpl")
os.makedirs(mpl_cache, exist_ok=True)
os.environ.setdefault("XDG_CACHE_HOME", cache_dir)
os.environ.setdefault("MPLCONFIGDIR", mpl_cache)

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
os.environ.setdefault("PYTHONUNBUFFERED", "1")

import pandas as pd
import matplotlib.pyplot as plt
from kpi_runner import evaluate_assignment

ORDERS = "doha_test_orders_50.csv"
COURIERS = "doha_couriers_50.csv"
OUT_DIR = "out"

print("▶ Running dispatch experiments...")
subprocess.run(
    [
        "python",
        "run_dispatch_experiments.py",
        "--orders",
        ORDERS,
        "--couriers",
        COURIERS,
        "--out_dir",
        OUT_DIR,
    ],
    check=True,
    env=os.environ.copy(),
)

print("✔ Dispatch complete")

models = {
    "Greedy 1-by-1": f"{OUT_DIR}/assignment_baseline_single.csv",
    "Heuristic Batch": f"{OUT_DIR}/assignment_heuristic_batch.csv",
    "Learned Batch (Ridge)": f"{OUT_DIR}/assignment_learned_ridge.csv",
    "Optimal 1-to-1": "optimal_1to1_assignment.csv",
    "Optimal Batch (MILP)": "optimal_batched_assignment.csv",
}

rows = []
print("▶ Evaluating KPIs...")
for name, path in models.items():
    print(f"  - {name}")
    kpis = evaluate_assignment(path, ORDERS, COURIERS)
    kpis["model"] = name
    rows.append(kpis)

df = pd.DataFrame(rows)
df["model"] = pd.Categorical(
    df["model"], categories=list(models.keys()), ordered=True
)
df = df.sort_values("model").reset_index(drop=True)

# Equal-weight normalized score: lower is better.
low_metrics = [
    "avg_delivery_time_min",
    "p95_delivery_time_min",
    "total_distance_km",
]
high_metrics = ["fleet_utilization"]

for col in low_metrics + high_metrics:
    lo, hi = df[col].min(), df[col].max()
    if hi - lo < 1e-9:
        df[f"{col}_norm"] = 0.0
    else:
        df[f"{col}_norm"] = (df[col] - lo) / (hi - lo)

df["equal_weight_score"] = (
    df[[f"{c}_norm" for c in low_metrics]].sum(axis=1)
    + (1.0 - df["fleet_utilization_norm"])
)
print("\nKPI Summary:")
print(df.to_string(index=False))

best_row = df.loc[df["equal_weight_score"].idxmin()]
print(
    "\nBest (equal-weight normalized): "
    f"{best_row['model']} | score={best_row['equal_weight_score']:.4f}"
)

print("\n▶ Plotting KPIs...")
metrics = [
    "avg_delivery_time_min",
    "p95_delivery_time_min",
    "total_distance_km",
    "fleet_utilization",
]
for col in metrics:
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(df["model"], df[col])
    ax.set_title(col.replace("_", " ").title())
    ax.set_ylabel(col.replace("_", " "))
    ax.grid(axis="y", alpha=0.25)
    plt.xticks(rotation=20)
    fig.tight_layout()
    plt.show()

import matplotlib
matplotlib.use("Agg")  # headless render (important on servers)

import math
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Dict, Tuple

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter

ORDERS_CSV = "/mnt/data/doha_test_orders_50.csv"
COURIERS_CSV = "/mnt/data/doha_couriers_50.csv"
OUT_GIF = "/mnt/data/doha_dispatch_sim.gif"

# --- Helpers ---
def parse_time(t):
    """Parse HH:MM:SS string OR pandas Series of such strings to datetime (date arbitrary)."""
    if hasattr(t, "astype") and not isinstance(t, str):
        return pd.to_datetime(t, format="%H:%M:%S")
    return datetime.strptime(t, "%H:%M:%S")

def to_seconds(dt, t0):
    return (dt - t0).total_seconds()

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))

SPEED_KMH = {"bike": 15.0, "motorbike": 25.0, "car": 30.0}
PICKUP_SERVICE_MIN = 3.0
DROPOFF_SERVICE_MIN = 2.0

@dataclass
class Segment:
    t0: float
    t1: float
    lat0: float
    lon0: float
    lat1: float
    lon1: float
    label: str
    order_id: Optional[str] = None

@dataclass
class CourierState:
    courier_id: str
    vehicle: str
    available_time: float
    lat: float
    lon: float
    segments: List[Segment]

def travel_time_sec(dist_km, vehicle):
    v = SPEED_KMH.get(vehicle, 25.0)
    return (dist_km / v) * 3600.0

# --- Baseline A dispatch: assign each order to nearest courier who is free when the order arrives ---
def dispatch_baseline_A(orders: pd.DataFrame, couriers: pd.DataFrame):
    orders = orders.copy()
    couriers = couriers.copy()

    # Define simulation time origin
    start0 = min(parse_time(orders["created_time"]).min(),
                 parse_time(couriers["available_from"]).min())

    orders["t_created"] = parse_time(orders["created_time"]).apply(lambda x: to_seconds(x, start0))
    couriers["t_avail"] = parse_time(couriers["available_from"]).apply(lambda x: to_seconds(x, start0))

    orders = orders.sort_values("t_created").reset_index(drop=True)

    states: Dict[str, CourierState] = {}
    for _, r in couriers.iterrows():
        states[r["courier_id"]] = CourierState(
            courier_id=r["courier_id"],
            vehicle=r["vehicle_type"],
            available_time=float(r["t_avail"]),
            lat=float(r["courier_lat"]),
            lon=float(r["courier_lng"]),
            segments=[]
        )

    def assign_order(order_row, courier: CourierState):
        # Start when both are ready
        t_start = max(order_row["t_created"], courier.available_time)

        # Go to pickup
        d1 = haversine_km(courier.lat, courier.lon, order_row["pickup_lat"], order_row["pickup_lng"])
        t1 = t_start + travel_time_sec(d1, courier.vehicle)

        # Pickup service
        t1_service_end = t1 + PICKUP_SERVICE_MIN * 60.0

        # Go to drop
        d2 = haversine_km(order_row["pickup_lat"], order_row["pickup_lng"], order_row["dropoff_lat"], order_row["dropoff_lng"])
        t2 = t1_service_end + travel_time_sec(d2, courier.vehicle)

        # Drop service
        t2_service_end = t2 + DROPOFF_SERVICE_MIN * 60.0

        # Segments for animation (movement only)
        courier.segments.append(Segment(t_start, t1,
                                       courier.lat, courier.lon,
                                       order_row["pickup_lat"], order_row["pickup_lng"],
                                       label="to_pickup", order_id=order_row["order_id"]))
        courier.segments.append(Segment(t1_service_end, t2,
                                       order_row["pickup_lat"], order_row["pickup_lng"],
                                       order_row["dropoff_lat"], order_row["dropoff_lng"],
                                       label="to_drop", order_id=order_row["order_id"]))

        # Update courier state
        courier.available_time = t2_service_end
        courier.lat = float(order_row["dropoff_lat"])
        courier.lon = float(order_row["dropoff_lng"])

    for _, o in orders.iterrows():
        # pick courier: nearest among those that can start soonest at order time
        # simplest: among all, compute effective start time then minimize deadhead distance
        best = None
        best_key = None
        for cid, c in states.items():
            t_start = max(o["t_created"], c.available_time)
            # deadhead from where courier will be at t_start (approx = their last known point)
            d = haversine_km(c.lat, c.lon, o["pickup_lat"], o["pickup_lng"])
            key = (t_start, d)  # prefer earlier start, then shorter deadhead
            if best_key is None or key < best_key:
                best_key = key
                best = c
        assign_order(o, best)

    t_end = max(c.available_time for c in states.values())
    return states, 0.0, t_end

def position_at(segments: List[Segment], t: float, lat0: float, lon0: float):
    if not segments:
        return lat0, lon0, None, "idle"
    for s in segments:
        if s.t0 <= t <= s.t1:
            if s.t1 - s.t0 < 1e-6:
                return s.lat1, s.lon1, s.order_id, s.label
            alpha = (t - s.t0) / (s.t1 - s.t0)
            lat = s.lat0 + alpha * (s.lat1 - s.lat0)
            lon = s.lon0 + alpha * (s.lon1 - s.lon0)
            return lat, lon, s.order_id, s.label
    last = segments[-1]
    return last.lat1, last.lon1, None, "idle"

def main():
    orders = pd.read_csv(ORDERS_CSV)
    couriers = pd.read_csv(COURIERS_CSV)

    states, t0, t1 = dispatch_baseline_A(orders, couriers)

    start_map = {row["courier_id"]:(row["courier_lat"], row["courier_lng"])
                 for _,row in couriers.iterrows()}

    pickup_xy = orders[["pickup_lng","pickup_lat"]].to_numpy()
    drop_xy = orders[["dropoff_lng","dropoff_lat"]].to_numpy()

    all_lats = np.concatenate([orders["pickup_lat"].to_numpy(),
                               orders["dropoff_lat"].to_numpy(),
                               couriers["courier_lat"].to_numpy()])
    all_lngs = np.concatenate([orders["pickup_lng"].to_numpy(),
                               orders["dropoff_lng"].to_numpy(),
                               couriers["courier_lng"].to_numpy()])
    pad_lat = (all_lats.max()-all_lats.min())*0.1
    pad_lng = (all_lngs.max()-all_lngs.min())*0.1

    fig, ax = plt.subplots(figsize=(8,8))
    ax.set_xlim(all_lngs.min()-pad_lng, all_lngs.max()+pad_lng)
    ax.set_ylim(all_lats.min()-pad_lat, all_lats.max()+pad_lat)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Doha Dispatch Simulation (baseline A: nearest available courier)")

    ax.scatter(pickup_xy[:,0], pickup_xy[:,1], marker="^", s=25, alpha=0.5, label="Pickups")
    ax.scatter(drop_xy[:,0], drop_xy[:,1], marker="s", s=25, alpha=0.5, label="Dropoffs")

    courier_ids = list(states.keys())
    courier_scatter = ax.scatter([], [], s=35, alpha=0.9, label="Couriers")
    text = ax.text(0.02, 0.98, "", transform=ax.transAxes, va="top")

    # frame every 30 seconds (faster to render)
    dt = 30.0
    times = np.arange(t0, t1+dt, dt)

    def fmt_clock(sec):
        m = int(sec//60)
        s = int(sec%60)
        return f"t=+{m:02d}:{s:02d}"

    def update(i):
        t = times[i]
        xs, ys = [], []
        active = 0
        for cid in courier_ids:
            st = states[cid]
            slat0, slon0 = start_map[cid]
            lat, lon, oid, status = position_at(st.segments, t, slat0, slon0)
            xs.append(lon); ys.append(lat)
            if oid is not None:
                active += 1
        courier_scatter.set_offsets(np.column_stack([xs, ys]))
        text.set_text(f"{fmt_clock(t)} | active couriers: {active}/{len(courier_ids)}")
        return courier_scatter, text

    ax.legend(loc="lower right")
    anim = FuncAnimation(fig, update, frames=len(times), interval=80, blit=True)
    anim.save(OUT_GIF, writer=PillowWriter(fps=5))
    print(f"Saved GIF to {OUT_GIF}")

if __name__ == "__main__":
    main()

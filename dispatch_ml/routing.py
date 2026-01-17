import itertools
import math

from kpi_avg_delivery_time import SPEED_KMH, haversine_km


def _get_courier_coords(courier_row):
    lat_col = "courier_lat" if "courier_lat" in courier_row else "lat"
    lng_col = "courier_lng" if "courier_lng" in courier_row else "lng"
    if lat_col not in courier_row or lng_col not in courier_row:
        raise KeyError(
            "courier_row missing lat/lng columns. Expected "
            "'courier_lat'/'courier_lng' or 'lat'/'lng'."
        )
    return courier_row[lat_col], courier_row[lng_col]


def sequence_cost(sequence, orders_df, courier_row):
    """
    Compute travel time cost of a pickup/dropoff sequence.
    """
    cur_lat, cur_lng = _get_courier_coords(courier_row)
    vtype = str(courier_row["vehicle_type"]).strip().lower()
    speed_kmh = SPEED_KMH.get(vtype, 25.0)
    min_per_km = 60.0 / float(speed_kmh)

    time = 0.0

    orders = orders_df.set_index("order_id")

    for step in sequence:
        kind, oid = step
        if kind == "P":
            lat = orders.loc[oid]["pickup_lat"]
            lng = orders.loc[oid]["pickup_lng"]
        else:
            lat = orders.loc[oid]["dropoff_lat"]
            lng = orders.loc[oid]["dropoff_lng"]

        time += haversine_km(cur_lat, cur_lng, lat, lng) * min_per_km
        cur_lat, cur_lng = lat, lng

    return time


def best_sequence_for_batch(
    orders_df,
    courier_row,
    batch,
):
    """
    Brute-force best pickup/dropoff order for a batch.
    """

    pickups = [("P", oid) for oid in batch]
    dropoffs = [("D", oid) for oid in batch]

    best_seq = None
    best_cost = math.inf

    # Pickup must occur before its dropoff
    for perm in itertools.permutations(pickups + dropoffs):
        valid = True
        seen_pickups = set()
        for step in perm:
            kind, oid = step
            if kind == "D" and oid not in seen_pickups:
                valid = False
                break
            if kind == "P":
                seen_pickups.add(oid)

        if not valid:
            continue

        cost = sequence_cost(perm, orders_df, courier_row)
        if cost < best_cost:
            best_cost = cost
            best_seq = perm

    return best_seq

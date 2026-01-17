import math
from functools import lru_cache


R_EARTH_KM = 6371.0

# Average courier speed in Doha (km/h)
AVG_SPEED_KMH = 25.0

# Road factor to approximate road distance vs straight line
ROAD_DISTANCE_FACTOR = 1.25


def haversine_km(lat1, lon1, lat2, lon2):
    """
    Great-circle distance between two points on Earth (km).
    """
    lat1, lon1, lat2, lon2 = map(
        math.radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R_EARTH_KM * c


@lru_cache(maxsize=None)
def road_distance_km(lat1, lon1, lat2, lon2):
    """
    Approximate road distance using a fixed multiplier.
    Cached for performance.
    """
    return haversine_km(lat1, lon1, lat2, lon2) * ROAD_DISTANCE_FACTOR


def travel_time_min(lat1, lon1, lat2, lon2):
    """
    Estimated travel time in minutes.
    """
    dist_km = road_distance_km(lat1, lon1, lat2, lon2)
    return (dist_km / AVG_SPEED_KMH) * 60

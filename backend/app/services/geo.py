from math import asin, cos, isfinite, radians, sin, sqrt

EARTH_RADIUS_KM = 6371.0088


def distance_km(
    latitude: float,
    longitude: float,
    source_latitude: float | None,
    source_longitude: float | None,
) -> float | None:
    """Return the straight-line surface distance, or None without valid coordinates."""
    if source_latitude is None or source_longitude is None:
        return None

    for lat, lon in (
        (latitude, longitude),
        (source_latitude, source_longitude),
    ):
        if not (
            isfinite(lat)
            and isfinite(lon)
            and -90 <= lat <= 90
            and -180 <= lon <= 180
        ):
            return None

    lat1, lat2 = radians(latitude), radians(source_latitude)
    delta_lat = lat2 - lat1
    delta_lon = radians(source_longitude - longitude)
    a = sin(delta_lat / 2) ** 2 + (
        cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * asin(sqrt(min(1.0, max(0.0, a))))
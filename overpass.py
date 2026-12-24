import math
import time

import requests

# Public Overpass servers, tried in order. They are free and often busy,
# so we try several before giving up.
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

HEADERS = {
    "User-Agent": "FloodPredictAI/1.0 (academic project)",
    "Accept": "application/json",
}

REQUEST_TIMEOUT = 20  # seconds per server
TOTAL_DEADLINE = 50   # seconds for all attempts together


class OverpassUnavailable(Exception):
    """Raised when no Overpass server returned a usable answer.

    Raising (instead of returning an empty result) keeps Streamlit from
    caching the failure, so the next page load tries again.
    """


def haversine(lat1, lon1, lat2, lon2):
    R = 6371000

    lat1, lon1 = math.radians(lat1), math.radians(lon1)
    lat2, lon2 = math.radians(lat2), math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * R * math.asin(math.sqrt(a))


def _point_to_segment_m(lat, lon, a, b):
    """Shortest distance in metres from a point to the segment a-b.

    Uses a local flat projection, accurate enough within a few km.
    """
    k_lat = 111_320.0
    k_lon = 111_320.0 * math.cos(math.radians(lat))

    ax, ay = (a["lon"] - lon) * k_lon, (a["lat"] - lat) * k_lat
    bx, by = (b["lon"] - lon) * k_lon, (b["lat"] - lat) * k_lat

    dx, dy = bx - ax, by - ay
    seg_len2 = dx * dx + dy * dy

    if seg_len2 == 0:
        return math.hypot(ax, ay)

    # Projection of the origin (our point) onto the segment, clamped to [0, 1]
    t = max(0.0, min(1.0, -(ax * dx + ay * dy) / seg_len2))
    return math.hypot(ax + t * dx, ay + t * dy)


def _distance_to_way(lat, lon, element):
    """Distance from the point to the closest part of a waterway line."""
    geometry = element.get("geometry") or []

    if len(geometry) >= 2:
        return min(
            _point_to_segment_m(lat, lon, geometry[i], geometry[i + 1])
            for i in range(len(geometry) - 1)
        )

    if len(geometry) == 1:
        g = geometry[0]
        return haversine(lat, lon, g["lat"], g["lon"])

    center = element.get("center")
    if center:
        return haversine(lat, lon, center["lat"], center["lon"])

    return None


def get_nearest_river(latitude, longitude, radius=2000):
    """Find the nearest mapped waterway within `radius` metres.

    Returns a dict with distance (m), name, type and status.
    Raises OverpassUnavailable if every server fails.
    """
    query = f"""
    [out:json][timeout:25];
    way["waterway"~"^(river|stream|canal|drain|ditch)$"]
      (around:{radius},{latitude},{longitude});
    out tags geom;
    """

    errors = []
    deadline = time.monotonic() + TOTAL_DEADLINE

    for attempt in range(2):
        for url in OVERPASS_URLS:
            remaining = deadline - time.monotonic()
            if remaining < 3:
                break
            try:
                response = requests.post(
                    url,
                    data={"data": query},
                    headers=HEADERS,
                    timeout=min(REQUEST_TIMEOUT, remaining),
                )

                if response.status_code in (429, 502, 503, 504):
                    errors.append(f"{url}: HTTP {response.status_code}")
                    continue

                response.raise_for_status()
                data = response.json()

            except (requests.exceptions.RequestException, ValueError) as e:
                errors.append(f"{url}: {type(e).__name__}")
                continue

            # Overpass reports server-side timeouts inside a 200 response
            remark = str(data.get("remark", ""))
            if "runtime error" in remark.lower() or "timed out" in remark.lower():
                errors.append(f"{url}: {remark[:80]}")
                continue

            elements = data.get("elements", [])

            if not elements:
                return {
                    "distance": None,
                    "name": None,
                    "type": None,
                    "status": f"No mapped waterways within {radius} m",
                    "source": url,
                }

            nearest, nearest_distance = None, float("inf")
            for element in elements:
                d = _distance_to_way(latitude, longitude, element)
                if d is not None and d < nearest_distance:
                    nearest, nearest_distance = element, d

            if nearest is None:
                errors.append(f"{url}: no geometry in response")
                continue

            tags = nearest.get("tags", {})
            return {
                "distance": round(nearest_distance, 1),
                "name": tags.get("name", "Unnamed waterway"),
                "type": tags.get("waterway", "Unknown"),
                "status": "Success",
                "source": url,
            }

        if attempt == 0 and deadline - time.monotonic() > 5:
            time.sleep(2)  # short pause, then one more round

    raise OverpassUnavailable(
        "All Overpass servers are busy or unreachable. "
        "Reload the page in a minute. Details: " + "; ".join(errors[-4:])
    )

import requests
import math

OVERPASS_URLS = [
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass",
    "https://overpass-api.de/api/interpreter"
]

HEADERS = {
    "User-Agent": "FloodPredictAI/1.0 (academic project)",
    "Accept": "application/json"
}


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


def get_nearest_river(latitude, longitude, radius=2000):

    query = f"""
    [out:json][timeout:25];
    (
      way["waterway"~"river|stream|canal|drain|ditch"]
      (around:{radius},{latitude},{longitude});
    );
    out center;
    """

    for url in OVERPASS_URLS:
        try:
            response = requests.post(
                url,
                data={"data": query},
                headers=HEADERS,
                timeout=60
            )

            if response.status_code in (429, 502, 503, 504):
                continue

            response.raise_for_status()
            data = response.json()

            elements = data.get("elements", [])

            if not elements:
                return {
                    "distance": None,
                    "name": None,
                    "type": None,
                    "status": "No mapped waterways found"
                }

            nearest = None
            nearest_distance = float("inf")

            for element in elements:
                center = element.get("center")

                if not center:
                    continue

                distance = haversine(
                    latitude,
                    longitude,
                    center["lat"],
                    center["lon"]
                )

                if distance < nearest_distance:
                    nearest_distance = distance
                    nearest = element

            if nearest is None:
                continue

            tags = nearest.get("tags", {})

            return {
                "distance": round(nearest_distance, 2),
                "name": tags.get("name", "Unnamed waterway"),
                "type": tags.get("waterway", "Unknown"),
                "status": "Success",
                "source": url
            }

        except requests.exceptions.RequestException:
            continue

        except ValueError:
            continue

    return {
        "distance": None,
        "name": None,
        "type": None,
        "status": "All Overpass endpoints unavailable"
    }


import requests
import math
import statistics


OPEN_METEO_ELEVATION_URL = (
    "https://api.open-meteo.com/v1/elevation"
)


def get_elevation(latitude, longitude):
    """
    Mengambil elevasi satu titik menggunakan Open-Meteo.
    Return: elevasi dalam meter.
    """

    try:
        response = requests.get(
            OPEN_METEO_ELEVATION_URL,
            params={
                "latitude": latitude,
                "longitude": longitude
            },
            timeout=15
        )

        response.raise_for_status()
        data = response.json()

        elevation = data.get("elevation")

        if not elevation or elevation[0] is None:
            return None

        return float(elevation[0])

    except (requests.RequestException, ValueError, TypeError):
        return None


def get_relative_elevation(latitude, longitude):
    """
    Membandingkan elevasi titik yang dipilih dengan
    median elevasi 8 titik di sekitarnya.

    relative_lowland positif:
    lokasi lebih rendah daripada area sekitar.

    relative_lowland negatif:
    lokasi lebih tinggi daripada area sekitar.
    """

    # Jarak antar titik sekitar 100 meter
    lat_offset = 0.001

    lon_offset = (
        0.001 / max(math.cos(math.radians(latitude)), 0.01)
    )

    # Membuat grid 3x3
    coordinates = []

    for lat_step in [-1, 0, 1]:
        for lon_step in [-1, 0, 1]:

            lat = latitude + (lat_step * lat_offset)
            lon = longitude + (lon_step * lon_offset)

            coordinates.append((lat, lon))

    try:
        response = requests.get(
            OPEN_METEO_ELEVATION_URL,
            params={
                "latitude": ",".join(
                    str(lat) for lat, lon in coordinates
                ),
                "longitude": ",".join(
                    str(lon) for lat, lon in coordinates
                )
            },
            timeout=20
        )

        response.raise_for_status()
        data = response.json()

        elevations = data.get("elevation")

        if not elevations or len(elevations) != 9:
            return None

        if any(value is None for value in elevations):
            return None

        # Titik tengah grid adalah lokasi pilihan
        point_elevation = float(elevations[4])

        # Delapan titik di sekitar lokasi
        surrounding_elevations = [
            float(value)
            for i, value in enumerate(elevations)
            if i != 4
        ]

        surrounding_median = statistics.median(
            surrounding_elevations
        )

        # Nilai positif berarti lokasi lebih rendah
        # daripada area sekitarnya
        relative_lowland = (
            surrounding_median - point_elevation
        )

        return {
            "elevation": point_elevation,
            "surrounding_median": surrounding_median,
            "relative_lowland": relative_lowland
        }

    except (
        requests.RequestException,
        ValueError,
        TypeError,
        KeyError
    ):
        return None

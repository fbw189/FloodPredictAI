
import requests
from datetime import datetime


WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def get_weather_data(latitude, longitude):
    """
    Mengambil data cuaca per jam dari Open-Meteo.

    Output:
    - Curah hujan 24 jam ke depan (mm)
    - Curah hujan maksimum per jam (mm/hour)
    - Probabilitas hujan maksimum (%)
    - Kondisi cuaca
    """

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": (
            "precipitation,"
            "precipitation_probability,"
            "temperature_2m,"
            "weather_code"
        ),
        "forecast_days": 2,
        "timezone": "Asia/Jakarta"
    }

    try:
        response = requests.get(
            WEATHER_URL,
            params=params,
            timeout=20
        )

        response.raise_for_status()
        data = response.json()

        hourly = data.get("hourly", {})

        times = hourly.get("time", [])
        precipitation = hourly.get("precipitation", [])
        probability = hourly.get(
            "precipitation_probability", []
        )
        temperatures = hourly.get("temperature_2m", [])
        weather_codes = hourly.get("weather_code", [])

        if not times or not precipitation:
            return None

        # Waktu lokal saat ini
        now = datetime.now()

        # Ambil data mulai jam saat ini
        selected_indices = []

        for i, time_string in enumerate(times):
            forecast_time = datetime.fromisoformat(
                time_string
            )

            if forecast_time >= now and len(selected_indices) < 24:
                selected_indices.append(i)

        if not selected_indices:
            return None

        rain_values = [
            precipitation[i]
            for i in selected_indices
        ]

        # Total curah hujan 24 jam ke depan
        rainfall_24h = sum(
            value for value in rain_values
            if value is not None
        )

        # Intensitas hujan tertinggi per jam
        max_hourly_rainfall = max(
            (value for value in rain_values if value is not None),
            default=0
        )

        probability_values = [
            probability[i]
            for i in selected_indices
            if i < len(probability)
            and probability[i] is not None
        ]

        max_rain_probability = (
            max(probability_values)
            if probability_values else None
        )

        temperature_values = [
            temperatures[i]
            for i in selected_indices
            if i < len(temperatures)
            and temperatures[i] is not None
        ]

        average_temperature = (
            sum(temperature_values) / len(temperature_values)
            if temperature_values else None
        )

        # Kondisi cuaca pada jam terdekat
        current_index = selected_indices[0]

        weather_code = (
            weather_codes[current_index]
            if current_index < len(weather_codes)
            else None
        )

        return {
            "rainfall_24h": round(rainfall_24h, 2),
            "max_hourly_rainfall": round(
                max_hourly_rainfall, 2
            ),
            "rain_probability": max_rain_probability,
            "average_temperature": (
                round(average_temperature, 1)
                if average_temperature is not None
                else None
            ),
            "weather_code": weather_code,
            "forecast_start": times[selected_indices[0]],
            "forecast_end": times[selected_indices[-1]]
        }

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError
    ):
        return None


def get_weather_description(weather_code):
    """
    Mengubah WMO weather code menjadi deskripsi bahasa Inggris.
    """

    descriptions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snowfall",
        73: "Moderate snowfall",
        75: "Heavy snowfall",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail"
    }

    return descriptions.get(
        weather_code,
        "Unknown weather condition"
    )

import os
import json
import time
import requests
import streamlit as st
import folium
import requests

from streamlit_folium import st_folium
from dotenv import load_dotenv
from google import genai


# ============================================================
# SETUP
# ============================================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
API_KEY = os.getenv("OPENWEATHER_API_KEY")

client = genai.Client(api_key=api_key)

if not api_key:
    st.error("GEMINI_API_KEY belum ditemukan di file .env")
    st.stop()

if not API_KEY:
    st.error("OPENWEATHER_API_KEY belum ditemukan di file .env")
    st.stop()


# OpenWeather One Call API
URL = "https://api.openweathermap.org/data/2.5/forecast"


# ============================================================
# LOCATION DATA
# ============================================================

# Untuk MVP hanya gunakan beberapa kelurahan di Jakarta

LOCATIONS = {

    "Kemayoran": {
        "lat": -6.1607,
        "lon": 106.8533
    },

    "Kebon Jeruk": {
        "lat": -6.1920,
        "lon": 106.7690
    },

    "Cilandak": {
        "lat": -6.2890,
        "lon": 106.7950
    },

    "Duren Sawit": {
        "lat": -6.2300,
        "lon": 106.9250
    }
}


# ============================================================
# OPENWEATHER FUNCTION
# ============================================================

@st.cache_data(ttl=1800)
def get_openweather_weather(latitude, longitude):
    params = {
        "lat": latitude,
        "lon": longitude,
        "appid": API_KEY,
        "units": "metric",
        "lang": "en"
    }

    for attempt in range(3):
        try:
            response = requests.get(
                URL,
                params=params,
                timeout=(10, 30)
            )

            response.raise_for_status()
            return response.json()

        except requests.exceptions.Timeout:
            if attempt == 2:
                st.error(
                    "Connection to OpenWeather timeout. "
                    "Try checking the internet connection or try again later."
                )
            else:
                time.sleep(2)

        except requests.exceptions.RequestException as e:
            st.error(f"Failed to retrieve data from OpenWeather: {e}")
            return None

    return None

# ============================================================
# PARSE OPENWEATHER DATA
# ============================================================

def extract_forecasts(weather_data):

    if not weather_data:
        return []

    try:

        forecasts = []

        data = weather_data.get("list", [])

        for item in data:

            weather_description = ""

            weather_list = item.get("weather", [])

            if weather_list:
                weather_description = weather_list[0].get(
                    "description",
                    ""
                )

            # Probability of precipitation
            rain_probability = item.get("pop", 0) * 100

            # Rain volume for the last 3 hours
            rain_data = item.get("rain", {})

            rainfall_3h = rain_data.get(
                "3h",
                0
            )

            forecasts.append({

                "datetime": item.get(
                    "dt_txt"
                ),

                "temperature": item.get(
                    "main", {}
                ).get(
                    "temp"
                ),

                "humidity": item.get(
                    "main", {}
                ).get(
                    "humidity"
                ),

                "weather": weather_description,

                "rain_probability": rain_probability,

                "rainfall": rainfall_3h,

                "wind_speed": item.get(
                    "wind", {}
                ).get(
                    "speed"
                ),

                "cloud_cover": item.get(
                    "clouds", {}
                ).get(
                    "all"
                ),

                "visibility": item.get(
                    "visibility"
                )
            })

        return forecasts

    except Exception as e:

        st.error(
            f"Failed to read OpenWeather's data structure: {e}"
        )

        return []


# ============================================================
# FLOOD ANALYSIS
# ============================================================

def analyze_flood_risk(location_name, forecasts):

    if not forecasts:
        return None

    # Ambil 24 jam pertama
    weather_data = forecasts[:24]

    prompt = f"""
You are FloodPredict AI, an AI assistant for
weather-based urban flood risk assessment.

Location:
{location_name}

The following weather forecast data comes ONLY from OpenWeather:

{json.dumps(weather_data, indent=2, ensure_ascii=False)}

Analyze the weather conditions and estimate a
weather-based flood risk assessment.

IMPORTANT:
- Only use the weather data provided.
- Do not invent elevation, drainage,
  river conditions, or historical flood data.
- This is an MVP/prototype.
- Do not claim this is an official flood prediction.

Rainfall represents precipitation volume
over the previous 3 hours and is measured in mm.

Rain probability is measured in percent.

Return ONLY valid JSON:

{{
    "risk_score": 0,
    "risk_level": "LOW",
    "peak_risk_period": "",
    "main_factors": [],
    "recommended_actions": [],
    "explanation": ""
}}

Risk score:
0-30 = LOW
31-60 = MEDIUM
61-80 = HIGH
81-100 = VERY HIGH
"""

    try:

        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt
        )

        result_text = response.text.strip()

        # Remove markdown JSON
        if result_text.startswith("```"):

            result_text = result_text.replace(
                "```json",
                ""
            )

            result_text = result_text.replace(
                "```",
                ""
            )

            result_text = result_text.strip()

        return json.loads(result_text)

    except Exception as e:

        st.error(f"Gemini error: {e}")

        return None


# ============================================================
# MAIN UI
# ============================================================

st.title("🌧️ FloodPredict AI")

st.markdown(
    """
    ### Weather-Based Urban Flood Risk Assessment

    FloodPredict AI automatically retrieves weather forecast 
    data from OpenWeather and uses AI to assess potential flood 
    risks based on current weather conditions.
    """
)


# ============================================================
# LOCATION SELECTION
# ============================================================

st.sidebar.header("📍 Location")

selected_location = st.sidebar.selectbox(
    "Pilih lokasi:",
    list(LOCATIONS.keys())
)

location_info = LOCATIONS[selected_location]

latitude = location_info["lat"]
longitude = location_info["lon"]


# ============================================================
# GET OPENWEATHER DATA
# ============================================================

with st.spinner(
    "Mengambil data cuaca dari OpenWeather..."
):

    weather_data = get_openweather_weather(
        latitude,
        longitude
    )


if weather_data is None:

    st.error(
        "Data OpenWeather tidak berhasil diambil."
    )

    st.stop()


forecasts = extract_forecasts(
    weather_data
)


if not forecasts:

    st.error(
        "Data forecast OpenWeather ditemukan, "
        "tetapi tidak dapat dibaca oleh aplikasi."
    )

    st.stop()


# ============================================================
# MAP
# ============================================================

st.subheader("🗺️ Location")

m = folium.Map(
    location=[
        latitude,
        longitude
    ],
    zoom_start=13
)

folium.Marker(
    [latitude, longitude],
    popup=selected_location,
    tooltip=selected_location,
    icon=folium.Icon(
        icon="cloud",
        prefix="fa"
    )
).add_to(m)

st_folium(
    m,
    width=None,
    height=450
)


# ============================================================
# CURRENT / FIRST FORECAST
# ============================================================

current = forecasts[0]


st.subheader("🌦️ OpenWeather Data")


col1, col2, col3, col4 = st.columns(
    4,
    border=True
)


with col1:

    st.metric(
        "Temperature",
        f"{current['temperature']} °C"
    )


with col2:

    st.metric(
        "Humidity",
        f"{current['humidity']}%"
    )


with col3:

    st.metric(
        "Rain Probability",
        f"{current['rain_probability']:.0f}%"
    )


with col4:

    st.metric(
        "Rainfall (3h)",
        f"{current['rainfall']:.1f} mm"
    )


with st.container(border=True):

    st.write(
        f"**Weather:** {current['weather']}"
    )

    st.write(
        f"**Rain Probability:** "
        f"{current['rain_probability']:.0f}%"
    )

    st.write(
        f"**Rainfall (3h):** "
        f"{current['rainfall']:.1f} mm"
    )


# ============================================================
# FORECAST TABLE
# ============================================================

st.subheader("📅 OpenWeather Forecast")

forecast_table = []


for item in forecasts[:24]:

    forecast_table.append({

        "Time": item["datetime"],

        "Weather": item["weather"],

        "Temperature (°C)": item[
            "temperature"
        ],

        "Humidity (%)": item[
            "humidity"
        ],

        "Rain Probability (%)": round(
            item["rain_probability"],
            1
        ),

        "Rainfall (3h, mm)": round(
            item["rainfall"],
            2
        ),

        "Wind (m/s)": item[
            "wind_speed"
        ],

        "Cloud (%)": item[
            "cloud_cover"
        ]
    })


st.dataframe(
    forecast_table,
    use_container_width=True
)


# ============================================================
# AI ANALYSIS
# ============================================================

st.subheader("🤖 FloodPredict AI Analysis")


if st.button(
    "🔍 Analyze Flood Risk",
    type="primary"
):

    with st.spinner(
        "AI sedang menganalisis data OpenWeather..."
    ):

        result = analyze_flood_risk(
            selected_location,
            forecasts
        )


    if result:

        score = result.get(
            "risk_score",
            0
        )

        level = result.get(
            "risk_level",
            "UNKNOWN"
        )

        peak = result.get(
            "peak_risk_period",
            "-"
        )

        factors = result.get(
            "main_factors",
            []
        )

        actions = result.get(
            "recommended_actions",
            []
        )

        explanation = result.get(
            "explanation",
            ""
        )


        # ----------------------------------------------------
        # SCORE
        # ----------------------------------------------------

        st.markdown(
            "### 🌧️ Flood Risk Score"
        )

        score_col, level_col = st.columns(
            2,
            border=True
        )


        with score_col:

            st.metric(
                "Risk Score",
                f"{score}/100"
            )


        with level_col:

            st.metric(
                "Risk Level",
                level
            )


        # ----------------------------------------------------
        # PEAK PERIOD
        # ----------------------------------------------------

        st.markdown(
            "### ⏰ Peak Risk Period"
        )

        st.info(peak)


        # ----------------------------------------------------
        # FACTORS
        # ----------------------------------------------------

        with st.expander(
            "Main Weather Factors",
            icon="⚠️"
        ):

            for factor in factors:

                st.write(
                    f"• {factor}"
                )


        # ----------------------------------------------------
        # ACTIONS
        # ----------------------------------------------------

        with st.expander(
            "Recommended Actions",
            icon="🛡️"
        ):

            for action in actions:

                st.write(
                    f"• {action}"
                )


        # ----------------------------------------------------
        # EXPLANATION
        # ----------------------------------------------------

        with st.expander(
            "AI Explanation",
            icon="💡"
        ):

            st.write(explanation)


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "Weather data source: OpenWeather"
)

st.caption(
    "FloodPredict AI is an MVP/prototype for "
    "weather-based flood risk assessment and is not "
    "a replacement for official weather warnings "
    "or hydrological flood forecasting."
)
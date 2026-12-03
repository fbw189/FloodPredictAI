
import os
import streamlit as st
import folium
from streamlit_folium import st_folium
from dotenv import load_dotenv

from weather import (
    get_weather_data,
    get_weather_description
)

from elevation import get_relative_elevation

from overpass import get_nearest_river

from data_loader import (
    get_hazard_index,
    count_flood_events
)

from scoring import calculate_risk_score

from gemini import generate_flood_analysis


# ============================================================
# 1. APPLICATION SETUP
# ============================================================

st.set_page_config(
    page_title="FloodPredict AI",
    page_icon="🌧️",
    layout="wide"
)

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    st.error(
        "GEMINI_API_KEY tidak ditemukan. "
        "Periksa file .env kamu."
    )
    st.stop()


# ============================================================
# 2. LOCATION DATA
# ============================================================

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
# 3. DATA RETRIEVAL FUNCTIONS
# ============================================================

@st.cache_data(ttl=1800, show_spinner=False)
def retrieve_weather(lat, lon):
    return get_weather_data(lat, lon)


@st.cache_data(ttl=3600, show_spinner=False)
def retrieve_elevation(lat, lon):
    return get_relative_elevation(lat, lon)


@st.cache_data(ttl=3600, show_spinner=False)
def retrieve_river(lat, lon):
    return get_nearest_river(
        lat,
        lon,
        radius=2000
    )


@st.cache_data(ttl=3600, show_spinner=False)
def retrieve_hazard(location):
    return get_hazard_index(location)


@st.cache_data(ttl=3600, show_spinner=False)
def retrieve_history(location):
    return count_flood_events(location)


# ============================================================
# 4. PAGE HEADER
# ============================================================

st.title("🌧️ FloodPredict AI")

st.markdown(
    """
    ### Weather-Based Urban Flood Risk Assessment

    FloodPredict AI combines weather forecasts, flood hazard
    information, elevation, nearby waterways, and historical
    flood reports to assess potential urban flood risks.
    """
)

st.info(
    "This application provides an experimental flood risk "
    "assessment and is not an official flood warning system."
)


# ============================================================
# 5. LOCATION SELECTION
# ============================================================
st.sidebar.header("📍 Location Selection")

selected_location = st.sidebar.selectbox(
    "Select a location:",
    list(LOCATIONS.keys())
)

location_info = LOCATIONS[selected_location]

latitude = location_info["lat"]
longitude = location_info["lon"]

st.sidebar.markdown("---")

st.sidebar.write(
    f"**Selected Location:** {selected_location}"
)

st.sidebar.write(
    f"**Latitude:** {latitude}"
)

st.sidebar.write(
    f"**Longitude:** {longitude}"
)


# ============================================================
# 6. LOCATION MAP
# ============================================================
st.divider()

st.subheader("🗺️ Selected Location")

m = folium.Map(
    location=[latitude, longitude],
    zoom_start=14
)

folium.Marker(
    [latitude, longitude],
    popup=selected_location,
    tooltip=selected_location,
    icon=folium.Icon(
        icon="cloud",
        prefix="fa",
        color="blue"
    )
).add_to(m)

st_folium(
    m,
    width=None,
    height=400,
    key="location_map"
)


# ============================================================
# 7. RETRIEVE ENVIRONMENTAL DATA
# ============================================================
st.divider()

st.header("📡 Environmental Data")

with st.spinner("Retrieving environmental data..."):

    # Weather
    try:
        weather = retrieve_weather(
            latitude,
            longitude
        )
        weather_error = None

    except Exception as e:
        weather = None
        weather_error = str(e)

    # Elevation
    try:
        elevation_data = retrieve_elevation(
            latitude,
            longitude
        )
        elevation_error = None

    except Exception as e:
        elevation_data = None
        elevation_error = str(e)

    # Nearby waterway
    try:
        river_data = retrieve_river(
            latitude,
            longitude
        )
        river_error = None

    except Exception as e:
        river_data = None
        river_error = str(e)

    # Flood hazard score
    try:
        hazard_score = retrieve_hazard(
            selected_location
        )
        hazard_error = None

    except Exception as e:
        hazard_score = None
        hazard_error = str(e)

    # Historical flood reports
    try:
        historical_events = retrieve_history(
            selected_location
        )
        history_error = None

    except Exception as e:
        historical_events = None
        history_error = str(e)


# ============================================================
# 8. ENVIRONMENTAL DATA DASHBOARD
# ============================================================

st.caption(
    f"Environmental and historical indicators for "
    f"{selected_location}."
)


# ---------------- WEATHER CONDITIONS ----------------
with st.container(border=True):
    st.subheader("🌤️ Weather Conditions")
    st.markdown("**Weather Forecast**")

    if weather:

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Rainfall (24h)",
            f"{weather['rainfall_24h']} mm"
            if weather.get("rainfall_24h") is not None
            else "N/A"
        )

        col2.metric(
            "Max Rainfall Intensity",
            f"{weather['max_hourly_rainfall']} mm/h"
            if weather.get("max_hourly_rainfall") is not None
            else "N/A"
        )

        col3.metric(
            "Rain Probability",
            f"{weather['rain_probability']}%"
            if weather.get("rain_probability") is not None
            else "N/A"
        )

        col4.metric(
            "Temperature",
            f"{weather['average_temperature']} °C"
            if weather.get("average_temperature") is not None
            else "N/A"
        )

        weather_code = weather.get("weather_code")

        if weather_code is not None:
            description = get_weather_description(
                weather_code
            )

            st.write(
                f"**Weather Condition:** {description}"
            )

        st.caption(
            f"Forecast period: "
            f"{weather.get('forecast_start', 'N/A')} "
            f"to {weather.get('forecast_end', 'N/A')}"
        )

    else:
        st.warning("Weather data is currently unavailable.")

        if weather_error:
            st.caption(weather_error)


# ---------------- GEOGRAPHIC CONDITIONS ----------------
with st.container(border=True):
    st.subheader("🌍 Geographic Conditions")
    st.markdown("**Elevation and Nearby Waterways**")

    col1, col2, col3 = st.columns(3)

    if elevation_data:

        col1.metric(
            "Elevation",
            f"{elevation_data['elevation']} m"
            if elevation_data.get("elevation") is not None
            else "N/A"
        )

        col2.metric(
            "Surrounding Median",
            f"{elevation_data['surrounding_median']} m"
            if elevation_data.get("surrounding_median") is not None
            else "N/A"
        )

        col3.metric(
            "Relative Lowland",
            f"{elevation_data['relative_lowland']} m"
            if elevation_data.get("relative_lowland") is not None
            else "N/A"
        )

    else:
        st.warning("Elevation data is currently unavailable.")

        if elevation_error:
            st.caption(elevation_error)


    # Nearby waterway

    if (
        river_data
        and river_data.get("distance") is not None
    ):

        st.info(
            f"🌊 **Nearest Waterway:** "
            f"{river_data.get('name', 'Unnamed waterway')} "
            f"({river_data.get('type', 'Unknown')}) — "
            f"**{river_data['distance']} meters** away"
        )

    else:

        st.warning(
            "Nearby waterway information is unavailable. "
            "This does not necessarily mean there are no "
            "waterways in the selected area."
        )

        if river_data and river_data.get("status"):
            st.caption(river_data["status"])

        elif river_error:
            st.caption(river_error)


# ---------------- FLOOD INDICATORS ----------------
with st.container(border=True):
    st.subheader("📊 Flood Indicators")
    st.markdown("**Historical and Regional Flood Data**")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Flood Hazard Score",
            f"{hazard_score}/100"
            if hazard_score is not None
            else "N/A"
        )

        if hazard_error:
            st.caption(f"Error: {hazard_error}")

    with col2:

        st.metric(
            "Historical Flood Reports",
            historical_events
            if historical_events is not None
            else "N/A"
        )

        if history_error:
            st.caption(f"Error: {history_error}")


# ---------------- DATA SOURCES ----------------

with st.expander("View Data Sources"):

    st.write("- Weather: Open-Meteo Forecast API")
    st.write("- Elevation: Open-Meteo Elevation API")
    st.write("- Waterways: OpenStreetMap / Overpass API")
    st.write("- Flood Hazard: Flood Hazard Index Dataset 2023")
    st.write("- Historical Flood Reports: Disaster Dataset")


# ============================================================
# 9. FLOOD RISK SCORING
# ============================================================

st.divider()

st.subheader("⚠️ Flood Risk Assessment")

# Extract data for scoring

rainfall = (
    weather.get("rainfall_24h")
    if weather else None
)

relative_lowland = (
    elevation_data.get("relative_lowland")
    if elevation_data else None
)

river_distance = (
    river_data.get("distance")
    if river_data else None
)


# Calculate risk score

risk_result = calculate_risk_score(
    rainfall=rainfall,
    hazard_index=hazard_score,
    relative_lowland=relative_lowland,
    river_distance=river_distance,
    historical_events=historical_events
)


# ============================================================
# 10. DISPLAY FLOOD RISK ASSESSMENT
# ============================================================

if risk_result["risk_score"] is not None:

    score = risk_result["risk_score"]
    level = risk_result["risk_level"]
    coverage = risk_result["data_coverage"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Flood Risk Score",
        f"{score}/100"
    )

    col2.metric(
        "Risk Level",
        level
    )

    col3.metric(
        "Data Coverage",
        f"{coverage}%"
    )

    st.progress(
        min(100, max(0, int(score))),
        text=f"Flood Risk Score: {score}/100"
    )

    if coverage < 80:

        st.warning(
            "The assessment uses incomplete data. "
            "Interpret the result with caution."
        )

    # Factor scores

    st.markdown("#### Individual Factor Scores")

    factor_names = {
        "rainfall": "Rainfall",
        "hazard_index": "Flood Hazard Score",
        "elevation": "Relative Elevation",
        "river_distance": "Distance to Waterway",
        "historical_events": "Historical Flood Reports"
    }

    factor_scores = risk_result["factor_scores"]

    for key, label in factor_names.items():

        value = factor_scores.get(key)

        if value is not None:

            st.write(
                f"**{label}:** {value}/100"
            )

            st.progress(
                min(100, max(0, int(value)))
            )

        else:

            st.write(
                f"**{label}:** N/A"
            )

    unavailable = [
        label
        for key, label in factor_names.items()
        if factor_scores.get(key) is None
    ]

    if unavailable:

        st.caption(
            "Unavailable factors: "
            + ", ".join(unavailable)
        )

else:

    st.error(
        "Insufficient data to calculate flood risk."
    )


# ============================================================
# 11. GEMINI AI ANALYSIS
# ============================================================

st.divider()

st.subheader("🤖 FloodPredict AI Analysis")

if risk_result["risk_score"] is not None:

    if st.button(
        "🔍 Generate AI Analysis",
        type="primary"
    ):

        if risk_result["data_coverage"] < 80:

            st.warning(
                "AI analysis is disabled because data coverage "
                "is below 80%. Please check missing data first."
            )

        else:

            with st.spinner(
                "Gemini is analyzing the flood risk assessment..."
            ):

                try:

                    analysis = generate_flood_analysis(
                        risk_score=risk_result["risk_score"],
                        risk_level=risk_result["risk_level"],
                        rainfall=rainfall,
                        flood_index=hazard_score,
                        elevation=(
                            elevation_data.get("elevation")
                            if elevation_data else None
                        ),
                        river_distance=river_distance,
                        historical_events=historical_events
                    )

                    if analysis:

                        st.markdown("### 💡 AI Explanation")

                        st.write(analysis)

                    else:

                        st.error(
                            "Gemini returned an empty analysis."
                        )

                except Exception as e:

                    st.error(
                        f"Unable to generate AI analysis: {e}"
                    )

else:

    st.info(
        "AI analysis will be available after a valid "
        "flood risk score has been calculated."
    )


# ============================================================
# 12. FOOTER
# ============================================================

st.divider()

st.caption(
    "FloodPredict AI | Weather-Based Urban Flood Risk Assessment"
)

st.caption(
    "Weather and elevation: Open-Meteo | "
    "Waterways: OpenStreetMap | "
    "Historical and hazard indicators: Project datasets"
)

st.caption(
    "FloodPredict AI is an experimental risk assessment "
    "prototype and does not replace official flood warnings."
)

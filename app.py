import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium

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
from local_analyzer import (
    generate_flood_analysis,
    get_model_label,
    list_available_models,
    predict_with_local_model,
)
import llm
from mitigation import build_mitigation_plan
import ui


# ============================================================
# 1. APPLICATION SETUP
# ============================================================

st.set_page_config(
    page_title="FloodPredict AI",
    page_icon="🌧️",
    layout="wide"
)

ui.inject_css()

AVAILABLE_MODELS = list_available_models()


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
# 4. SIDEBAR: LOCATION SELECTION
# ============================================================

with st.sidebar:
    st.markdown('<div class="side-brand">🌧️ FloodPredict AI</div>', unsafe_allow_html=True)
    selected_location = st.selectbox(
        "Choose a neighbourhood",
        list(LOCATIONS.keys())
    )

location_info = LOCATIONS[selected_location]
latitude = location_info["lat"]
longitude = location_info["lon"]

with st.sidebar:
    st.markdown(
        f'<div class="side-coords">Latitude {latitude}<br>Longitude {longitude}</div>',
        unsafe_allow_html=True
    )
    st.markdown("---")
    st.caption(
        "Data refreshes every 30 minutes for weather and every hour "
        "for terrain, rivers and history."
    )


# ============================================================
# 5. HERO
# ============================================================

ui.hero(selected_location)


# ============================================================
# 6. RETRIEVE ENVIRONMENTAL DATA
# ============================================================

def safe_call(fn, *args):
    try:
        return fn(*args), None
    except Exception as e:
        return None, str(e)


with st.spinner("Collecting weather, terrain and river data..."):
    weather, weather_error = safe_call(retrieve_weather, latitude, longitude)
    elevation_data, elevation_error = safe_call(retrieve_elevation, latitude, longitude)
    river_data, river_error = safe_call(retrieve_river, latitude, longitude)
    hazard_score, hazard_error = safe_call(retrieve_hazard, selected_location)
    historical_events, history_error = safe_call(retrieve_history, selected_location)

rainfall = weather.get("rainfall_24h") if weather else None
max_hourly = weather.get("max_hourly_rainfall") if weather else None
rain_probability = weather.get("rain_probability") if weather else None
relative_lowland = elevation_data.get("relative_lowland") if elevation_data else None
river_distance = river_data.get("distance") if river_data else None

risk_result = calculate_risk_score(
    rainfall=rainfall,
    hazard_index=hazard_score,
    relative_lowland=relative_lowland,
    river_distance=river_distance,
    historical_events=historical_events
)


# Plain values shared with the LLM layer (llm.py). The LLM only explains
# these numbers; it never recalculates them.
llm_conditions = {
    "rainfall_24h_mm": rainfall,
    "heaviest_hour_mm": max_hourly,
    "rain_probability_percent": rain_probability,
    "elevation_m": elevation_data.get("elevation") if elevation_data else None,
    "metres_below_surroundings": relative_lowland,
    "nearest_waterway": (
        {"name": river_data.get("name"), "type": river_data.get("type"), "distance_m": river_distance}
        if river_distance is not None else None
    ),
    "hazard_index_2023": hazard_score,
    "past_flood_reports": historical_events,
}
llm_risk = {
    "score": risk_result["risk_score"],
    "level": risk_result["risk_level"],
    "data_coverage_percent": risk_result["data_coverage"],
    "factor_scores_0_100": risk_result["factor_scores"],
}


# ============================================================
# 7. FLOOD RISK (TOP OF PAGE)
# ============================================================

ui.section("Flood risk right now", f"Next 24 hours in {selected_location}", tone="ocean", icon="🌊")

plan = None
if risk_result["risk_score"] is not None:
    plan = build_mitigation_plan(
        risk_level=risk_result["risk_level"],
        rainfall=rainfall,
        max_hourly_rainfall=max_hourly,
        rain_probability=rain_probability,
        relative_lowland=relative_lowland,
        river_distance=river_distance,
        historical_events=historical_events,
        hazard_index=hazard_score,
    )
    ui.risk_gauge(
        score=risk_result["risk_score"],
        level=risk_result["risk_level"],
        headline=plan["headline"],
        summary=plan["summary"],
        coverage=risk_result["data_coverage"],
    )
    if risk_result["data_coverage"] < 80:
        ui.callout(
            "Some data sources did not respond, so this score uses incomplete data. "
            "Treat it as a rough guide and check official alerts.",
            warn=True
        )

    ui.panel_title("Why this score")
    ui.drivers(plan["drivers"])
else:
    st.error(
        "The risk score could not be calculated because no data source responded. "
        "Check your internet connection and reload the page."
    )


# ============================================================
# 8. ENVIRONMENTAL DATA
# ============================================================

ui.section("Conditions on the ground", "Forecast, terrain and flood history used in the score", tone="tosca", icon="🛰️")

# --- Row 1: weather forecast, full width -------------------------------
with st.container(border=True, key="panel_weather"):
    condition = (
        get_weather_description(weather["weather_code"])
        if weather and weather.get("weather_code") is not None else None
    )
    ui.panel_title("Weather, next 24 hours", condition)
    if weather:
        ui.tiles([
            {"label": "Total rainfall", "value": rainfall, "unit": "mm",
             "accent": "linear-gradient(135deg,#2F6FB0,#7CC4F0)"},
            {"label": "Heaviest hour", "value": max_hourly, "unit": "mm/h",
             "accent": "linear-gradient(135deg,#5AA9E6,#4FCBBE)"},
            {"label": "Chance of rain", "value": rain_probability, "unit": "%",
             "accent": "linear-gradient(135deg,#1F9A93,#8EE0B8)"},
            {"label": "Temperature", "value": weather.get("average_temperature"), "unit": "°C",
             "accent": "linear-gradient(135deg,#379E6B,#A5D96F)"},
        ], columns=4)
    else:
        ui.callout("Weather forecast is unavailable right now. "
                   + (ui.esc(weather_error) if weather_error else ""), warn=True)

# --- Row 2: map + waterway | terrain & history --------------------------
map_col, data_col = st.columns(2, gap="medium")

with map_col:
    with st.container(border=True, key="panel_map"):
        ui.panel_title("Location and nearest waterway")
        m = folium.Map(location=[latitude, longitude], zoom_start=14)
        folium.Circle(
            [latitude, longitude], radius=2000, color="#3AAFA9",
            fill=True, fill_opacity=0.08, weight=1.5,
            tooltip="2 km waterway search radius"
        ).add_to(m)
        folium.Marker(
            [latitude, longitude],
            popup=selected_location,
            tooltip=selected_location,
            icon=folium.Icon(icon="tint", prefix="fa", color="darkblue")
        ).add_to(m)
        st_folium(m, width=None, height=250, key="location_map")

        if river_data and river_data.get("distance") is not None:
            saved_note = (
                f"<br><small>Saved data from {ui.esc(river_data.get('saved_on', 'an earlier lookup'))}: "
                "the live map service did not respond.</small>"
                if river_data.get("cached") else ""
            )
            ui.callout(
                f"🌊 <b>{ui.esc(river_data.get('name', 'Unnamed waterway'))}</b> "
                f"({ui.esc(river_data.get('type', 'unknown type'))}), about "
                f"<b>{ui.esc(river_data['distance'])} m</b> away.{saved_note}"
            )
        else:
            if river_error:
                ui.callout(
                    "The waterway map service (OpenStreetMap Overpass) did not respond, "
                    "so river distance is not included in the score.<br><small>"
                    + ui.esc(river_error) + "</small>",
                    warn=True
                )
                if st.button("Try loading waterways again", key="retry_river"):
                    retrieve_river.clear()
                    st.rerun()
            else:
                ui.callout(
                    "No mapped river, canal or drain within 2 km of this point. "
                    + ui.esc((river_data or {}).get("status", "")),
                    warn=True
                )

with data_col:
    with st.container(border=True, key="panel_terrain"):
        ui.panel_title("Terrain and flood history")
        ui.tiles([
            {"label": "Elevation", "value": elevation_data.get("elevation") if elevation_data else None,
             "unit": "m", "note": "Above sea level",
             "accent": "linear-gradient(135deg,#379E6B,#8EE0B8)"},
            {"label": "Below surroundings", "value": relative_lowland, "unit": "m",
             "note": "Lower means water collects here",
             "accent": "linear-gradient(135deg,#1F9A93,#3D7FC1)"},
            {"label": "Hazard index 2023",
             "value": round(hazard_score, 1) if hazard_score is not None else None, "unit": "/100",
             "note": "Regional flood hazard",
             "accent": "linear-gradient(135deg,#23527A,#7CC4F0)"},
            {"label": "Past flood reports", "value": historical_events,
             "note": "Recorded events in this area",
             "accent": "linear-gradient(135deg,#2FB3AA,#7FE0D3)"},
        ], columns=2, tall=True)

# --- Row 3: factor scores, full width -----------------------------------
if risk_result["risk_score"] is not None:
    with st.container(border=True, key="panel_factors"):
        ui.panel_title("How each factor scores", "0 = no risk, 100 = highest risk")
        factor_names = {
            "rainfall": "Rainfall",
            "hazard_index": "Regional hazard index",
            "elevation": "Low-lying terrain",
            "river_distance": "Closeness to waterway",
            "historical_events": "Past flood reports",
        }
        ui.factor_bars([
            (label, risk_result["factor_scores"].get(key))
            for key, label in factor_names.items()
        ])

with st.expander("Data sources"):
    st.write("- Weather: Open-Meteo Forecast API")
    st.write("- Elevation: Open-Meteo Elevation API")
    st.write("- Waterways: OpenStreetMap / Overpass API")
    st.write("- Flood hazard: Flood Hazard Index Dataset 2023")
    st.write("- Historical flood reports: Disaster Dataset")
    st.write("- AI prediction: locally trained Random Forest, XGBoost and SVM models (SMOTE oversampling); the user picks one")
    errors = [e for e in (weather_error, elevation_error, river_error, hazard_error, history_error) if e]
    if errors:
        st.caption("Errors: " + " | ".join(errors))


# ============================================================
# 9. MITIGATION & RESPONSE PLAN
# ============================================================

if plan:
    ui.section(
        "What to do",
        "Actions matched to today's risk level and this location's conditions",
        tone="leaf", icon="🧭",
    )

    # --- Personalised advice from the LLM, built on the rule-based plan ---
    advice_key = f"ai_advice::{selected_location}"
    with st.container(border=True, key="panel_ai_advice"):
        ui.panel_title("Personalised advice", "AI summary of the plan below")
        if llm.is_available():
            if st.button("✨ Get personalised advice", key="btn_advice"):
                with st.spinner("Writing advice for this location..."):
                    try:
                        st.session_state[advice_key] = (
                            "ok", llm.personalised_advice(selected_location, llm_conditions, llm_risk, plan)
                        )
                    except llm.LLMUnavailable as e:
                        st.session_state[advice_key] = ("fail", str(e))
            result = st.session_state.get(advice_key)
            if result and result[0] == "ok":
                st.markdown(result[1])
                st.caption("Written by Gemini from the rule-based plan below. Follow official BMKG and BPBD alerts first.")
            elif result:
                ui.callout(
                    "AI advice is unavailable right now, so here is the rule-based summary. "
                    f"<br><small>{ui.esc(result[1])}</small>",
                    warn=True
                )
                ui.action_list([i for i in plan["before"] + plan["during"] if i["priority"] == "Do now"][:3])
        else:
            st.caption(
                "AI advice is off. Add GEMINI_API_KEY to the app's secrets to turn it on. "
                "The full rule-based plan is below."
            )

    tabs = st.tabs([
        "⏱️ Next 24 hours",
        "🛡️ Before: mitigation",
        "🌊 During: response",
        "🧽 After: recovery",
        "🚦 Daily activities",
        "🎒 Go-bag & contacts",
    ])

    with tabs[0]:
        ui.timeline(plan["timeline"])
    with tabs[1]:
        ui.action_list(plan["before"])
    with tabs[2]:
        ui.action_list(plan["during"])
    with tabs[3]:
        ui.action_list(plan["after"])
    with tabs[4]:
        ui.activity_board(plan["activities"])
    with tabs[5]:
        bag_col, call_col = st.columns([3, 2], gap="large")
        with bag_col:
            ui.panel_title("Emergency go-bag")
            ui.go_bag(plan["go_bag"])
        with call_col:
            ui.panel_title("Emergency numbers")
            ui.contacts(plan["contacts"])


# ============================================================
# 10. AI ANALYSIS: RANDOM FOREST + LLM EXPLANATION (HYBRID)
# ============================================================

ui.section(
    "AI analysis",
    "Pick a machine-learning model, compare its prediction with the rule-based score, and get a plain-language explanation",
    tone="mix", icon="✨",
)

def _pct(value):
    return f"{value * 100:.1f}%" if isinstance(value, (int, float)) else "–"


def _model_option(m):
    if isinstance(m.get("accuracy"), (int, float)):
        return f"{m['name']}  ·  accuracy {_pct(m['accuracy'])}  ·  catches {_pct(m.get('high_recall'))} of High cases"
    return m["name"]


if not AVAILABLE_MODELS:
    st.error("No trained model found. Run 'python train_model.py' first.")
    selected_model = None
else:
    pick_col, info_col = st.columns([3, 2], gap="medium")
    with pick_col:
        selected_model = st.selectbox(
            "Model",
            AVAILABLE_MODELS,
            format_func=_model_option,
            key="model_choice",
            help="All models were trained on the same data, balanced with SMOTE, and tested on the same 348 held-out examples.",
        )
    with info_col:
        hints = {
            "random_forest": "Many decision trees that vote together. Stable all-rounder.",
            "xgboost": "Trees built one after another, each fixing the last one's mistakes. Best overall accuracy.",
            "svm": "Draws the widest possible boundary between levels. Most cautious: catches the most High cases but gives more false alarms.",
        }
        st.caption(hints.get(selected_model["key"], ""))

    if len(AVAILABLE_MODELS) > 1:
        with st.expander("Compare the models"):
            rows = []
            for m in AVAILABLE_MODELS:
                rows.append({
                    "Model": m["name"],
                    "Accuracy": _pct(m.get("accuracy")),
                    "Macro F1": f"{m['macro_f1']:.3f}" if isinstance(m.get("macro_f1"), (int, float)) else "–",
                    "High cases caught (recall)": _pct(m.get("high_recall")),
                    "High alerts correct (precision)": _pct(m.get("high_precision")),
                    "Score error (MAE, points)": f"{m['mae']:.2f}" if isinstance(m.get("mae"), (int, float)) else "–",
                })
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            st.caption("Tested on the same 348 held-out examples. All models trained with SMOTE oversampling.")

model_key = selected_model["key"] if selected_model else None
model_label = get_model_label(model_key) if model_key else "ML model"
analysis_key = f"ai_analysis::{selected_location}::{model_key}"

if risk_result["risk_score"] is not None and model_key:
    if st.button("Run AI analysis", type="primary"):
        if risk_result["data_coverage"] < 80:
            st.session_state[analysis_key] = {"error": (
                "AI analysis needs at least 80% data coverage. "
                "Some data sources are missing; reload the page to try again."
            )}
        else:
            with st.spinner(f"Running the {model_label} model..."):
                result = {}
                try:
                    ml_result = predict_with_local_model(
                        rainfall=rainfall,
                        hazard_index=hazard_score,
                        relative_lowland=relative_lowland,
                        river_distance=river_distance,
                        historical_events=historical_events,
                        model_key=model_key,
                    )
                    result["template"] = generate_flood_analysis(
                        risk_score=risk_result["risk_score"],
                        risk_level=risk_result["risk_level"],
                        rainfall=rainfall,
                        flood_index=hazard_score,
                        elevation=elevation_data.get("elevation") if elevation_data else None,
                        river_distance=river_distance,
                        historical_events=historical_events,
                        relative_lowland=relative_lowland,
                        model_key=model_key,
                    )
                    result["ml"] = ml_result
                except Exception as e:
                    result["error"] = f"Unable to run the machine-learning model: {e}"

            if "ml" in result and llm.is_available():
                with st.spinner("Explaining the result..."):
                    try:
                        result["llm"] = llm.explain_analysis(
                            selected_location, llm_conditions, llm_risk, result["ml"]
                        )
                    except llm.LLMUnavailable as e:
                        result["llm_error"] = str(e)
            st.session_state[analysis_key] = result

    result = st.session_state.get(analysis_key)
    if result:
        if "error" in result:
            st.warning(result["error"])
        else:
            ml = result["ml"]
            ui.tiles([
                {"label": "Rule-based score", "value": risk_result["risk_score"], "unit": "/100",
                 "note": risk_result["risk_level"].title(),
                 "accent": "linear-gradient(135deg,#2F6FB0,#5AA9E6)"},
                {"label": f"{ml.get('model_name', 'Model')} score", "value": ml["ml_risk_score"], "unit": "/100",
                 "note": ml["ml_risk_level"].title(),
                 "accent": "linear-gradient(135deg,#1F9A93,#4CB782)"},
                {"label": "Model test accuracy",
                 "value": round(ml["model_metrics"]["accuracy"] * 100, 1), "unit": "%",
                 "note": f"on {ml['model_metrics'].get('test_rows', 348)} held-out examples",
                 "accent": "linear-gradient(135deg,#379E6B,#A5D96F)"},
            ], columns=3)

            with st.container(border=True, key="panel_ai_explain"):
                if "llm" in result:
                    ui.panel_title("What this means", "Explained by Gemini")
                    st.markdown(result["llm"])
                    st.caption("The LLM explains the scores above; it does not calculate them.")
                else:
                    ui.panel_title("What this means", "Rule-based explanation")
                    if "llm_error" in result:
                        st.caption(f"LLM explanation unavailable: {result['llm_error']}")
                    st.markdown(result["template"])

            if "llm" in result:
                with st.expander("Detailed model output"):
                    st.markdown(result["template"])
else:
    st.info("AI analysis becomes available once a risk score has been calculated.")


# ============================================================
# 11. FOOTER
# ============================================================

ui.footer(", ".join(m["name"] for m in AVAILABLE_MODELS) + " (SMOTE oversampling)")
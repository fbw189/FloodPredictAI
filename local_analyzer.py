import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from scoring import (
    calculate_elevation_score,
    calculate_hazard_score,
    calculate_historical_score,
    calculate_rainfall_score,
    calculate_river_score,
)

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
LEGACY_MODEL_PATH = MODEL_DIR / "flood_model.pkl"   # single-model file from older versions

MODEL_KEYS = ["random_forest", "xgboost", "svm"]
MODEL_NAMES = {"random_forest": "Random Forest", "xgboost": "XGBoost", "svm": "SVM"}
DEFAULT_MODEL = "random_forest"


def _model_path(model_key):
    return MODEL_DIR / f"flood_model_{model_key}.pkl"


@lru_cache(maxsize=8)
def _load(path_str, mtime):
    # mtime is part of the cache key, so a retrained file is reloaded automatically
    return joblib.load(path_str)


def load_trained_artifact(model_key=DEFAULT_MODEL):
    path = _model_path(model_key)
    if not path.exists() and model_key == DEFAULT_MODEL and LEGACY_MODEL_PATH.exists():
        path = LEGACY_MODEL_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Model AI lokal belum ditemukan ({path.relative_to(BASE_DIR)}). "
            "Jalankan 'python train_model.py' terlebih dahulu di terminal."
        )
    return _load(str(path), path.stat().st_mtime)


def list_available_models():
    """Models that have a trained file, in display order, with their test results."""
    try:
        comparison = json.loads((MODEL_DIR / "model_comparison.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        comparison = {}
    models = []
    for key in MODEL_KEYS:
        if _model_path(key).exists() or (key == DEFAULT_MODEL and LEGACY_MODEL_PATH.exists()):
            info = comparison.get(key, {})
            models.append({"key": key, "name": MODEL_NAMES[key], **{k: v for k, v in info.items() if k != "name"}})
    return models


def get_model_label(model_key=DEFAULT_MODEL):
    """Short label for the UI, e.g. 'Random Forest + SMOTE'."""
    try:
        artifact = load_trained_artifact(model_key)
    except Exception:
        return MODEL_NAMES.get(model_key, "ML model")
    name = artifact.get("model_name", "Random Forest")
    sampling = artifact.get("oversampling")
    return f"{name} + {sampling}" if sampling else name


def predict_with_local_model(
    rainfall,
    hazard_index,
    relative_lowland,
    river_distance,
    historical_events,
    model_key=DEFAULT_MODEL,
):
    """
    Melakukan prediksi skor dan level risiko banjir menggunakan model ML lokal
    (Random Forest, XGBoost, atau SVM yang dilatih dengan oversampling SMOTE,
    lihat train_model.py). Pilih model dengan model_key.
    """
    artifact = load_trained_artifact(model_key)
    regressor = artifact["regressor"]
    classifier = artifact["classifier"]
    feature_cols = artifact["feature_columns"]
    medians = artifact["feature_medians"]

    raw_inputs = {
        "rainfall": rainfall,
        "hazard_index": hazard_index,
        "relative_lowland": relative_lowland,
        "river_distance": river_distance,
        "historical_events": historical_events,
    }

    filled_inputs = {
        col: (float(raw_inputs[col]) if raw_inputs[col] is not None else float(medians[col]))
        for col in feature_cols
    }

    input_df = pd.DataFrame([filled_inputs])[feature_cols]

    predicted_score = float(regressor.predict(input_df)[0])
    predicted_score = round(min(100.0, max(0.0, predicted_score)), 2)

    # XGBoost predicts encoded class numbers; label_classes maps them back to names.
    # Older Random Forest artifacts have no label_classes and predict names directly.
    labels = [str(c) for c in artifact.get("label_classes", classifier.classes_)]
    proba = classifier.predict_proba(input_df)[0]
    predicted_level = str(labels[int(proba.argmax())])
    probabilities = dict(zip(labels, [round(float(p) * 100, 1) for p in proba]))

    return {
        "ml_risk_score": predicted_score,
        "ml_risk_level": predicted_level,
        "class_probabilities": probabilities,
        "feature_importances": artifact["feature_importances"],
        "model_metrics": artifact["metrics"],
        "model_name": artifact.get("model_name", "Random Forest"),
        "oversampling": artifact.get("oversampling"),
    }


def generate_flood_analysis(
    risk_score,
    risk_level,
    rainfall,
    flood_index,
    elevation,
    river_distance,
    historical_events,
    relative_lowland=None,
    model_key=DEFAULT_MODEL,
):
    """
    Pengganti Gemini API: menghasilkan analisis risiko banjir berbasis
    model Machine Learning lokal dan kontribusi sub-skor faktor lingkungan.
    """
    try:
        ml_result = predict_with_local_model(
            rainfall=rainfall,
            hazard_index=flood_index,
            relative_lowland=relative_lowland if relative_lowland is not None else 0.0,
            river_distance=river_distance,
            historical_events=historical_events,
            model_key=model_key,
        )
    except Exception as e:
        return f"Unable to run local AI model: {str(e)}"

    sub_scores = {
        "24-Hour Rainfall": (
            calculate_rainfall_score(rainfall),
            f"{rainfall} mm" if rainfall is not None else "N/A",
        ),
        "Regional Flood Hazard Index": (
            calculate_hazard_score(flood_index),
            f"{flood_index}/100" if flood_index is not None else "N/A",
        ),
        "Topography (Relative Lowland)": (
            calculate_elevation_score(relative_lowland),
            f"{relative_lowland} m below surrounding median"
            if relative_lowland is not None
            else (f"{elevation} m asl" if elevation is not None else "N/A"),
        ),
        "Proximity to Nearest Waterway": (
            calculate_river_score(river_distance),
            f"{river_distance} meters" if river_distance is not None else "N/A",
        ),
        "Historical Flood Frequency": (
            calculate_historical_score(historical_events),
            f"{historical_events} recorded events" if historical_events is not None else "N/A",
        ),
    }

    valid_factors = [
        (name, score, detail)
        for name, (score, detail) in sub_scores.items()
        if score is not None
    ]
    valid_factors.sort(key=lambda item: item[1], reverse=True)

    lines = []

    lines.append(f"### 1. Overall Flood Risk Assessment ({ml_result['model_name']} model)")
    lines.append(
        f"- **ML Predicted Score:** `{ml_result['ml_risk_score']}/100` "
        f"(Rule-Based Baseline: `{risk_score}/100`)"
    )
    lines.append(
        f"- **Predicted Risk Classification:** **{ml_result['ml_risk_level']}** "
        f"(Model Validation Accuracy: `{ml_result['model_metrics']['accuracy'] * 100:.1f}%`)"
    )

    if ml_result["ml_risk_level"] in ("HIGH", "VERY HIGH"):
        lines.append(
            "- **Summary:** Current environmental and historical conditions indicate an **elevated likelihood of surface runoff accumulation and localized flooding**."
        )
    elif ml_result["ml_risk_level"] == "MEDIUM":
        lines.append(
            "- **Summary:** Moderate flood susceptibility detected. Localized puddling or drainage overflow may occur if rainfall intensifies."
        )
    else:
        lines.append(
            "- **Summary:** Current indicators suggest low immediate flood risk under forecasted weather conditions."
        )

    lines.append("\n### 2. Primary Contributing Factors")
    top_factors = valid_factors[:3]
    if top_factors:
        for name, f_score, detail in top_factors:
            severity = (
                "Critical driver"
                if f_score >= 70
                else ("Moderate driver" if f_score >= 40 else "Low impact")
            )
            lines.append(
                f"- **{name}** ({detail}) — Factor Severity: `{f_score}/100` (*{severity}*)"
            )
    else:
        lines.append("- Insufficient sensor/dataset readings to rank individual drivers.")

    lines.append("\n### 3. Practical Mitigation Recommendations")
    if rainfall is not None and rainfall > 50:
        lines.append(
            "- **Drainage Clearance:** Inspect and clear street gutters, storm drains, and culverts immediately before peak rainfall arrives."
        )
    if river_distance is not None and river_distance <= 250:
        lines.append(
            "- **Waterway Perimeter Check:** Monitor water levels along the nearby river/canal and reinforce low embankments with sandbags if needed."
        )
    if relative_lowland is not None and relative_lowland > 1.5:
        lines.append(
            "- **Low-Lying Asset Protection:** Elevate electronics, vehicles, and critical supplies off ground floors due to basin-like terrain."
        )
    lines.append(
        "- **Local Preparedness:** Ensure backup power, waterproof document storage, and emergency contact numbers are accessible."
    )

    if ml_result["ml_risk_level"] in ("HIGH", "VERY HIGH") or risk_level in ("HIGH", "VERY HIGH"):
        lines.append("\n### 4. Early Warning Advisory")
        lines.append(
            "> **ALERT:** Because the risk classification is **HIGH / VERY HIGH**, monitor official BPBD / BMKG weather alerts continuously, avoid walking or driving through moving floodwater, and prepare an evacuation route to higher ground."
        )

    return "\n".join(lines)
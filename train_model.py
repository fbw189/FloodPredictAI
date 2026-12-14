from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from data_loader import (
    HAZARD_CATEGORY_SCORE,
    load_disaster_dataset,
    load_hazard_dataset,
    normalize_number,
    normalize_region,
)
from scoring import calculate_risk_score

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "flood_model.pkl"
TRAIN_CSV_PATH = DATA_DIR / "training_dataset.csv"

FEATURE_COLUMNS = [
    "rainfall",
    "hazard_index",
    "relative_lowland",
    "river_distance",
    "historical_events",
]


def build_training_dataset(samples_per_region=15, random_seed=42):
    """
    Membangun dataset latih terstruktur dari data riil Indeks Bahaya Banjir 2023
    dan Data Bencana, lalu dipasangkan dengan variasi skenario cuaca & topografi
    agar proses training cepat, stabil, dan bebas timeout API.
    """
    rng = np.random.default_rng(random_seed)

    hazard_df = load_hazard_dataset()
    disaster_df = load_disaster_dataset()

    flood_df = disaster_df[
        disaster_df["Kejadian"].astype(str).str.contains("banjir", case=False, na=False)
    ].copy()
    flood_df["norm_lokasi"] = flood_df["Lokasi"].apply(normalize_region)
    flood_df["norm_kab"] = flood_df["Kabupaten"].apply(normalize_region)

    region_col = "kelurahan" if "kelurahan" in hazard_df.columns else "kecamatan"
    has_numeric_hazard = "nilai_indeks_bahaya_banjir" in hazard_df.columns

    if has_numeric_hazard:
        hazard_df["clean_hazard_num"] = normalize_number(
            hazard_df["nilai_indeks_bahaya_banjir"]
        )

    rows = []

    for _, row in hazard_df.iterrows():
        region_name = str(row.get(region_col, "")).strip()
        kecamatan_name = str(row.get("kecamatan", region_name)).strip()
        if not region_name or region_name.lower() == "nan":
            continue

        cat_str = str(row.get("kategori_indeks_bahaya_banjir", "")).strip()
        base_hazard = HAZARD_CATEGORY_SCORE.get(cat_str)

        if base_hazard is None and has_numeric_hazard and pd.notna(row.get("clean_hazard_num")):
            val = float(row["clean_hazard_num"])
            base_hazard = val * 100.0 if val <= 1.0 else min(100.0, max(0.0, val))

        if base_hazard is None:
            base_hazard = 50.0

        norm_target = normalize_region(kecamatan_name)
        matched_events = flood_df[
            flood_df["norm_lokasi"].str.contains(norm_target, na=False)
            | (flood_df["norm_kab"] == norm_target)
        ]
        hist_count = int(len(matched_events))

        for _ in range(samples_per_region):
            rainfall = float(np.round(rng.gamma(shape=1.8, scale=22.0), 2))
            rainfall = min(rainfall, 180.0)

            relative_lowland = float(np.round(rng.normal(loc=1.5, scale=2.2), 2))
            relative_lowland = float(np.clip(relative_lowland, -3.0, 10.0))

            river_distance = float(np.round(rng.uniform(20.0, 2500.0), 1))
            hazard_val = float(np.clip(base_hazard + rng.normal(0, 4.0), 0.0, 100.0))

            scored = calculate_risk_score(
                rainfall=rainfall,
                hazard_index=hazard_val,
                relative_lowland=relative_lowland,
                river_distance=river_distance,
                historical_events=hist_count,
            )

            base_score = scored["risk_score"]
            synergy_bonus = 0.0
            if rainfall > 60 and relative_lowland > 2.0 and river_distance < 300:
                synergy_bonus = 8.0
            elif rainfall > 80 and hist_count >= 3:
                synergy_bonus = 6.0

            final_score = float(
                np.clip(base_score + synergy_bonus + rng.normal(0, 1.5), 0.0, 100.0)
            )

            if final_score < 25:
                risk_level = "LOW"
            elif final_score < 50:
                risk_level = "MEDIUM"
            elif final_score < 75:
                risk_level = "HIGH"
            else:
                risk_level = "VERY HIGH"

            rows.append(
                {
                    "region": region_name,
                    "kecamatan": kecamatan_name,
                    "rainfall": rainfall,
                    "hazard_index": round(hazard_val, 2),
                    "relative_lowland": relative_lowland,
                    "river_distance": river_distance,
                    "historical_events": hist_count,
                    "risk_score": round(final_score, 2),
                    "risk_level": risk_level,
                }
            )

    df_train = pd.DataFrame(rows)
    TRAIN_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    df_train.to_csv(TRAIN_CSV_PATH, index=False)
    print(f"[INFO] Dataset latih berhasil disimpan ke: {TRAIN_CSV_PATH} ({len(df_train)} baris)")
    return df_train


def train_and_save_model():
    print("==========================================")
    print(" FLOODPREDICT AI - LOCAL MODEL TRAINING")
    print("==========================================")

    df = build_training_dataset(samples_per_region=15)

    X = df[FEATURE_COLUMNS]
    y_score = df["risk_score"]
    y_level = df["risk_level"]

    X_train, X_test, y_score_train, y_score_test, y_level_train, y_level_test = train_test_split(
        X, y_score, y_level, test_size=0.2, random_state=42
    )

    regressor = RandomForestRegressor(
        n_estimators=200,
        max_depth=12,
        random_state=42,
        n_jobs=-1,
    )
    regressor.fit(X_train, y_score_train)

    classifier = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        random_state=42,
        n_jobs=-1,
    )
    classifier.fit(X_train, y_level_train)

    pred_scores = regressor.predict(X_test)
    pred_levels = classifier.predict(X_test)

    mae = mean_absolute_error(y_score_test, pred_scores)
    r2 = r2_score(y_score_test, pred_scores)
    acc = accuracy_score(y_level_test, pred_levels)

    print(f"\n[EVALUASI MODEL]")
    print(f"- Score MAE (Mean Absolute Error) : {mae:.2f} poin")
    print(f"- Score R2 (Koefisien Determinasi) : {r2:.4f}")
    print(f"- Level Classification Accuracy   : {acc * 100:.2f}%")

    importances = dict(zip(FEATURE_COLUMNS, regressor.feature_importances_))
    print("\n[FEATURE IMPORTANCE HASIL TRAINING]")
    for feat, imp in sorted(importances.items(), key=lambda x: x[1], reverse=True):
        print(f"  * {feat:<18}: {imp * 100:.2f}%")

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    artifact = {
        "regressor": regressor,
        "classifier": classifier,
        "feature_columns": FEATURE_COLUMNS,
        "feature_importances": importances,
        "metrics": {
            "mae": round(float(mae), 3),
            "r2": round(float(r2), 4),
            "accuracy": round(float(acc), 4),
        },
        "feature_medians": X_train.median().to_dict(),
    }

    joblib.dump(artifact, MODEL_PATH)
    print(f"\n[SUKSES] Model tersimpan di: {MODEL_PATH}")


if __name__ == "__main__":
    train_and_save_model()

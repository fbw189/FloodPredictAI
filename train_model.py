import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    mean_absolute_error,
    r2_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, SVR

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
COMPARISON_PATH = MODEL_DIR / "model_comparison.json"


def model_path(model_type):
    return MODEL_DIR / f"flood_model_{model_type}.pkl"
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


LEVEL_ORDER = ["LOW", "MEDIUM", "HIGH", "VERY HIGH"]

# Models trained by `python train_model.py`. All use SMOTE on the training split.
# Each is saved as models/flood_model_<type>.pkl and can be chosen in the app.
# Train only some of them with e.g. `python train_model.py svm xgboost`.
MODEL_TYPES = ["random_forest", "xgboost", "svm"]

MODEL_NAMES = {"random_forest": "Random Forest", "xgboost": "XGBoost", "svm": "SVM"}

# SVM needs scaled features. C = 10 was chosen with 5-fold cross-validation
# on the training split (C = 1, 10, 100 tried; 10 gave the best macro F1 and MAE).
SVM_PARAMS = dict(C=10, gamma="scale")

RF_PARAMS = dict(
    n_estimators=200,
    max_depth=12,
    random_state=42,
    n_jobs=-1,
)

XGB_PARAMS = dict(
    n_estimators=400,
    max_depth=4,
    learning_rate=0.05,
    subsample=0.9,
    colsample_bytree=0.9,
    random_state=42,
    n_jobs=-1,
)


def oversample_training_set(X_train, y_score_train, y_level_train, random_state=42):
    """Balance the risk levels in the TRAINING split with SMOTE.

    SMOTE creates new examples of the rare levels (e.g. HIGH) by interpolating
    between real examples of the same level and their nearest neighbours.
    The risk score is interpolated together with the features, so every
    synthetic row also gets a matching score for the regressor.
    The test split is never oversampled, so evaluation stays honest.
    """
    features_and_score = X_train.copy()
    features_and_score["risk_score"] = y_score_train.values

    smote = SMOTE(sampling_strategy="not majority", k_neighbors=5, random_state=random_state)
    X_res, y_level_res = smote.fit_resample(features_and_score, y_level_train)

    y_score_res = X_res.pop("risk_score")
    # Counts of past floods are whole numbers
    X_res["historical_events"] = X_res["historical_events"].round()
    return X_res[FEATURE_COLUMNS], y_score_res, y_level_res


def _fit_models(model_type, X, y_score, y_level, encoder):
    if model_type == "xgboost":
        from xgboost import XGBClassifier, XGBRegressor
        regressor = XGBRegressor(objective="reg:squarederror", **XGB_PARAMS)
        classifier = XGBClassifier(objective="multi:softprob", eval_metric="mlogloss", **XGB_PARAMS)
    elif model_type == "svm":
        regressor = make_pipeline(StandardScaler(), SVR(epsilon=0.5, **SVM_PARAMS))
        # Calibration gives class probabilities (the old SVC(probability=True) is deprecated)
        classifier = make_pipeline(
            StandardScaler(),
            CalibratedClassifierCV(SVC(**SVM_PARAMS), ensemble=False, cv=5),
        )
    elif model_type == "random_forest":
        regressor = RandomForestRegressor(**RF_PARAMS)
        classifier = RandomForestClassifier(**RF_PARAMS)
    else:
        raise ValueError(f"Unknown model type: {model_type}")
    regressor.fit(X, y_score)
    classifier.fit(X, encoder.transform(y_level))
    return regressor, classifier


def _evaluate(regressor, classifier, encoder, X_test, y_score_test, y_level_test, labels):
    pred_scores = regressor.predict(X_test)
    pred_levels = encoder.inverse_transform(classifier.predict(X_test))
    report = classification_report(
        y_level_test, pred_levels, labels=labels, output_dict=True, zero_division=0
    )
    return {
        "mae": round(float(mean_absolute_error(y_score_test, pred_scores)), 3),
        "r2": round(float(r2_score(y_score_test, pred_scores)), 4),
        "accuracy": round(float(accuracy_score(y_level_test, pred_levels)), 4),
        "per_class": {
            lvl: {
                "precision": round(report[lvl]["precision"], 3),
                "recall": round(report[lvl]["recall"], 3),
                "f1": round(report[lvl]["f1-score"], 3),
                "support": int(report[lvl]["support"]),
            }
            for lvl in labels
        },
        "macro_f1": round(report["macro avg"]["f1-score"], 3),
        "confusion_matrix": confusion_matrix(y_level_test, pred_levels, labels=labels).tolist(),
    }


def _print_eval(title, m, labels):
    print(f"\n[{title}]")
    print(f"- Score MAE (Mean Absolute Error) : {m['mae']:.2f} poin")
    print(f"- Score R2 (Koefisien Determinasi) : {m['r2']:.4f}")
    print(f"- Level Classification Accuracy   : {m['accuracy'] * 100:.2f}%")
    print(f"- Macro F1                        : {m['macro_f1']:.3f}")
    print("  Level     Precision  Recall   F1     n")
    for lvl in labels:
        c = m["per_class"][lvl]
        print(f"  {lvl:<9} {c['precision']:.3f}      {c['recall']:.3f}    {c['f1']:.3f}  {c['support']}")
    print("  Confusion matrix (baris = sebenarnya, kolom = prediksi):", labels)
    for lvl, row in zip(labels, m["confusion_matrix"]):
        print(f"  {lvl:<9} {row}")


def prepare_data():
    """Build the dataset, split it, and oversample the training part once."""
    df = build_training_dataset(samples_per_region=15)

    X = df[FEATURE_COLUMNS]
    y_score = df["risk_score"]
    y_level = df["risk_level"]

    # Split FIRST, then oversample only the training part (no leakage into the test set)
    X_train, X_test, y_score_train, y_score_test, y_level_train, y_level_test = train_test_split(
        X, y_score, y_level, test_size=0.2, random_state=42, stratify=y_level
    )

    labels = [lvl for lvl in LEVEL_ORDER if lvl in set(y_level)]
    encoder = LabelEncoder().fit(labels)

    counts_before = y_level_train.value_counts().reindex(labels, fill_value=0).to_dict()
    X_res, y_score_res, y_level_res = oversample_training_set(X_train, y_score_train, y_level_train)
    counts_after = pd.Series(y_level_res).value_counts().reindex(labels, fill_value=0).to_dict()

    print("\n[OVERSAMPLING SMOTE - data latih saja]")
    for lvl in labels:
        print(f"  {lvl:<9}: {counts_before[lvl]:>5} -> {counts_after[lvl]:>5}")
    print(f"  Total    : {len(X_train):>5} -> {len(X_res):>5}")

    return dict(
        X_train=X_train, X_test=X_test,
        y_score_train=y_score_train, y_score_test=y_score_test,
        y_level_train=y_level_train, y_level_test=y_level_test,
        X_res=X_res, y_score_res=y_score_res, y_level_res=y_level_res,
        labels=labels, encoder=encoder,
        counts_before=counts_before, counts_after=counts_after,
    )


def train_and_save_model(model_type, d):
    name = MODEL_NAMES[model_type]
    print("\n==========================================")
    print(f" {name} + SMOTE oversampling")
    print("==========================================")
    labels, encoder = d["labels"], d["encoder"]
    test = (d["X_test"], d["y_score_test"], d["y_level_test"], labels)

    # Baseline: same model without oversampling, for comparison in the report
    base_reg, base_clf = _fit_models(model_type, d["X_train"], d["y_score_train"], d["y_level_train"], encoder)
    baseline = _evaluate(base_reg, base_clf, encoder, *test)

    regressor, classifier = _fit_models(model_type, d["X_res"], d["y_score_res"], d["y_level_res"], encoder)
    metrics = _evaluate(regressor, classifier, encoder, *test)

    _print_eval(f"EVALUASI: {name} TANPA oversampling (pembanding)", baseline, labels)
    _print_eval(f"EVALUASI: {name} + SMOTE (model yang dipakai)", metrics, labels)

    if hasattr(regressor, "feature_importances_"):
        raw_importances = regressor.feature_importances_
    else:
        # SVM has no built-in importance: measure how much the test MAE gets
        # worse when each feature is shuffled (permutation importance).
        perm = permutation_importance(
            regressor, d["X_test"], d["y_score_test"], n_repeats=10, random_state=42,
            scoring="neg_mean_absolute_error",
        )
        raw_importances = np.clip(perm.importances_mean, 0, None)
    total = float(np.sum(raw_importances)) or 1.0
    importances = {k: float(v) / total for k, v in zip(FEATURE_COLUMNS, raw_importances)}
    print("\n[FEATURE IMPORTANCE HASIL TRAINING]")
    for feat, imp in sorted(importances.items(), key=lambda x: x[1], reverse=True):
        print(f"  * {feat:<18}: {imp * 100:.2f}%")

    metrics.update({
        "train_rows": int(len(d["X_train"])),
        "train_rows_after_smote": int(len(d["X_res"])),
        "test_rows": int(len(d["X_test"])),
        "class_counts_before_smote": d["counts_before"],
        "class_counts_after_smote": d["counts_after"],
        "baseline_without_oversampling": baseline,
    })

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    artifact = {
        "model_key": model_type,
        "model_name": name,
        "oversampling": "SMOTE",
        "regressor": regressor,
        "classifier": classifier,
        "label_classes": [str(c) for c in encoder.classes_],
        "feature_columns": FEATURE_COLUMNS,
        "feature_importances": importances,
        "metrics": metrics,
        "feature_medians": d["X_train"].median().to_dict(),
    }
    path = model_path(model_type)
    joblib.dump(artifact, path)
    print(f"\n[SUKSES] Model tersimpan di: {path}")
    return metrics


def _summary_row(name, m):
    return (name, m["accuracy"], m["macro_f1"], m["per_class"].get("HIGH", {}).get("recall"), m["mae"])


def main(model_types):
    print("==========================================")
    print(" FLOODPREDICT AI - LOCAL MODEL TRAINING")
    print("==========================================")
    data = prepare_data()

    try:
        comparison = json.loads(COMPARISON_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        comparison = {}

    for model_type in model_types:
        metrics = train_and_save_model(model_type, data)
        comparison[model_type] = {
            "name": MODEL_NAMES[model_type],
            "accuracy": metrics["accuracy"],
            "macro_f1": metrics["macro_f1"],
            "high_recall": metrics["per_class"].get("HIGH", {}).get("recall"),
            "high_precision": metrics["per_class"].get("HIGH", {}).get("precision"),
            "mae": metrics["mae"],
            "r2": metrics["r2"],
            "baseline_without_oversampling": {
                "accuracy": metrics["baseline_without_oversampling"]["accuracy"],
                "macro_f1": metrics["baseline_without_oversampling"]["macro_f1"],
                "high_recall": metrics["baseline_without_oversampling"]["per_class"].get("HIGH", {}).get("recall"),
                "mae": metrics["baseline_without_oversampling"]["mae"],
            },
        }

    COMPARISON_PATH.write_text(json.dumps(comparison, indent=2), encoding="utf-8")

    print("\n==========================================")
    print(" RINGKASAN (semua + SMOTE, data uji yang sama)")
    print("==========================================")
    print(f"  {'Model':<15}{'Akurasi':>9}{'Macro F1':>10}{'Recall HIGH':>13}{'MAE':>7}")
    for key in MODEL_TYPES:
        if key in comparison:
            c = comparison[key]
            print(f"  {c['name']:<15}{c['accuracy'] * 100:>8.1f}%{c['macro_f1']:>10.3f}{c['high_recall']:>13.3f}{c['mae']:>7.2f}")
    print(f"\nPerbandingan tersimpan di: {COMPARISON_PATH}")


if __name__ == "__main__":
    requested = [arg.lower() for arg in sys.argv[1:]] or MODEL_TYPES
    unknown = [m for m in requested if m not in MODEL_TYPES]
    if unknown:
        sys.exit(f"Model tidak dikenal: {unknown}. Pilihan: {MODEL_TYPES}")
    main(requested)
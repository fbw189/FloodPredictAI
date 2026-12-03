
# ==========================================
# FLOODPREDICT AI - RISK SCORING
# ==========================================

WEIGHTS = {
    "rainfall": 0.30,
    "hazard_index": 0.25,
    "elevation": 0.15,
    "river_distance": 0.15,
    "historical_events": 0.15
}


# ==========================================
# 1. RAINFALL SCORE
# ==========================================

def calculate_rainfall_score(rainfall):
    """
    Curah hujan 24 jam dalam mm.
    Threshold heuristik awal.
    """

    if rainfall is None:
        return None

    if rainfall < 0:
        return None
    elif rainfall == 0:
        return 0
    elif rainfall <= 20:
        return 20
    elif rainfall <= 50:
        return 40
    elif rainfall <= 100:
        return 70
    else:
        return 100


# ==========================================
# 2. FLOOD HAZARD INDEX SCORE
# ==========================================

def calculate_hazard_score(hazard_score):
    """
    Menerima skor kategori indeks bahaya dari data_loader.py.
    Rentang skor: 0-100.
    """

    if hazard_score is None:
        return None

    if not 0 <= hazard_score <= 100:
        return None

    return round(hazard_score, 2)


# ==========================================
# 3. RELATIVE ELEVATION SCORE
# ==========================================

def calculate_elevation_score(relative_lowland):
    """
    Semakin rendah lokasi dibandingkan area sekitar,
    semakin tinggi skor paparan elevasinya.

    relative_lowland positif = lokasi lebih rendah.
    """

    if relative_lowland is None:
        return None

    if relative_lowland <= 0:
        return 0
    elif relative_lowland <= 1:
        return 20
    elif relative_lowland <= 2:
        return 40
    elif relative_lowland <= 5:
        return 70
    else:
        return 100


# ==========================================
# 4. RIVER DISTANCE SCORE
# ==========================================

def calculate_river_score(distance):
    """
    Jarak ke sungai/saluran air dalam meter.
    Semakin dekat, semakin tinggi skor paparan.
    """

    if distance is None or distance < 0:
        return None

    if distance <= 100:
        return 100
    elif distance <= 250:
        return 80
    elif distance <= 500:
        return 60
    elif distance <= 1000:
        return 40
    elif distance <= 2000:
        return 20
    else:
        return 10


# ==========================================
# 5. HISTORICAL FLOOD SCORE
# ==========================================

def calculate_historical_score(event_count):
    """
    Mengubah jumlah kejadian banjir menjadi skor.
    Threshold awal untuk data historis.
    """

    if event_count is None or event_count < 0:
        return None

    if event_count == 0:
        return 0
    elif event_count <= 2:
        return 20
    elif event_count <= 5:
        return 40
    elif event_count <= 10:
        return 70
    else:
        return 100


# ==========================================
# 6. RISK LEVEL
# ==========================================

def get_risk_level(score):

    if score < 25:
        return "LOW"
    elif score < 50:
        return "MEDIUM"
    elif score < 75:
        return "HIGH"
    else:
        return "VERY HIGH"


# ==========================================
# 7. FINAL RISK SCORE
# ==========================================

def calculate_risk_score(
    rainfall,
    hazard_index,
    relative_lowland,
    river_distance,
    historical_events
):
    """
    Menggabungkan seluruh faktor menjadi
    Flood Risk Score 0-100.

    Bobot dinormalisasi ulang jika ada data
    yang tidak tersedia.
    """

    factor_scores = {
        "rainfall": calculate_rainfall_score(rainfall),
        "hazard_index": calculate_hazard_score(hazard_index),
        "elevation": calculate_elevation_score(relative_lowland),
        "river_distance": calculate_river_score(river_distance),
        "historical_events": calculate_historical_score(
            historical_events
        )
    }

    # Hanya gunakan faktor yang memiliki data valid
    available_scores = {
        key: value
        for key, value in factor_scores.items()
        if value is not None
    }

    if not available_scores:
        return {
            "risk_score": None,
            "risk_level": "UNAVAILABLE",
            "factor_scores": factor_scores,
            "available_factors": [],
            "data_coverage": 0
        }

    # Normalisasi bobot berdasarkan faktor yang tersedia
    available_weight = sum(
        WEIGHTS[key] for key in available_scores
    )

    weighted_score = sum(
        score * WEIGHTS[key]
        for key, score in available_scores.items()
    )

    final_score = round(
        weighted_score / available_weight,
        2
    )

    coverage = round(
        available_weight * 100,
        1
    )

    return {
        "risk_score": final_score,
        "risk_level": get_risk_level(final_score),
        "factor_scores": factor_scores,
        "available_factors": list(available_scores.keys()),
        "data_coverage": coverage
    }

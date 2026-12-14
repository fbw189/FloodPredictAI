from pathlib import Path
import re
import unicodedata

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

HAZARD_FILE = DATA_DIR / "Filedata Indeks Bahaya Banjir Tahun 2023.csv"
DISASTER_FILE = DATA_DIR / "Data Bencana.xlsx"

HAZARD_CATEGORY_SCORE = {
    "Rendah": 25,
    "Sedang": 60,
    "Tinggi": 90
}


def load_hazard_dataset():
    """Membaca dataset indeks bahaya banjir."""
    if not HAZARD_FILE.exists():
        raise FileNotFoundError(
            f"File tidak ditemukan: {HAZARD_FILE}"
        )

    try:
        df = pd.read_csv(
            HAZARD_FILE,
            sep=None,
            engine="python",
            encoding="utf-8-sig"
        )
    except UnicodeDecodeError:
        df = pd.read_csv(
            HAZARD_FILE,
            sep=None,
            engine="python",
            encoding="latin1"
        )

    df.columns = df.columns.astype(str).str.strip()
    return df


def load_disaster_dataset():
    if not DISASTER_FILE.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {DISASTER_FILE}")

    df = pd.read_excel(DISASTER_FILE, header=1)
    df.columns = df.columns.astype(str).str.strip()
    df = df.dropna(how="all").reset_index(drop=True)
    return df


def normalize_text(value):
    """Menyeragamkan teks agar mudah dicocokkan."""
    if pd.isna(value):
        return ""

    value = str(value).lower().strip()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def normalize_region(name):
    return normalize_text(name)


def normalize_number(series):
    """Mengubah kolom angka menjadi numeric."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")

    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace("%", "", regex=False)
        .str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(cleaned, errors="coerce")


def get_hazard_index(location):
    df = load_hazard_dataset()
    target = normalize_region(location)

    matched = df[
        df["kecamatan"].apply(normalize_region) == target
    ]

    if matched.empty and "kelurahan" in df.columns:
        matched = df[
            df["kelurahan"].apply(normalize_region) == target
        ]

    if matched.empty:
        return None

    categories = matched[
        "kategori_indeks_bahaya_banjir"
    ].dropna().astype(str)

    scores = categories.map(HAZARD_CATEGORY_SCORE).dropna()
    if scores.empty:
        return None

    return float(scores.mean())


def count_flood_events(location):
    df = load_disaster_dataset()

    required_columns = ["Kejadian", "Lokasi", "Kabupaten"]
    for column in required_columns:
        if column not in df.columns:
            raise ValueError(f"Kolom '{column}' tidak ditemukan.")

    target = normalize_region(location)

    flood_data = df[
        df["Kejadian"].astype(str).str.contains(
            "banjir", case=False, na=False
        )
    ].copy()

    location_match = flood_data["Lokasi"].apply(
        lambda x: target in normalize_region(x)
    )
    district_match = flood_data["Kabupaten"].apply(
        lambda x: normalize_region(x) == target
    )

    matched = flood_data[location_match | district_match]
    return int(len(matched))

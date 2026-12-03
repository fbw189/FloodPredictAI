
from pathlib import Path
import re
import unicodedata

import pandas as pd


# ============================================================
# FILE PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

HAZARD_FILE = DATA_DIR / "Filedata Indeks Bahaya Banjir Tahun 2023.csv"
DISASTER_FILE = DATA_DIR / "Data Bencana.xlsx"

# Konversi kategori indeks bahaya menjadi skor
HAZARD_CATEGORY_SCORE = {
    "Rendah": 25,
    "Sedang": 60,
    "Tinggi": 90
}


# ============================================================
# LOAD DATASETS
# ============================================================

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

    # Rapikan nama kolom
    df.columns = df.columns.astype(str).str.strip()

    return df


def load_disaster_dataset():
    if not DISASTER_FILE.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {DISASTER_FILE}")

    # Gunakan baris kedua Excel sebagai header
    df = pd.read_excel(DISASTER_FILE, header=1)

    # Bersihkan nama kolom
    df.columns = df.columns.astype(str).str.strip()

    # Hapus baris yang seluruh kolomnya kosong
    df = df.dropna(how="all").reset_index(drop=True)

    return df


# ============================================================
# NORMALIZE DATA
# ============================================================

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


# ============================================================
# FIND COLUMN AUTOMATICALLY
# ============================================================

def find_column(df, possible_names):
    """
    Mencari nama kolom berdasarkan beberapa kemungkinan
    penamaan.
    """

    normalized_columns = {
        normalize_text(column): column
        for column in df.columns
    }

    for name in possible_names:
        normalized_name = normalize_text(name)

        if normalized_name in normalized_columns:
            return normalized_columns[normalized_name]

    return None


REGION_ALIASES = [
    "nama_kecamatan",
    "kecamatan",
    "nama kecamatan",
    "nama_kelurahan",
    "kelurahan",
    "nama kelurahan",
    "wilayah",
    "nama_wilayah",
    "kabupaten_kota",
    "kabupaten",
    "kota",
    "nama daerah"
]

HAZARD_VALUE_ALIASES = [
    "nilai_indeks_bahaya_banjir",
    "nilai indeks bahaya banjir",
    "nilai_indeks_bahaya",
    "nilai indeks bahaya",
    "indeks_bahaya",
    "indeks bahaya",
    "nilai",
    "value"
]

DISASTER_TYPE_ALIASES = [
    "jenis_bencana",
    "jenis bencana",
    "bencana",
    "nama_bencana",
    "kejadian",
    "jenis kejadian"
]


# ============================================================
# GET FLOOD HAZARD INDEX
# ============================================================

def get_hazard_index(location):
    df = load_hazard_dataset()

    target = normalize_region(location)

    # Cari berdasarkan kecamatan terlebih dahulu
    matched = df[
        df["kecamatan"].apply(normalize_region) == target
    ]

    # Jika tidak ditemukan, cari berdasarkan kelurahan
    if matched.empty:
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


# ============================================================
# COUNT HISTORICAL FLOOD EVENTS
# ============================================================

def count_flood_events(location):
    df = load_disaster_dataset()

    required_columns = ["Kejadian", "Lokasi", "Kabupaten"]
    for column in required_columns:
        if column not in df.columns:
            raise ValueError(f"Kolom '{column}' tidak ditemukan.")

    target = normalize_region(location)

    # Ambil hanya kejadian banjir
    flood_data = df[
        df["Kejadian"].astype(str).str.contains(
            "banjir", case=False, na=False
        )
    ].copy()

    # Cocokkan nama kecamatan/kelurahan dengan kolom Lokasi
    location_match = flood_data["Lokasi"].apply(
        lambda x: target in normalize_region(x)
    )

    # Cocokkan nama kabupaten/kota
    district_match = flood_data["Kabupaten"].apply(
        lambda x: normalize_region(x) == target
    )

    matched = flood_data[location_match | district_match]

    return int(len(matched))


# ============================================================
# INSPECT DATASETS
# ============================================================

def inspect_datasets():

    hazard = load_hazard_dataset()
    disaster = load_disaster_dataset()

    print("\n========== HAZARD DATASET ==========")
    print("Kolom:", hazard.columns.tolist())

    hazard_column = "nilai_indeks_bahaya_banjir"

    print("Nilai minimum:", hazard[hazard_column].min())
    print("Nilai maksimum:", hazard[hazard_column].max())
    print("Kategori:", hazard["kategori_indeks_bahaya_banjir"].unique())

    print("\n========== DISASTER DATASET ==========")
    print("Kolom:", disaster.columns.tolist())
    print("\n5 baris pertama:")
    print(disaster.head().to_string())


if __name__ == "__main__":
    inspect_datasets()
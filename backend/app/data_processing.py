"""
data_processing.py
------------------
Load and clean the Sun Thai Tea sales dataset.

Responsible for:
- Reading the raw dataset (.xls or .csv)
- Type conversion & missing value handling
- Feature engineering (weather category, promotion encoding)
- Producing a clean, sorted DataFrame ready for modeling
"""

from pathlib import Path
import pandas as pd

# Columns we expect the exogenous model to use
EXOG_COLUMNS = ["Weather_Category_Num", "Promotion"]

WEATHER_MAPPING = {"Panas": 2, "Berawan": 1, "Hujan": 0}


def classify_weather(temp: float) -> str:
    """Bucket a raw temperature reading into a weather category."""
    if temp >= 30:
        return "Panas"
    elif 25 <= temp < 30:
        return "Berawan"
    else:
        return "Hujan"


def load_raw(path: str | Path) -> pd.DataFrame:
    """Load the raw dataset from .xls, .xlsx, or .csv."""
    path = Path(path)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    if path.suffix.lower() == ".xls":
        return pd.read_excel(path, engine="xlrd")
    return pd.read_excel(path)  # xlsx / others -> openpyxl default


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Apply cleaning + feature engineering steps to a raw dataframe."""
    df = df.copy()

    # Normalize the date column
    if not pd.api.types.is_datetime64_any_dtype(df["Day/Date"]):
        df["Day/Date"] = pd.to_datetime(df["Day/Date"], format="%m/%d/%Y", errors="coerce")
        # fall back to a flexible parse for rows that didn't match the strict format
        mask = df["Day/Date"].isna()
        if mask.any():
            df.loc[mask, "Day/Date"] = pd.to_datetime(
                df.loc[mask, "Day/Date"], errors="coerce"
            )

    # Fill numeric gaps with the column median (only for columns that exist)
    for col in ["Outlet", "Operational"]:
        if col in df.columns:
            df[col] = df[col].fillna(df[col].median())

    # Normalize text columns
    if "Cuaca" in df.columns:
        df["Cuaca"] = df["Cuaca"].astype(str).str.strip().str.capitalize()

    if "Promotion" in df.columns:
        # Accept either "Promosi"/"Tidak Promosi" text or already-numeric values
        if df["Promotion"].dtype == object:
            df["Promotion"] = (
                df["Promotion"].astype(str).str.strip().str.title().eq("Promosi").astype(int)
            )
    else:
        df["Promotion"] = 0

    # Weather category -> numeric
    if "Weather" in df.columns:
        df["Weather_Category"] = df["Weather"].apply(classify_weather)
        df["Weather_Category_Num"] = df["Weather_Category"].map(WEATHER_MAPPING)
    elif "Weather_Category_Num" not in df.columns:
        df["Weather_Category_Num"] = 1  # neutral default if nothing to derive from

    df = df.sort_values(by="Day/Date").reset_index(drop=True)
    return df


def load_and_clean(path: str | Path) -> pd.DataFrame:
    """Convenience wrapper: load raw file then clean it."""
    return clean_data(load_raw(path))


def to_records(df: pd.DataFrame) -> list[dict]:
    """Convert a dataframe to plain JSON-serializable records (dates as strings)."""
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[col]):
            out[col] = out[col].dt.strftime("%m/%d/%Y")
    return out.where(pd.notnull(out), None).to_dict(orient="records")

import re
import unicodedata
from typing import Iterable

import pandas as pd


def normalize_text(value: str) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip().upper()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"\s+", " ", text)
    return text


def normalize_municipio_series(series: pd.Series) -> pd.Series:
    return series.astype(str).map(normalize_text)


def parse_brl_value(value) -> float:
    if pd.isna(value):
        return 0.0
    text = str(value)
    text = text.replace("R$", "").replace(".", "").replace(",", ".").strip()
    if text == "":
        return 0.0
    try:
        return float(text)
    except ValueError:
        return 0.0


def drop_unnamed_columns(df: pd.DataFrame) -> pd.DataFrame:
    return df.loc[:, ~df.columns.astype(str).str.contains(r"^Unnamed", case=False, regex=True)]


def ensure_columns(df: pd.DataFrame, required_columns: Iterable[str]) -> None:
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(f"Colunas obrigatorias ausentes: {missing}")

import re
from pathlib import Path
from typing import Dict, Optional

import pandas as pd

from src.clean_data import drop_unnamed_columns, normalize_municipio_series, parse_brl_value


def _extract_year_from_filename(path: Path) -> Optional[int]:
    match = re.search(r"(20\d{2})", path.stem)
    return int(match.group(1)) if match else None


def load_gastos_from_folder(
    folder_path: Path,
    pattern: str = "transferencia_MS_*.csv",
    years: Optional[list[int]] = None,
) -> pd.DataFrame:
    csv_files = sorted(folder_path.glob(pattern))
    if not csv_files:
        raise FileNotFoundError(f"Nenhum arquivo encontrado em {folder_path} com padrao {pattern}")

    frames: list[pd.DataFrame] = []
    for file_path in csv_files:
        year = _extract_year_from_filename(file_path)
        if years and year not in years:
            continue

        df = pd.read_csv(file_path, sep=";", encoding="utf-8", dtype=str)
        df.columns = [c.strip().replace('"', "") for c in df.columns]
        df = drop_unnamed_columns(df)

        if "Ano" not in df.columns:
            if year is None:
                raise ValueError(f"Nao foi possivel identificar o ano do arquivo {file_path.name}")
            df["Ano"] = year

        frames.append(df)

    if not frames:
        raise ValueError("Nenhum arquivo de gastos valido para os anos informados.")

    gastos = pd.concat(frames, ignore_index=True)
    gastos = gastos.drop_duplicates()
    gastos = gastos[gastos["UF"].astype(str).str.upper().eq("MS")].copy()
    return gastos


def load_populacao_ibge(pop_2021_path: Path, pop_2024_path: Path) -> pd.DataFrame:
    def _read_pop(path: Path, year: int) -> pd.DataFrame:
        raw = pd.read_excel(path, sheet_name=1, header=1, dtype=str)
        raw.columns = [str(c).strip() for c in raw.columns]
        raw = raw.rename(
            columns={
                "NOME DO MUNICÍPIO": "Municipio",
                "NOME DO MUNIC�PIO": "Municipio",
                "POPULAÇÃO ESTIMADA": "Populacao",
                "POPULA��O ESTIMADA": "Populacao",
                "UF": "UF",
            }
        )
        required_cols = {"UF", "Municipio", "Populacao"}
        if not required_cols.issubset(set(raw.columns)):
            raise ValueError(f"Arquivo de populacao sem colunas esperadas: {path.name}")

        raw = raw[raw["UF"].astype(str).str.upper().eq("MS")].copy()
        raw["Populacao"] = (
            raw["Populacao"]
            .astype(str)
            .str.replace(r"\(.*?\)", "", regex=True)
            .str.replace(".", "", regex=False)
            .str.replace(",", "", regex=False)
            .str.strip()
        )
        raw["Populacao"] = pd.to_numeric(raw["Populacao"], errors="coerce")
        raw = raw.dropna(subset=["Populacao", "Municipio"])
        raw["Ano"] = year
        raw["Municipio"] = normalize_municipio_series(raw["Municipio"])
        return raw[["Municipio", "Ano", "Populacao"]]

    pop_2021 = _read_pop(pop_2021_path, 2021)
    pop_2024 = _read_pop(pop_2024_path, 2024)

    merged = pop_2021.merge(pop_2024, on="Municipio", how="outer", suffixes=("_2021", "_2024"))
    merged["Populacao_2022"] = (merged["Populacao_2021"] + (merged["Populacao_2024"] - merged["Populacao_2021"]) / 3).round()
    merged["Populacao_2023"] = (merged["Populacao_2021"] + 2 * (merged["Populacao_2024"] - merged["Populacao_2021"]) / 3).round()

    population_rows = []
    for _, row in merged.iterrows():
        municipio = row["Municipio"]
        for year, col in [
            (2021, "Populacao_2021"),
            (2022, "Populacao_2022"),
            (2023, "Populacao_2023"),
            (2024, "Populacao_2024"),
        ]:
            population_rows.append({"Municipio": municipio, "Ano": year, "Populacao": row[col]})

    population_df = pd.DataFrame(population_rows).dropna(subset=["Populacao"])
    population_df["Populacao"] = population_df["Populacao"].astype(float)
    return population_df


def build_pib_estimado(
    gastos_df: pd.DataFrame,
    pib_ms_2021: float = 142_204_000_000.0,
    annual_growth: Optional[Dict[int, float]] = None,
) -> pd.DataFrame:
    if annual_growth is None:
        annual_growth = {2022: 0.03, 2023: 0.03, 2024: 0.03}

    base = gastos_df[gastos_df["Ano"] == 2021].copy()
    if base.empty:
        first_year = int(gastos_df["Ano"].min())
        base = gastos_df[gastos_df["Ano"] == first_year].copy()

    by_city = base.groupby("Municipio")["Valor Transferido"].sum()
    total = by_city.sum()
    if total == 0:
        raise ValueError("Nao foi possivel estimar PIB: soma de valores base igual a zero.")

    share = by_city / total
    pib_2021_city = (share * pib_ms_2021).to_dict()

    rows = []
    for municipio, pib_2021 in pib_2021_city.items():
        rows.append({"Municipio": municipio, "Ano": 2021, "PIB": pib_2021})
        current = pib_2021
        for year in sorted(annual_growth):
            current = current * (1 + annual_growth[year])
            rows.append({"Municipio": municipio, "Ano": year, "PIB": current})

    return pd.DataFrame(rows)


def clean_gastos_loaded(gastos_df: pd.DataFrame) -> pd.DataFrame:
    gastos_df = gastos_df.copy()
    gastos_df["Ano"] = pd.to_numeric(gastos_df["Ano"], errors="coerce")
    gastos_df = gastos_df.dropna(subset=["Ano"])
    gastos_df["Ano"] = gastos_df["Ano"].astype(int)
    gastos_df["Municipio"] = normalize_municipio_series(gastos_df["Município"])
    gastos_df["Valor Transferido"] = gastos_df["Valor Transferido"].map(parse_brl_value).astype(float)
    return gastos_df

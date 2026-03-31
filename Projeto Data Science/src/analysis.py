from typing import Dict

import pandas as pd


def _ipca_correction_factor(year: int, base_year: int, ipca_map: Dict[int, float]) -> float:
    if year >= base_year:
        return 1.0

    factor = 1.0
    for y in range(year + 1, base_year + 1):
        factor *= 1 + ipca_map.get(y, 0.0)
    return factor


def enrich_data(
    gastos_df: pd.DataFrame,
    populacao_df: pd.DataFrame,
    pib_df: pd.DataFrame,
    ipca_map: Dict[int, float],
    base_year: int = 2024,
) -> pd.DataFrame:
    df = gastos_df.copy()

    df["Fator IPCA"] = df["Ano"].map(lambda y: _ipca_correction_factor(int(y), base_year, ipca_map))
    df["Valor Corrigido"] = df["Valor Transferido"] * df["Fator IPCA"]

    enriched = df.merge(populacao_df, on=["Municipio", "Ano"], how="left")
    enriched = enriched.merge(pib_df, on=["Municipio", "Ano"], how="left")

    enriched["Gasto Per Capita"] = enriched["Valor Transferido"] / enriched["Populacao"]
    enriched["Percentual PIB"] = (enriched["Valor Transferido"] / enriched["PIB"]) * 100
    return enriched


def _top3_by_municipio(df: pd.DataFrame, col_group: str) -> pd.DataFrame:
    grouped = (
        df.groupby(["Municipio", col_group], as_index=False)["Valor Transferido"]
        .sum()
        .sort_values(["Municipio", "Valor Transferido"], ascending=[True, False])
    )
    return grouped.groupby("Municipio", as_index=False).head(3)


def analyze_data(enriched_df: pd.DataFrame) -> dict:
    total_estado = float(enriched_df["Valor Transferido"].sum())

    total_por_municipio = (
        enriched_df.groupby("Municipio", as_index=False)["Valor Transferido"]
        .sum()
        .sort_values("Valor Transferido", ascending=False)
    )

    top3_fav_estado = (
        enriched_df.groupby("Tipo de Favorecido", as_index=False)["Valor Transferido"]
        .sum()
        .nlargest(3, "Valor Transferido")
    )

    top3_fav_municipio = _top3_by_municipio(enriched_df, "Tipo de Favorecido")

    top_acoes_estado = (
        enriched_df.groupby("Ação Orçamentária", as_index=False)["Valor Transferido"]
        .sum()
        .nlargest(10, "Valor Transferido")
    )

    top_acoes_municipio = _top3_by_municipio(enriched_df, "Ação Orçamentária")

    return {
        "total_estado": total_estado,
        "total_por_municipio": total_por_municipio,
        "top3_fav_estado": top3_fav_estado,
        "top3_fav_municipio": top3_fav_municipio,
        "top_acoes_estado": top_acoes_estado,
        "top_acoes_municipio": top_acoes_municipio,
    }

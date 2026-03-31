from pathlib import Path

import pandas as pd


def _format_money(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def export_txt(output_path: Path, results: dict) -> None:
    lines = []
    lines.append("RELATORIO DE ANALISE - GASTOS PUBLICOS MS")
    lines.append("=" * 50)
    lines.append(f"1) Total recebido pelo estado: {_format_money(results['total_estado'])}")
    lines.append("")

    lines.append("2) Total por municipio (Top 20):")
    for _, row in results["total_por_municipio"].head(20).iterrows():
        lines.append(f"- {row['Municipio']}: {_format_money(row['Valor Transferido'])}")
    lines.append("")

    lines.append("3) Top 3 tipos favorecidos (estado):")
    for _, row in results["top3_fav_estado"].iterrows():
        lines.append(f"- {row['Tipo de Favorecido']}: {_format_money(row['Valor Transferido'])}")
    lines.append("")

    lines.append("4) Top 3 tipos favorecidos por municipio:")
    for municipio, group in results["top3_fav_municipio"].groupby("Municipio"):
        lines.append(f"- {municipio}:")
        for _, row in group.iterrows():
            lines.append(f"  * {row['Tipo de Favorecido']}: {_format_money(row['Valor Transferido'])}")
    lines.append("")

    lines.append("5) Top acoes orcamentarias (estado):")
    for _, row in results["top_acoes_estado"].iterrows():
        lines.append(f"- {row['Ação Orçamentária']}: {_format_money(row['Valor Transferido'])}")
    lines.append("")

    lines.append("6) Top acoes por municipio:")
    for municipio, group in results["top_acoes_municipio"].groupby("Municipio"):
        lines.append(f"- {municipio}:")
        for _, row in group.iterrows():
            lines.append(f"  * {row['Ação Orçamentária']}: {_format_money(row['Valor Transferido'])}")

    output_path.write_text("\n".join(lines), encoding="utf-8")


def export_excel(output_path: Path, results: dict, enriched_df: pd.DataFrame) -> None:
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        enriched_df.to_excel(writer, sheet_name="base_enriquecida", index=False)
        results["total_por_municipio"].to_excel(writer, sheet_name="total_municipio", index=False)
        results["top3_fav_estado"].to_excel(writer, sheet_name="top3_fav_estado", index=False)
        results["top3_fav_municipio"].to_excel(writer, sheet_name="top3_fav_municipio", index=False)
        results["top_acoes_estado"].to_excel(writer, sheet_name="top_acoes_estado", index=False)
        results["top_acoes_municipio"].to_excel(writer, sheet_name="top_acoes_municipio", index=False)

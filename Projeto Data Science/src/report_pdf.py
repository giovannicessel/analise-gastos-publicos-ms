from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages


def _format_brl(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _format_pct(value: float) -> str:
    return f"{value:.2f}%"


def _risk_table(df: pd.DataFrame) -> pd.DataFrame:
    municipal = df.groupby("Municipio", as_index=False).agg(
        total_recebido=("Valor Transferido", "sum"),
        gasto_per_capita_medio=("Gasto Per Capita", "mean"),
        perc_pib_medio=("Percentual PIB", "mean"),
        qtd_lancamentos=("Valor Transferido", "count"),
    )
    for col in ["total_recebido", "gasto_per_capita_medio", "perc_pib_medio"]:
        mean = municipal[col].mean()
        std = municipal[col].std(ddof=0)
        municipal[f"z_{col}"] = 0.0 if std == 0 else (municipal[col] - mean) / std

    municipal["score_risco"] = (
        0.45 * municipal["z_total_recebido"].clip(lower=0)
        + 0.35 * municipal["z_gasto_per_capita_medio"].clip(lower=0)
        + 0.20 * municipal["z_perc_pib_medio"].clip(lower=0)
    )
    q95 = municipal["score_risco"].quantile(0.95)
    municipal["sinal_risco"] = municipal["score_risco"].ge(q95).map(lambda x: "ALTO" if x else "MODERADO/BAIXO")
    return municipal.sort_values("score_risco", ascending=False)


def _add_table_page(pdf: PdfPages, title: str, df: pd.DataFrame, max_rows: int = 12) -> None:
    fig, ax = plt.subplots(figsize=(11.69, 8.27))
    ax.axis("off")
    ax.set_title(title, fontsize=14, fontweight="bold", loc="left")
    subset = df.head(max_rows)
    table = ax.table(
        cellText=subset.values,
        colLabels=subset.columns,
        loc="center",
        cellLoc="left",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.4)
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def generate_final_pdf_report(df: pd.DataFrame, output_pdf: Path) -> None:
    output_pdf.parent.mkdir(parents=True, exist_ok=True)

    yearly = df.groupby("Ano", as_index=False)["Valor Transferido"].sum().sort_values("Ano")
    yearly["Variacao (%)"] = yearly["Valor Transferido"].pct_change() * 100
    yearly["Valor Transferido_fmt"] = yearly["Valor Transferido"].map(_format_brl)
    yearly["Variacao_fmt"] = yearly["Variacao (%)"].map(lambda x: "-" if pd.isna(x) else _format_pct(float(x)))

    risk = _risk_table(df)

    top_fav = (
        df.groupby("Tipo de Favorecido", as_index=False)["Valor Transferido"]
        .sum()
        .sort_values("Valor Transferido", ascending=False)
    )
    top_acoes = (
        df.groupby("Ação Orçamentária", as_index=False)["Valor Transferido"]
        .sum()
        .sort_values("Valor Transferido", ascending=False)
    )
    top_municipios = (
        df.groupby("Municipio", as_index=False)["Valor Transferido"]
        .sum()
        .sort_values("Valor Transferido", ascending=False)
    )

    quality_total = len(df)
    sem_info_pct = (
        df["Tipo de Favorecido"].astype(str).str.contains("SEM", case=False, na=False).sum() / quality_total * 100
        if quality_total
        else 0.0
    )
    nao_aplica_pct = (
        df["Municipio"].astype(str).str.contains("NAO SE APLICA|NÃO SE APLICA", case=False, na=False).sum()
        / quality_total
        * 100
        if quality_total
        else 0.0
    )

    with PdfPages(output_pdf) as pdf:
        # Capa/Resumo Executivo
        fig = plt.figure(figsize=(11.69, 8.27))
        plt.axis("off")
        biggest = yearly.dropna(subset=["Variacao (%)"]).sort_values("Variacao (%)", ascending=False).head(1)
        ano_pico = int(biggest["Ano"].iloc[0]) if not biggest.empty else "-"
        var_pico = _format_pct(float(biggest["Variacao (%)"].iloc[0])) if not biggest.empty else "-"
        texto = (
            "RELATORIO TECNICO CONSOLIDADO - TRANSFERENCIAS PUBLICAS MS (2021-2024)\n\n"
            "Objetivo: apresentar uma visao gerencial unica, com comparacao anual, concentracao dos recursos "
            "e priorizacao de anomalias estatisticas.\n\n"
            f"Maior acentuacao anual identificada: {ano_pico} ({var_pico} vs ano anterior).\n"
            "Padrao observado: crescimento relevante em 2022 e 2024.\n\n"
            "Nota metodologica importante:\n"
            "- A classificacao de risco e um mecanismo de triagem estatistica, nao uma prova de irregularidade.\n"
            "- O contexto de pandemia (2020-2021) pode afetar comparabilidade de parte das series e composicao dos repasses.\n"
            "- Lacunas de fonte oficial (campos 'Sem informacao' e 'Nao se aplica') foram preservadas e destacadas na secao final."
        )
        plt.text(0.03, 0.95, texto, va="top", fontsize=12)
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        # Evolucao anual
        fig, ax = plt.subplots(figsize=(11.69, 8.27))
        ax.plot(yearly["Ano"], yearly["Valor Transferido"], marker="o", linewidth=3)
        ax.set_title("Evolucao anual dos valores transferidos", fontsize=14, fontweight="bold")
        ax.set_xlabel("Ano")
        ax.set_ylabel("Valor Transferido (R$)")
        ax.grid(alpha=0.3)
        for _, row in yearly.iterrows():
            ax.annotate(_format_brl(float(row["Valor Transferido"])), (row["Ano"], row["Valor Transferido"]))
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        comp = yearly[["Ano", "Valor Transferido_fmt", "Variacao_fmt"]].rename(
            columns={
                "Valor Transferido_fmt": "Valor Total",
                "Variacao_fmt": "Variacao Anual",
            }
        )
        _add_table_page(pdf, "Comparacao anual consolidada", comp, max_rows=10)

        # Pizza: tipo favorecido
        fav = top_fav.head(8).copy()
        outros_fav = top_fav.iloc[8:]["Valor Transferido"].sum()
        if outros_fav > 0:
            fav = pd.concat(
                [fav, pd.DataFrame({"Tipo de Favorecido": ["OUTROS"], "Valor Transferido": [outros_fav]})],
                ignore_index=True,
            )
        fig, ax = plt.subplots(figsize=(11.69, 8.27))
        ax.pie(fav["Valor Transferido"], labels=fav["Tipo de Favorecido"], autopct="%1.1f%%", startangle=120)
        ax.set_title("Distribuicao por tipo de favorecido", fontsize=14, fontweight="bold")
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        # Pizza: acao
        ac = top_acoes.head(8).copy()
        outros_ac = top_acoes.iloc[8:]["Valor Transferido"].sum()
        if outros_ac > 0:
            ac = pd.concat(
                [ac, pd.DataFrame({"Ação Orçamentária": ["OUTROS"], "Valor Transferido": [outros_ac]})],
                ignore_index=True,
            )
        fig, ax = plt.subplots(figsize=(11.69, 8.27))
        ax.pie(ac["Valor Transferido"], labels=ac["Ação Orçamentária"], autopct="%1.1f%%", startangle=120)
        ax.set_title("Distribuicao por acao orcamentaria", fontsize=14, fontweight="bold")
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        # Tabelas gerenciais
        top_m = top_municipios.head(15).copy()
        top_m["Valor Transferido"] = top_m["Valor Transferido"].map(_format_brl)
        _add_table_page(pdf, "Top municipios por recursos recebidos", top_m, max_rows=15)

        risk_show = risk.head(15).copy()
        risk_show["total_recebido"] = risk_show["total_recebido"].map(_format_brl)
        risk_show["gasto_per_capita_medio"] = risk_show["gasto_per_capita_medio"].map(lambda v: _format_brl(float(v)))
        risk_show["perc_pib_medio"] = risk_show["perc_pib_medio"].map(lambda v: f"{float(v):.4f}%")
        risk_show["score_risco"] = risk_show["score_risco"].map(lambda v: f"{float(v):.3f}")
        risk_show = risk_show[
            [
                "Municipio",
                "total_recebido",
                "gasto_per_capita_medio",
                "perc_pib_medio",
                "qtd_lancamentos",
                "score_risco",
                "sinal_risco",
            ]
        ]
        _add_table_page(pdf, "Municipios priorizados por score de risco", risk_show, max_rows=15)

        # Diagnostico de lacunas
        fig = plt.figure(figsize=(11.69, 8.27))
        plt.axis("off")
        texto_lacunas = (
            "DIAGNOSTICO DE LACUNAS E RECOMENDACOES DE MELHORIA\n\n"
            f"- Registros com 'Sem informacao' em Tipo de Favorecido: {_format_pct(sem_info_pct)}.\n"
            f"- Registros com Municipio 'Nao se aplica': {_format_pct(nao_aplica_pct)}.\n"
            "- Parte das variaveis de populacao e PIB depende de interpolacao/estimativa, "
            "pois as fontes oficiais disponibilizadas nao cobrem todos os anos com a mesma granularidade.\n"
            "- O periodo de pandemia (2020-2021) deve ser considerado na interpretacao de variacoes abruptas.\n\n"
            "RECOMENDACOES PARA GESTAO:\n"
            "1) Segmentar monitoramento por funcao de governo (saude, educacao, assistencia).\n"
            "2) Implementar metas de resultado para comparar repasse financeiro x entrega publica.\n"
            "3) Priorizar auditoria documental nos casos com sinal ALTO e maior crescimento anual.\n"
            "4) Atualizar o pipeline periodicamente para reduzir incerteza de estimativas."
        )
        plt.text(0.03, 0.95, texto_lacunas, va="top", fontsize=12)
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


BASE_DIR = Path(__file__).resolve().parent
DOCX_ORIGINAL = BASE_DIR / "Gastos Publicos MS - Projeto Data Science.docx"
BASE_CSV = BASE_DIR / "tabela_combinada_pipeline.csv"
DOCX_FINAL = BASE_DIR / "Relatorio_Tecnico_ABNT_Final.docx"
PDF_FINAL = BASE_DIR / "Relatorio_Tecnico_ABNT_Final.pdf"


def formatar_moeda(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_percentual(valor: float) -> str:
    return f"{valor:.2f}%"


def configurar_estilo_abnt(documento: Document) -> None:
    section = documento.sections[0]
    section.top_margin = Cm(3)
    section.left_margin = Cm(3)
    section.bottom_margin = Cm(2)
    section.right_margin = Cm(2)

    estilo_normal = documento.styles["Normal"]
    estilo_normal.font.name = "Times New Roman"
    estilo_normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    estilo_normal.font.size = Pt(12)


def adicionar_paragrafo_abnt(documento: Document, texto: str) -> None:
    p = documento.add_paragraph(texto)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(0)


def extrair_texto_original(caminho_docx: Path) -> list[str]:
    original = Document(caminho_docx)
    return [p.text.strip() for p in original.paragraphs if p.text.strip()]


def calcular_indicadores(df: pd.DataFrame) -> dict:
    anual = df.groupby("Ano", as_index=False)["Valor Transferido"].sum().sort_values("Ano")
    anual["variacao"] = anual["Valor Transferido"].pct_change() * 100

    top_municipios = (
        df.groupby("Municipio", as_index=False)["Valor Transferido"]
        .sum()
        .sort_values("Valor Transferido", ascending=False)
        .head(10)
    )
    top_tipos = (
        df.groupby("Tipo de Favorecido", as_index=False)["Valor Transferido"]
        .sum()
        .sort_values("Valor Transferido", ascending=False)
        .head(10)
    )
    top_acoes = (
        df.groupby("Ação Orçamentária", as_index=False)["Valor Transferido"]
        .sum()
        .sort_values("Valor Transferido", ascending=False)
        .head(10)
    )

    municipal = df.groupby("Municipio", as_index=False).agg(
        total_recebido=("Valor Transferido", "sum"),
        gasto_per_capita_medio=("Gasto Per Capita", "mean"),
        perc_pib_medio=("Percentual PIB", "mean"),
    )
    for col in ["total_recebido", "gasto_per_capita_medio", "perc_pib_medio"]:
        media = municipal[col].mean()
        desvio = municipal[col].std(ddof=0)
        municipal[f"z_{col}"] = 0.0 if desvio == 0 else (municipal[col] - media) / desvio
    municipal["score_risco"] = (
        0.45 * municipal["z_total_recebido"].clip(lower=0)
        + 0.35 * municipal["z_gasto_per_capita_medio"].clip(lower=0)
        + 0.20 * municipal["z_perc_pib_medio"].clip(lower=0)
    )
    q95 = municipal["score_risco"].quantile(0.95)
    municipal["sinal_risco"] = municipal["score_risco"].ge(q95).map(lambda x: "ALTO" if x else "MODERADO/BAIXO")
    risco = municipal.sort_values("score_risco", ascending=False).head(10)

    sem_info_tipo = (
        df["Tipo de Favorecido"].astype(str).str.contains("SEM", case=False, na=False).mean() * 100
    )
    nao_aplica = (
        df["Municipio"].astype(str).str.contains("NAO SE APLICA|NÃO SE APLICA", case=False, na=False).mean() * 100
    )

    return {
        "anual": anual,
        "top_municipios": top_municipios,
        "top_tipos": top_tipos,
        "top_acoes": top_acoes,
        "risco": risco,
        "sem_info_tipo": sem_info_tipo,
        "nao_aplica": nao_aplica,
        "total": float(df["Valor Transferido"].sum()),
        "ano_min": int(df["Ano"].min()),
        "ano_max": int(df["Ano"].max()),
    }


def adicionar_tabela(documento: Document, df: pd.DataFrame, colunas: list[str]) -> None:
    tabela = documento.add_table(rows=1, cols=len(colunas))
    tabela.style = "Table Grid"
    for i, col in enumerate(colunas):
        tabela.rows[0].cells[i].text = col
    for _, row in df.iterrows():
        cells = tabela.add_row().cells
        for i, col in enumerate(colunas):
            cells[i].text = str(row[col])
    documento.add_paragraph("")


def gerar_docx_final() -> None:
    if not DOCX_ORIGINAL.exists():
        raise FileNotFoundError(f"Documento original nao encontrado: {DOCX_ORIGINAL}")
    if not BASE_CSV.exists():
        raise FileNotFoundError(f"Base consolidada nao encontrada: {BASE_CSV}")

    texto_original = extrair_texto_original(DOCX_ORIGINAL)
    df = pd.read_csv(BASE_CSV, sep=";", encoding="utf-8-sig")
    for col in ["Valor Transferido", "Ano", "Gasto Per Capita", "Percentual PIB"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["Valor Transferido", "Ano"]).copy()
    df["Ano"] = df["Ano"].astype(int)

    ind = calcular_indicadores(df)

    doc = Document()
    configurar_estilo_abnt(doc)

    titulo = doc.add_paragraph("RELATORIO TECNICO - ANALISE DE TRANSFERENCIAS PUBLICAS EM MS")
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    titulo.runs[0].bold = True
    titulo.runs[0].font.size = Pt(14)
    subtitulo = doc.add_paragraph("Estruturado em formato tecnico com referencia ABNT")
    subtitulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("")

    adicionar_paragrafo_abnt(
        doc,
        f"Periodo analisado: {ind['ano_min']} a {ind['ano_max']}. Total consolidado: {formatar_moeda(ind['total'])}.",
    )

    doc.add_heading("1 INTRODUCAO", level=1)
    adicionar_paragrafo_abnt(
        doc,
        "Este relatorio consolida o projeto de Data Science aplicado aos gastos publicos do estado de Mato Grosso "
        "do Sul, com foco na transparencia, na interpretacao gerencial e na priorizacao de verificacoes tecnicas.",
    )

    doc.add_heading("2 APROVEITAMENTO DO DOCUMENTO BASE", level=1)
    adicionar_paragrafo_abnt(
        doc,
        "O presente documento incorpora e atualiza o texto originalmente iniciado no arquivo do projeto, mantendo "
        "a finalidade de analise imparcial dos dados publicos e ampliando a base metodologica com resultados "
        "consolidados e evidencias quantitativas.",
    )
    for trecho in texto_original[:6]:
        adicionar_paragrafo_abnt(doc, f"Trecho de referencia: {trecho}")

    doc.add_heading("3 METODOLOGIA", level=1)
    adicionar_paragrafo_abnt(
        doc,
        "Foram aplicadas etapas de ETL (extracao, transformacao e carga), limpeza de valores monetarios, "
        "padronizacao de municipios, integracao com populacao (IBGE), estimativa de PIB e correcao monetaria por IPCA.",
    )
    adicionar_paragrafo_abnt(
        doc,
        "A classificacao de risco foi calculada por score estatistico com base em total recebido, gasto per capita "
        "medio e percentual medio em relacao ao PIB. A faixa ALTO representa priorizacao para auditoria, sem "
        "constituir prova de irregularidade.",
    )
    adicionar_paragrafo_abnt(
        doc,
        "Contexto de comparabilidade: os anos de 2020 e 2021 sofreram efeitos de pandemia, podendo introduzir "
        "choques de comportamento em certas categorias de transferencia.",
    )

    doc.add_heading("4 RESULTADOS COMPARATIVOS ANUAIS", level=1)
    anual = ind["anual"].copy()
    anual["Valor Total"] = anual["Valor Transferido"].map(formatar_moeda)
    anual["Variacao Anual (%)"] = anual["variacao"].map(lambda x: "-" if pd.isna(x) else formatar_percentual(float(x)))
    adicionar_tabela(doc, anual[["Ano", "Valor Total", "Variacao Anual (%)"]], ["Ano", "Valor Total", "Variacao Anual (%)"])

    doc.add_heading("5 PRINCIPAIS CONCENTRACOES DE RECURSO", level=1)
    tm = ind["top_municipios"].copy()
    tm["Valor Transferido"] = tm["Valor Transferido"].map(formatar_moeda)
    adicionar_paragrafo_abnt(doc, "5.1 Top municipios por volume financeiro:")
    adicionar_tabela(doc, tm, ["Municipio", "Valor Transferido"])

    tt = ind["top_tipos"].copy()
    tt["Valor Transferido"] = tt["Valor Transferido"].map(formatar_moeda)
    adicionar_paragrafo_abnt(doc, "5.2 Top tipos de favorecido:")
    adicionar_tabela(doc, tt, ["Tipo de Favorecido", "Valor Transferido"])

    ta = ind["top_acoes"].copy()
    ta["Valor Transferido"] = ta["Valor Transferido"].map(formatar_moeda)
    adicionar_paragrafo_abnt(doc, "5.3 Top acoes orcamentarias:")
    adicionar_tabela(doc, ta, ["Ação Orçamentária", "Valor Transferido"])

    doc.add_heading("6 ANALISE DE RISCO ESTATISTICO", level=1)
    adicionar_paragrafo_abnt(
        doc,
        "O quadro abaixo apresenta os municipios com maior score de risco. Ressalta-se que o resultado indica "
        "anomalia estatistica e deve ser utilizado para triagem e aprofundamento tecnico.",
    )
    risco = ind["risco"].copy()
    risco["total_recebido"] = risco["total_recebido"].map(formatar_moeda)
    risco["gasto_per_capita_medio"] = risco["gasto_per_capita_medio"].map(lambda x: formatar_moeda(float(x)))
    risco["perc_pib_medio"] = risco["perc_pib_medio"].map(lambda x: f"{float(x):.4f}%")
    risco["score_risco"] = risco["score_risco"].map(lambda x: f"{float(x):.3f}")
    adicionar_tabela(
        doc,
        risco[
            [
                "Municipio",
                "total_recebido",
                "gasto_per_capita_medio",
                "perc_pib_medio",
                "score_risco",
                "sinal_risco",
            ]
        ],
        [
            "Municipio",
            "total_recebido",
            "gasto_per_capita_medio",
            "perc_pib_medio",
            "score_risco",
            "sinal_risco",
        ],
    )

    doc.add_heading("7 LIMITACOES E LACUNAS DE DADOS", level=1)
    adicionar_paragrafo_abnt(
        doc,
        f"Registros com classificacao 'Sem informacao' em tipo de favorecido: {formatar_percentual(ind['sem_info_tipo'])}.",
    )
    adicionar_paragrafo_abnt(
        doc,
        f"Registros com municipio 'Nao se aplica': {formatar_percentual(ind['nao_aplica'])}.",
    )
    adicionar_paragrafo_abnt(
        doc,
        "As lacunas decorrem da disponibilidade oficial das fontes para 2021-2024. Assim, os resultados sao "
        "tecnicamente validos para o recorte analisado e devem ser interpretados com rastreabilidade metodologica.",
    )

    doc.add_heading("8 RECOMENDACOES PARA GESTORES", level=1)
    adicionar_paragrafo_abnt(doc, "a) Priorizar auditoria nos casos com maior score de risco e crescimento abrupto anual.")
    adicionar_paragrafo_abnt(doc, "b) Associar repasse financeiro a indicadores de entrega por politica publica.")
    adicionar_paragrafo_abnt(doc, "c) Atualizar periodicamente o pipeline para reduzir incertezas e ampliar a serie temporal.")

    doc.add_heading("9 CONCLUSAO", level=1)
    adicionar_paragrafo_abnt(
        doc,
        "O projeto demonstra capacidade tecnica de integrar bases publicas, produzir inteligencia analitica e "
        "apoiar decisoes de gestao. A consolidacao em relatorio unico fortalece a comunicacao institucional e o uso "
        "pratico dos resultados.",
    )

    doc.save(DOCX_FINAL)


def converter_docx_para_pdf() -> None:
    try:
        from docx2pdf import convert

        convert(str(DOCX_FINAL), str(PDF_FINAL))
        return
    except Exception:
        pass

    # Fallback: gera PDF textual quando a conversao direta nao estiver disponivel.
    from matplotlib.backends.backend_pdf import PdfPages
    import matplotlib.pyplot as plt

    doc = Document(DOCX_FINAL)
    linhas = [p.text for p in doc.paragraphs if p.text.strip()]
    with PdfPages(PDF_FINAL) as pdf:
        pagina = []
        limite = 34
        for linha in linhas:
            pagina.append(linha)
            if len(pagina) >= limite:
                fig = plt.figure(figsize=(8.27, 11.69))
                plt.axis("off")
                plt.text(0.05, 0.97, "\n".join(pagina), va="top", fontsize=10)
                pdf.savefig(fig, bbox_inches="tight")
                plt.close(fig)
                pagina = []
        if pagina:
            fig = plt.figure(figsize=(8.27, 11.69))
            plt.axis("off")
            plt.text(0.05, 0.97, "\n".join(pagina), va="top", fontsize=10)
            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)


def main() -> None:
    gerar_docx_final()
    converter_docx_para_pdf()
    print(f"DOCX final: {DOCX_FINAL}")
    print(f"PDF final: {PDF_FINAL}")


if __name__ == "__main__":
    main()

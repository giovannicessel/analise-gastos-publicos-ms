from pathlib import Path

from src.analysis import enrich_data
from src.load_data import build_pib_estimado, clean_gastos_loaded, load_gastos_from_folder, load_populacao_ibge
from src.report_pdf import generate_final_pdf_report


def run_pipeline() -> None:
    base_dir = Path(__file__).resolve().parent
    dados_dir = base_dir / "Dados Analisados"

    gastos_folder = dados_dir / "Transferencias"
    pop_2021_file = dados_dir / "POP2021_20240624.xls"
    pop_2024_file = dados_dir / "POP2024_20241230.xls"

    output_base = base_dir / "tabela_combinada_pipeline.csv"
    output_pdf = base_dir / "relatorio_final_ms.pdf"

    ipca = {
        2021: 0.1006,
        2022: 0.0579,
        2023: 0.0462,
        2024: 0.0448,
    }

    growth_pib = {
        2022: 0.03,
        2023: 0.03,
        2024: 0.03,
    }

    gastos_raw = load_gastos_from_folder(gastos_folder, years=[2021, 2022, 2023, 2024])
    gastos = clean_gastos_loaded(gastos_raw)

    populacao = load_populacao_ibge(pop_2021_file, pop_2024_file)
    pib_estimado = build_pib_estimado(gastos, annual_growth=growth_pib)

    base_enriquecida = enrich_data(
        gastos_df=gastos,
        populacao_df=populacao,
        pib_df=pib_estimado,
        ipca_map=ipca,
        base_year=2024,
    )

    base_enriquecida.to_csv(output_base, sep=";", index=False, encoding="utf-8-sig")
    generate_final_pdf_report(base_enriquecida, output_pdf)

    print("Pipeline concluido com sucesso.")
    print(f"Base enriquecida: {output_base}")
    print(f"Relatorio final PDF: {output_pdf}")


if __name__ == "__main__":
    run_pipeline()

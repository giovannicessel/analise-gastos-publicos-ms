# Projeto Data Science - Gastos Publicos MS

Projeto de analise de transferencias publicas para Mato Grosso do Sul, com pipeline ETL em Python e relatorio executivo final em PDF.

## Objetivo

Consolidar dados de 2021 a 2024 e entregar uma leitura gerencial unica sobre:
- evolucao anual dos recursos;
- destino dos repasses por tipo de favorecido e acao orcamentaria;
- municipios com maior concentracao de recursos;
- priorizacao estatistica de casos para auditoria.

## Estrutura

- `main.py`: executa o pipeline completo.
- `src/load_data.py`: carga e preparacao das fontes.
- `src/clean_data.py`: padronizacoes e limpeza.
- `src/analysis.py`: enriquecimento (IPCA, per capita, percentual PIB).
- `src/report_pdf.py`: geracao do relatorio final unico em PDF.
- `Dados Analisados/`: fontes de entrada.

## Como executar

1. Instale dependencias:
   - `python -m pip install -r requirements.txt`
2. Execute o pipeline:
   - `python main.py`

## Saidas principais

- `tabela_combinada_pipeline.csv`: base consolidada e enriquecida.
- `relatorio_final_ms.pdf`: relatorio tecnico unico para leitura gerencial.

## Notas metodologicas

- O sinal de risco e uma triagem estatistica (nao e prova de irregularidade).
- Parte de populacao e PIB utiliza estimativas/interpolacao por disponibilidade da fonte oficial.
- O contexto de pandemia (2020-2021) pode influenciar comparacoes de curto prazo.

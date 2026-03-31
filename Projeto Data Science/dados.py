import pandas as pd
import os


# Função para carregar e processar os dados
def carregar_dados(caminho_arquivo):
    df = pd.read_csv(caminho_arquivo, delimiter=';', encoding='utf-8')
    df['Valor Transferido'] = df['Valor Transferido'].str.replace('R$', '').str.replace('.', '').str.replace(',',
                                                                                                             '.').astype(
        float)
    df_ms = df[df['UF'] == 'MS']
    return df_ms


# Função para calcular métricas
def calcular_metricas(df):
    metricas = {
        'total_estado': df['Valor Transferido'].sum(),
        'total_por_cidade': df.groupby('Município')['Valor Transferido'].sum().reset_index(),
        'top3_estado': df.groupby('Tipo de Favorecido')['Valor Transferido'].sum().nlargest(3).reset_index(),
        'top3_por_cidade': df.groupby(['Município', 'Tipo de Favorecido'])['Valor Transferido'].sum().groupby(
            'Município', group_keys=False).nlargest(3),
        'top_acoes_estado': df.groupby('Ação Orçamentária')['Valor Transferido'].sum().nlargest(5).reset_index(),
        'top_acoes_por_cidade': df.groupby(['Município', 'Ação Orçamentária'])['Valor Transferido'].sum().groupby(
            'Município', group_keys=False).nlargest(3)
    }
    return metricas


# Função para comparar anos
def comparar_anos(dados_anos):
    comparacao = {}
    anos = list(dados_anos.keys())
    for i in range(len(anos) - 1):
        ano_atual = anos[i]
        ano_proximo = anos[i + 1]
        total_atual = dados_anos[ano_atual]['total_estado']
        total_proximo = dados_anos[ano_proximo]['total_estado']
        variacao = ((total_proximo - total_atual) / total_atual) * 100
        comparacao[f'{ano_atual}_para_{ano_proximo}'] = {
            'total_atual': total_atual,
            'total_proximo': total_proximo,
            'variacao_percentual': variacao
        }
    return comparacao


# Função para salvar em Excel
def salvar_em_excel(dados_anos, comparacao, caminho_saida):
    with pd.ExcelWriter(caminho_saida) as writer:
        for ano, metricas in dados_anos.items():
            metricas['total_por_cidade'].to_excel(writer, sheet_name=f'Total por Cidade {ano}', index=False)
            metricas['top3_estado'].to_excel(writer, sheet_name=f'Top 3 Estado {ano}', index=False)
            metricas['top_acoes_estado'].to_excel(writer, sheet_name=f'Top Ações Estado {ano}', index=False)

        # Salvar comparação entre anos
        pd.DataFrame(comparacao).T.to_excel(writer, sheet_name='Comparação Anos')


# Caminho dos arquivos CSV
caminhos_csv = {
    '2020': 'dados_2020.csv',
    '2021': 'dados_2021.csv',
    '2022': 'dados_2022.csv'
}

# Carregar e processar dados de todos os anos
dados_anos = {}
for ano, caminho in caminhos_csv.items():
    if os.path.exists(caminho):
        df_ms = carregar_dados(caminho)
        dados_anos[ano] = calcular_metricas(df_ms)
    else:
        print(f"Arquivo {caminho} não encontrado.")


import pandas as pd
import matplotlib.pyplot as plt

# Função para carregar e processar dados
def carregar_dados(caminho_arquivo):
    df = pd.read_csv(caminho_arquivo, delimiter=';', encoding='utf-8')
    df['Valor Transferido'] = df['Valor Transferido'].str.replace('R$', '').str.replace('.', '').str.replace(',', '.').astype(float)
    df_ms = df[df['UF'] == 'MS']
    return df_ms

# Função para criar gráfico de barras
def criar_grafico_barras(dados, titulo, eixo_x, eixo_y, arquivo_saida):
    plt.figure(figsize=(10, 6))
    plt.bar(dados[eixo_x], dados[eixo_y], color='skyblue')
    plt.title(titulo)
    plt.xlabel(eixo_x)
    plt.ylabel(eixo_y)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(arquivo_saida, dpi=300)
    plt.close()

# Carregar dados
df_ms = carregar_dados('seu_arquivo.csv')

# Agrupar por município e somar os valores
total_por_cidade = df_ms.groupby('Município')['Valor Transferido'].sum().reset_index()

# Criar gráfico
criar_grafico_barras(total_por_cidade,
                     "Total de Valores Transferidos por Município em MS",
                     "Município",
                     "Valor Transferido",
                     "grafico_municipios.png")
# Comparar anos
comparacao = comparar_anos(dados_anos)



# Salvar resultados em Excel
salvar_em_excel(dados_anos, comparacao, 'relatorio_comparativo.xlsx')

print("Relatório comparativo gerado com sucesso! Verifique o arquivo 'relatorio_comparativo.xlsx'.")
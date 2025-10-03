import pandas as pd
import numpy as np
from math import radians, sin, cos, sqrt, atan2

# ==============================================================================
# FUNÇÃO DE CÁLCULO DE DISTÂNCIA (OTIMIZADA)
# ==============================================================================

def haversine_optimized(lat1, lon1, lat2, lon2):
    """
    Calcula a distância Haversine entre dois pontos.
    Esta versão é otimizada para ser chamada muitas vezes.
    """
    R = 6371  # Raio médio da Terra em km
    
    # Converte coordenadas de graus para radianos
    lat1_rad, lon1_rad, lat2_rad, lon2_rad = map(radians, [lat1, lon1, lat2, lon2])
    
    dlon = lon2_rad - lon1_rad
    dlat = lat2_rad - lat1_rad
    
    a = sin(dlat / 2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2)**2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    
    return R * c

# ==============================================================================
# ETAPA 1 e 2: PROCESSAMENTO OTIMIZADO DE DISTÂNCIAS
# ==============================================================================

def processar_distancias_otimizado(caminho_arquivo_lat_long):
    """
    Calcula apenas as distâncias relevantes (Cliente-Caixa <= 0.15 km)
    sem gerar uma matriz completa, ideal para grandes volumes de dados.
    """
    print("--- ETAPAS 1 e 2: Iniciando Processamento Otimizado de Distâncias ---")
    
    try:
        df_total = pd.read_excel(caminho_arquivo_lat_long)
        print(f"Arquivo '{caminho_arquivo_lat_long}' carregado com sucesso.")
    except FileNotFoundError:
        print(f"ERRO: O arquivo de entrada '{caminho_arquivo_lat_long}' não foi encontrado.")
        return None

    # Limpeza e preparação dos dados
    df_total['LATITUDE'] = pd.to_numeric(df_total['LATITUDE'], errors='coerce')
    df_total['LONGITUDE'] = pd.to_numeric(df_total['LONGITUDE'], errors='coerce')
    df_total = df_total.dropna(subset=['LATITUDE', 'LONGITUDE', 'NOMENCLATURA'])

    # Separar clientes e caixas para evitar cálculos desnecessários
    df_clientes = df_total[df_total['NOMENCLATURA'].str.startswith('Cliente')].copy()
    df_caixas = df_total[df_total['NOMENCLATURA'].str.startswith('Caixa')].copy()
    
    print(f"Encontrados {len(df_clientes)} clientes e {len(df_caixas)} caixas.")
    
    # Lista para armazenar os resultados válidos
    vinculos_possiveis = []
    
    # Converter para arrays numpy para acesso mais rápido
    clientes_coords = df_clientes[['NOMENCLATURA', 'LATITUDE', 'LONGITUDE']].to_numpy()
    caixas_coords = df_caixas[['NOMENCLATURA', 'LATITUDE', 'LONGITUDE', 'Capacidade Caixa']].to_numpy()

    print("Calculando distâncias relevantes (<= 0.15 km)...")
    total_clientes = len(clientes_coords)
    
    # Iterar sobre cada cliente
    for i, (cliente_nome, cliente_lat, cliente_lon) in enumerate(clientes_coords):
        
        # Imprimir progresso a cada 1000 clientes
        if (i + 1) % 1000 == 0:
            print(f"Processando cliente {i + 1}/{total_clientes}...")
            
        # Iterar sobre cada caixa para o cliente atual
        for caixa_nome, caixa_lat, caixa_lon, caixa_capacidade in caixas_coords:
            dist = haversine_optimized(cliente_lat, cliente_lon, caixa_lat, caixa_lon)
            
            # Se a distância for relevante, guardamos o resultado
            if dist <= 0.15:
                vinculos_possiveis.append([
                    caixa_nome,
                    cliente_nome,
                    caixa_capacidade,
                    dist
                ])

    if not vinculos_possiveis:
        print("AVISO: Nenhum vínculo Cliente-Caixa encontrado com distância de até 0.15 km.")
        return None
        
    # Criar o DataFrame final a partir da lista de resultados
    df_final = pd.DataFrame(vinculos_possiveis, columns=['Caixa', 'Cliente', 'Capacidade Caixa', 'Distancia'])
    
    print(f"Processamento concluído. {len(df_final)} possíveis vínculos encontrados.")
    return df_final

# ==============================================================================
# ETAPA 3: VINCULAR CLIENTES A CAIXAS E GERAR RELATÓRIOS (sem alterações)
# ==============================================================================

def vincular_clientes_caixas(df_distancias_tratadas):
    """
    Vincula clientes a caixas com base na menor distância e capacidade.
    """
    print("\n--- ETAPA 3: Iniciando Vinculação de Clientes e Geração de Relatórios ---")
    
    df_sorted = df_distancias_tratadas.sort_values(by='Distancia', ascending=True)

    ocupacao_caixas = {}
    clientes_vinculados = set()
    vinculos_finais = []

    for _, row in df_sorted.iterrows():
        caixa, cliente, capacidade, distancia = row['Caixa'], row['Cliente'], row['Capacidade Caixa'], row['Distancia']

        if cliente in clientes_vinculados or ocupacao_caixas.get(caixa, 0) >= capacidade:
            continue

        clientes_vinculados.add(cliente)
        ocupacao_caixas[caixa] = ocupacao_caixas.get(caixa, 0) + 1
        vinculos_finais.append({
            'Caixa': caixa, 'Capacidade Caixa': capacidade,
            'Cliente Vinculado': cliente, 'Distância': distancia
        })
    
    print(f"{len(vinculos_finais)} vínculos foram criados com sucesso!")

    df_vinculos = pd.DataFrame(vinculos_finais)
    df_vinculos.to_excel('vinculos_clientes_caixas.xlsx', index=False)
    print("Planilha de vínculos detalhados salva em: 'vinculos_clientes_caixas.xlsx'")

    df_capacidade = df_distancias_tratadas[['Caixa', 'Capacidade Caixa']].drop_duplicates().set_index('Caixa')
    df_ocupacao = pd.DataFrame.from_dict(ocupacao_caixas, orient='index', columns=['Quantidade em uso'])
    df_resumo = df_capacidade.join(df_ocupacao).fillna(0)
    df_resumo['Quantidade em uso'] = df_resumo['Quantidade em uso'].astype(int)
    
    df_resumo.reset_index().to_excel('resumo_caixas.xlsx', index=False)
    print("Planilha de resumo da ocupação salva em: 'resumo_caixas.xlsx'")

# ==============================================================================
# EXECUÇÃO PRINCIPAL DO SCRIPT
# ==============================================================================

if __name__ == "__main__":
    arquivo_de_entrada_lat_long = "Lat e Long.xlsx"

    distancias_tratadas_df = processar_distancias_otimizado(arquivo_de_entrada_lat_long)

    if distancias_tratadas_df is not None and not distancias_tratadas_df.empty:
        vincular_clientes_caixas(distancias_tratadas_df)
        print("\n" + 80*"=")
        print("PROCESSO COMPLETO FINALIZADO COM SUCESSO!")
        print(80*"=")
    else:
        print("\nO processo foi interrompido porque nenhum dado relevante foi encontrado na primeira etapa.")
import requests
from datetime import datetime
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def obter_mes_ano_atual(meses=4):
    data_atual = datetime.now()
    data_nova = data_atual - pd.DateOffset(months=meses)
    return data_nova.strftime('%Y%m')

def obeter_url(meses=4):
    data_alvo = obter_mes_ano_atual(meses)
    url = (
        f"https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/odata/"
        f"EstatisticasTransacoesPix(Database=@Database)?@Database='{data_alvo}'"
        "&$top=100000&$format=json"
        "&$select=AnoMes,PAG_PFPJ,REC_PFPJ,PAG_REGIAO,REC_REGIAO,"
        "PAG_IDADE,REC_IDADE,FORMAINICIACAO,NATUREZA,FINALIDADE,VALOR,QUANTIDADE"
    )
    return url

    
def criar_sessao() -> requests.Session: #Chama a API
    # 1. Define a regra de novas tentativas
    estrategia_retry = Retry(
        total=3,                              # Tenta até 3 vezes além da chamada original
        backoff_factor=1,                     # Aumenta a espera exponencialmente (1s, 2s, 4s...)
        status_forcelist=[429, 500, 502, 503, 504],  # Erros transitórios que valem a pena repetir
        allowed_methods=["GET"]               # Quais métodos HTTP podem ser repetidos com segurança
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=estrategia_retry))
    session.headers.update({"Accept": "application/json"})
    return session


    #Ele abre a requisção e mantém aberta até tudo terminar, se usasse somente o request ele iria abrir a conexão para cada chamado

def ler_dados(url: str):
    with criar_sessao() as session:
        try:
            response = session.get(url, timeout=(5, 120)) #atender / responder
            response.raise_for_status()
            caixaValores = response.json() #guarda o dicionario inteiro
            listaValores = caixaValores.get("value", [])
            return listaValores
        except requests.exceptions.Timeout:
            print("A API demorou demais para responder!")
            raise
        except requests.exceptions.RequestException as erro: #RequestException é a principal classe e o timeout herda dela
            print(f"Ocorreu outro erro na requisição: {erro}")
            raise

if __name__ == "__main__":
    url = obeter_url() #O que a função devolve
    tempo = set()
    registros = ler_dados(url)
    total = len(registros)
    print(total)
    for registro in registros:
        tempo.add(registro["AnoMes"])
    print(tempo)
from datetime import datetime

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import logging

LIMITE_DADOS = 100000

def obter_mes_inicial(meses=4):
    data_atual = datetime.now()
    data_inicial = data_atual - pd.DateOffset(months=meses)
    return data_inicial.strftime('%Y%m')


def montar_url(meses=4):
    mes_inicial = obter_mes_inicial(meses)
    url = (
        f"https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/odata/"
        f"EstatisticasTransacoesPix(Database=@Database)?@Database='{mes_inicial}'"
        f"&$top={LIMITE_DADOS}&$format=json"
        "&$select=AnoMes,PAG_PFPJ,REC_PFPJ,PAG_REGIAO,REC_REGIAO,"
        "PAG_IDADE,REC_IDADE,FORMAINICIACAO,NATUREZA,FINALIDADE,VALOR,QUANTIDADE"
    )
    return url


def criar_sessao() -> requests.Session:
    estrategia_retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    sessao = requests.Session()
    sessao.mount("https://", HTTPAdapter(max_retries=estrategia_retry))
    sessao.headers.update({"Accept": "application/json"})
    return sessao


def ler_dados(url: str):
    with criar_sessao() as sessao:
        try:
            resposta = sessao.get(url, timeout=(5, 120))
            resposta.raise_for_status()
            caixa_valores = resposta.json()
            registros = caixa_valores["value"]
            if len(registros) == 0:
                raise ValueError("Nenhum dado retornado!")
            if len(registros) >= LIMITE_DADOS:
                raise ValueError(f"Passou do limite de dados: {len(registros)}")
            return registros
        except requests.exceptions.Timeout:
            logging.exception("A API demorou demais para responder!")
            raise
        except requests.exceptions.JSONDecodeError:
            logging.exception("Problema no corpo da resposta, não é recebimento json")
            raise
        except requests.exceptions.RequestException:
            logging.exception("Ocorreu outro erro na requisição")
            raise


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    url = montar_url()
    registros = ler_dados(url)
    total_registros = len(registros)
    logging.info("Total de registros: %s", total_registros)

    meses_encontrados = set()
    for registro in registros:
        meses_encontrados.add(registro["AnoMes"])
    logging.info("Meses encontrados: %s",meses_encontrados)
"""Lê config/empresa.yml e config/previsao.yml."""

from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
PASTA_CONFIG = RAIZ / "config"
PASTA_SAIDA = RAIZ / "saida"


def _ler(nome_arquivo):
    with open(PASTA_CONFIG / nome_arquivo, encoding="utf-8") as arquivo:
        return yaml.safe_load(arquivo)


_empresa = _ler("empresa.yml")
PREVISAO = _ler("previsao.yml")

EMPRESA = _empresa["empresa"]
SEED = _empresa["dados"]["seed"]
SINTETICO = _empresa["dados"]["sintetico"]

if not SINTETICO:
    raise RuntimeError(
        "config/empresa.yml está com sintetico: false. "
        "Dado real não roda em repositório público. "
        "Torne o repositório privado antes de mudar essa chave."
    )

PASTA_BASE = (RAIZ / PREVISAO["base"]["caminho"]).resolve()
DATA_DE_CORTE = PREVISAO["data_de_corte"]
HORIZONTE = PREVISAO["horizonte_em_meses"]
MESES_DE_ARRANQUE = PREVISAO["meses_de_arranque"]
SIMULACAO = PREVISAO["simulacao"]

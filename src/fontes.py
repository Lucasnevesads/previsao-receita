"""Carrega apólices e parcelas da base."""

import sys

import pandas as pd

import config


def carregar():
    caminho = config.PASTA_BASE
    if not (caminho / "parcelas.csv").exists():
        print(
            f"Não achei a base em {caminho}\n\n"
            "Ela é gerada por outro projeto. Clone os dois lado a lado:\n"
            f"  git clone {config.PREVISAO['base']['repositorio']}\n"
            "  cd base-sintetica-seguros\n"
            "  pip install -r requirements.txt && python src/gerar_base.py",
            file=sys.stderr,
        )
        raise SystemExit(1)

    apolices = pd.read_csv(caminho / "apolices.csv", parse_dates=["data_emissao"])
    parcelas = pd.read_csv(
        caminho / "parcelas.csv", parse_dates=["data_vencimento", "data_pagamento"]
    )
    return apolices, parcelas

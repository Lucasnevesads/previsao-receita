"""A parte da resposta que É previsão: a venda que ainda não aconteceu.

Duas coisas precisam ser estimadas, e as duas saem do histórico:

**Quanto vai ser vendido.** A série tem doze pontos mensais. Doze pontos
não sustentam ARIMA, Prophet, nem nada com sazonalidade: qualquer um
deles encontraria um padrão que não existe e o apresentaria com casas
decimais. O que doze pontos sustentam é uma média com dispersão, e a
honestidade de dizer que é isso. Ver docs/decisoes.md.

**Quando esse dinheiro cai.** Uma venda de fevereiro não vira caixa em
fevereiro: ela vira parcelas, que vencem ao longo dos meses e são pagas
com defasagem. A distribuição disso é medida no histórico, não suposta.
"""

import numpy as np
import pandas as pd

import config


def serie_de_vendas(apolices, corte):
    """Comissão cheia por mês de emissão, que é a régua da venda.

    Note que a série é de VENDA, não de recebimento. A série de
    recebimento dos primeiros meses é baixa porque a operação ainda não
    tinha carteira, e usá-la para estimar venda futura confundiria
    arranque com desempenho.
    """
    vendidas = apolices[
        (apolices["data_emissao"] <= corte) & (apolices["status"] == "Ativa")
    ].copy()
    vendidas["mes"] = vendidas["data_emissao"].dt.to_period("M")
    serie = vendidas.groupby("mes")["comissao_total"].sum().sort_index()
    return serie


def esteira_de_recebimento(apolices, parcelas, corte):
    """Para cada real vendido no mês M, quanto cai em M, M+1, M+2...

    Sai do histórico: junta cada parcela à apólice que a originou, olha a
    distância entre o mês da venda e o mês do pagamento, e mede a fatia.
    É isto que transforma uma previsão de venda numa previsão de caixa.
    """
    # Só o que já tinha caído NA DATA DE CORTE. Usar `status_comissao`
    # aqui deixaria entrar pagamento posterior ao corte, e a esteira
    # ficaria mais completa do que era possível saber naquele dia.
    pagas = parcelas[
        parcelas["data_pagamento"].notna() & (parcelas["data_pagamento"] <= corte)
    ]
    recebidas = pagas.merge(
        apolices[["numero_apolice", "data_emissao"]], on="numero_apolice", how="inner"
    )
    recebidas = recebidas[recebidas["data_emissao"] <= corte]

    mes_venda = recebidas["data_emissao"].dt.to_period("M")
    mes_caixa = recebidas["data_pagamento"].dt.to_period("M")
    distancia = (mes_caixa - mes_venda).apply(lambda p: p.n)

    total_vendido = (
        apolices[(apolices["data_emissao"] <= corte) & (apolices["status"] == "Ativa")]
        .groupby(apolices["data_emissao"].dt.to_period("M"))["comissao_total"]
        .sum()
        .sum()
    )

    fatias = recebidas.groupby(distancia)["valor_comissao"].sum() / total_vendido
    return fatias.sort_index().to_dict()


def amostrar_venda(rng, serie, quantidade):
    """Sorteia meses de venda futuros a partir do histórico.

    Reamostragem simples, sem tendência imposta. Doze pontos não provam
    tendência nenhuma, e assumir uma seria inventar informação.
    """
    valores = serie.values[config.MESES_DE_ARRANQUE :]
    return rng.choice(valores, size=quantidade, replace=True)


def resumo_da_serie(serie):
    valores = serie.values[config.MESES_DE_ARRANQUE :]
    return {
        "meses_usados": int(len(valores)),
        "media": round(float(np.mean(valores)), 2),
        "desvio": round(float(np.std(valores, ddof=1)), 2),
        "minimo": round(float(np.min(valores)), 2),
        "maximo": round(float(np.max(valores)), 2),
        "variacao_pct": round(
            float(np.std(valores, ddof=1) / np.mean(valores) * 100), 1
        ),
    }

"""A parte da resposta que NÃO é previsão.

Aqui está a ideia central do projeto. Quando alguém pede "quanto entra
nos próximos três meses", o reflexo é procurar um modelo de série
temporal. Mas numa corretora de seguro garantia a maior parte desse
dinheiro **já foi vendida**: são parcelas de apólices que existem, com
vencimento marcado e valor definido em contrato.

Isso não se prevê. Isso se soma.

O que sobra de incerteza na carteira é só **quando** o dinheiro cai, e
mesmo isso é medido no histórico em vez de chutado: a seguradora repassa
no mês do vencimento em 29% dos casos e no mês seguinte em 67%.

Prever o que já está contratado é trocar um número certo por um número
aproximado. O modelo entra só onde ele é necessário: na venda que ainda
não aconteceu.
"""

import pandas as pd

import config


def ja_recebidas(parcelas, corte):
    """O que já tinha caído na conta na data de corte.

    Filtra por `data_pagamento`, não pelo campo `status_comissao`. O
    status é uma foto do fim da base, e usá-lo faria a previsão enxergar
    pagamentos que ainda não tinham acontecido na data em que ela diz
    estar sendo feita. Num backtest isso é vazamento puro: o modelo
    acertaria porque viu o futuro.
    """
    return parcelas[
        parcelas["data_pagamento"].notna() & (parcelas["data_pagamento"] <= corte)
    ].copy()


def defasagem_historica(parcelas, corte):
    """Quantos meses o dinheiro demora entre vencer e cair, e com que
    frequência.

    Medido só no que já tinha sido recebido na data de corte. É a única
    parte estatística da carteira, e ela é pequena e observável.
    """
    recebidas = ja_recebidas(parcelas, corte)
    vencimento = recebidas["data_vencimento"].dt.to_period("M")
    pagamento = recebidas["data_pagamento"].dt.to_period("M")
    atraso = (pagamento - vencimento).apply(lambda p: p.n)
    return atraso.value_counts(normalize=True).sort_index().to_dict()


def a_receber(parcelas, apolices, corte):
    """As parcelas que existiam na data de corte e ainda não foram pagas.

    O filtro por **data de emissão da apólice** é o que faz esta função
    estar certa, e ele foi esquecido na primeira versão. Sem ele, entram
    parcelas de apólices vendidas depois do corte: dinheiro que naquele
    dia não estava na carteira de ninguém.

    O estrago é duplo, porque a simulação de venda nova soma essas mesmas
    vendas de novo. O backtest acusou na hora, com uma carteira valendo
    104% do que o trimestre inteiro realizou.
    """
    emitidas_ate = set(
        apolices.loc[apolices["data_emissao"] <= corte, "numero_apolice"]
    )

    pendentes = parcelas[
        parcelas["numero_apolice"].isin(emitidas_ate)
        & (parcelas["status_comissao"] != "Cancelado")
        & (
            parcelas["data_pagamento"].isna()
            | (parcelas["data_pagamento"] > corte)
        )
        & (parcelas["data_vencimento"] > corte - pd.DateOffset(months=2))
    ].copy()
    pendentes["mes_vencimento"] = pendentes["data_vencimento"].dt.to_period("M")
    return pendentes


def espalhar(pendentes, defasagem, meses):
    """Distribui a carteira pelos meses em que ela deve cair.

    Uma parcela que vence em dezembro cai 29% em dezembro, 67% em janeiro
    e 4% em fevereiro. Como dezembro já passou na data de corte, o que
    venceu e não caiu é tratado como caindo no primeiro mês previsto.
    """
    esperado = {mes: 0.0 for mes in meses}
    primeiro = meses[0]

    por_vencimento = pendentes.groupby("mes_vencimento")["valor_comissao"].sum()

    for mes_vencimento, valor in por_vencimento.items():
        for atraso, fatia in defasagem.items():
            destino = mes_vencimento + atraso
            if destino < primeiro:
                # Já era para ter caído e não caiu. Não some: entra no
                # primeiro mês da previsão. Jogar fora seria prever menos
                # do que a corretora tem direito a receber.
                destino = primeiro
            if destino in esperado:
                esperado[destino] += valor * fatia

    return esperado

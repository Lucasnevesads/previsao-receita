"""Volta no tempo, prevê, e compara com o que de fato aconteceu.

    python src/backtest.py

Previsão que não foi conferida contra a realidade é opinião com gráfico.
Este arquivo finge que hoje é 30/09/2025, esconde tudo que veio depois,
prevê outubro, novembro e dezembro, e depois abre o envelope.

O cuidado que faz o backtest valer alguma coisa: **nada posterior ao
corte pode entrar em lugar nenhum**. Nem a carteira, nem a esteira de
recebimento, nem a série de vendas. É por isso que `carteira.py` filtra
por `data_pagamento` e não pelo campo `status_comissao`, que é uma foto
do fim da base.
"""

import numpy as np
import pandas as pd

import carteira
import config
import fontes
import prever
import vendas

CORTE_DO_TESTE = "2025-09-30"


def realizado(parcelas, meses):
    """O que de fato caiu na conta em cada mês."""
    pagas = parcelas[parcelas["data_pagamento"].notna()].copy()
    pagas["mes"] = pagas["data_pagamento"].dt.to_period("M")
    por_mes = pagas.groupby("mes")["valor_comissao"].sum()
    return {mes: float(por_mes.get(mes, 0.0)) for mes in meses}


def main():
    apolices, parcelas = fontes.carregar()
    corte = pd.Timestamp(CORTE_DO_TESTE)
    meses = prever.meses_previstos(corte, config.HORIZONTE)

    defasagem = carteira.defasagem_historica(parcelas, corte)
    pendentes = carteira.a_receber(parcelas, apolices, corte)
    ja_vendido = carteira.espalhar(pendentes, defasagem, meses)

    serie = vendas.serie_de_vendas(apolices, corte)
    esteira = vendas.esteira_de_recebimento(apolices, parcelas, corte)
    rng = np.random.default_rng(config.SEED)
    nuvem = prever.simular(rng, serie, esteira, meses, config.SIMULACAO["rodadas"])

    baixo, meio, alto = config.SIMULACAO["percentis"]
    verdade = realizado(parcelas, meses)

    print(f"Backtest · {config.EMPRESA['nome']}")
    print(f"  fingindo que hoje é {corte:%d/%m/%Y}")
    print(f"  série de vendas usada: {len(serie)} meses (nada depois do corte)")
    print()
    print(
        f"  {'mês':<9}{'previsto':>16}{'realizado':>16}{'erro':>9}"
        f"{'já contratado':>16}   faixa prevista"
    )
    print(f"  {'-' * 96}")

    dentro = 0
    erros = []
    for i, mes in enumerate(meses):
        firme = ja_vendido[mes]
        previsto = firme + float(np.percentile(nuvem[:, i], meio))
        piso = firme + float(np.percentile(nuvem[:, i], baixo))
        teto = firme + float(np.percentile(nuvem[:, i], alto))
        real = verdade[mes]

        acertou = piso <= real <= teto
        dentro += acertou
        erro = (previsto - real) / real * 100 if real else 0.0
        erros.append(abs(erro))

        firme_pct = firme / previsto * 100 if previsto else 0
        print(
            f"  {str(mes):<9}{prever.reais(previsto):>16}{prever.reais(real):>16}"
            f"{erro:>8.1f}%{'  ok ' if acertou else '  fora'}"
            f"{firme_pct:>9.0f}%   "
            f"{prever.reais(piso)} a {prever.reais(teto)}"
        )

    print(f"  {'-' * 96}")
    print(f"  dentro da faixa      {dentro} de {len(meses)}")
    print(f"  erro médio absoluto  {np.mean(erros):.1f}%")
    print()

    firme_total = sum(ja_vendido.values())
    real_total = sum(verdade.values())
    print(
        f"  Do trimestre realizado ({prever.reais(real_total)}), "
        f"{firme_total / real_total:.0%} já estava contratado no dia do corte."
    )
    print(
        "  A parte previsível do erro está quase toda na venda nova,\n"
        "  que é justamente a única parte que foi de fato prevista."
    )


if __name__ == "__main__":
    main()

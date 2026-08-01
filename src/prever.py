"""Junta as duas partes e produz a previsão.

    python src/prever.py

    receita prevista = carteira já vendida  +  venda que ainda não veio

A primeira parcela é quase certa e vem de somar contrato. A segunda é
estimada, e é onde toda a incerteza mora. Separá-las é o ponto do
projeto: mostrar um número único esconde que o primeiro mês é quase todo
compromisso firmado e o terceiro é quase todo aposta.

A faixa de incerteza sai de simulação, não de fórmula fechada. Ver
docs/decisoes.md.
"""

import json

import numpy as np
import pandas as pd

import carteira
import config
import fontes
import vendas


def reais(valor):
    return f"R$ {valor:,.2f}".replace(",", "@").replace(".", ",").replace("@", ".")


def meses_previstos(corte, horizonte):
    primeiro = pd.Period(corte, freq="M") + 1
    return [primeiro + i for i in range(horizonte)]


def simular(rng, serie, esteira, meses, rodadas):
    """Sorteia muitos futuros possíveis e devolve a distribuição por mês.

    Cada rodada sorteia as vendas dos próximos meses a partir do
    histórico e as espalha pela esteira de recebimento. O que sai é uma
    nuvem de resultados, e a faixa vem dela.
    """
    resultados = np.zeros((rodadas, len(meses)))

    for rodada in range(rodadas):
        vendas_futuras = vendas.amostrar_venda(rng, serie, len(meses))
        for i, venda in enumerate(vendas_futuras):
            for distancia, fatia in esteira.items():
                destino = i + distancia
                if 0 <= destino < len(meses):
                    resultados[rodada, destino] += venda * fatia

    return resultados


def main():
    apolices, parcelas = fontes.carregar()
    corte = pd.Timestamp(config.DATA_DE_CORTE)
    meses = meses_previstos(corte, config.HORIZONTE)

    # --- o que já está contratado ---
    defasagem = carteira.defasagem_historica(parcelas, corte)
    pendentes = carteira.a_receber(parcelas, apolices, corte)
    ja_vendido = carteira.espalhar(pendentes, defasagem, meses)

    # --- o que ainda vai ser vendido ---
    serie = vendas.serie_de_vendas(apolices, corte)
    esteira = vendas.esteira_de_recebimento(apolices, parcelas, corte)
    rng = np.random.default_rng(config.SEED)
    nuvem = simular(rng, serie, esteira, meses, config.SIMULACAO["rodadas"])

    percentis = config.SIMULACAO["percentis"]
    baixo, meio, alto = percentis

    print(f"Previsão de receita · {config.EMPRESA['nome']}")
    print(f"  posição em           {corte:%d/%m/%Y}")
    print(f"  carteira a receber   {reais(pendentes['valor_comissao'].sum())}")

    resumo = vendas.resumo_da_serie(serie)
    print(
        f"  venda mensal         {reais(resumo['media'])} "
        f"± {reais(resumo['desvio'])}  ({resumo['variacao_pct']}% de variação)"
    )
    print(f"  meses usados         {resumo['meses_usados']} de {len(serie)}")
    print()
    print("  esteira de recebimento: de cada real vendido no mês,")
    for distancia, fatia in sorted(esteira.items()):
        print(f"    {fatia:>6.1%} cai {distancia} mes(es) depois")

    linhas = []
    print()
    print(f"  {'mês':<10}{'já vendido':>16}{'venda nova':>16}{'total':>17}")
    print(f"  {'-' * 59}")
    for i, mes in enumerate(meses):
        firme = ja_vendido[mes]
        nova = np.percentile(nuvem[:, i], meio)
        total_baixo = firme + np.percentile(nuvem[:, i], baixo)
        total_alto = firme + np.percentile(nuvem[:, i], alto)

        linhas.append(
            {
                "mes": str(mes),
                "ja_vendido": round(firme, 2),
                "venda_nova_mediana": round(float(nova), 2),
                "total_mediana": round(firme + float(nova), 2),
                f"total_p{baixo}": round(float(total_baixo), 2),
                f"total_p{alto}": round(float(total_alto), 2),
                "parcela_firme_pct": round(firme / (firme + nova) * 100, 1)
                if firme + nova
                else 0.0,
            }
        )
        print(
            f"  {str(mes):<10}{reais(firme):>16}{reais(nova):>16}"
            f"{reais(firme + nova):>17}"
        )
        print(
            f"  {'':<10}{f'{linhas[-1]['parcela_firme_pct']:.0f}% do total':>16}"
            f"{'':>16}{f'entre {reais(total_baixo)} e {reais(total_alto)}':>17}"
        )

    total_firme = sum(ja_vendido.values())
    total_mediana = total_firme + float(np.percentile(nuvem.sum(axis=1), meio))
    print(f"  {'-' * 59}")
    print(f"  {'trimestre':<10}{reais(total_firme):>16}"
          f"{reais(total_mediana - total_firme):>16}{reais(total_mediana):>17}")

    print()
    print(
        f"  {total_firme / total_mediana:.0%} do trimestre já está contratado. "
        "Isso não é previsão, é soma."
    )

    config.PASTA_SAIDA.mkdir(exist_ok=True)
    (config.PASTA_SAIDA / "previsao.json").write_text(
        json.dumps(
            {
                "posicao_em": str(corte.date()),
                "carteira_a_receber": round(
                    float(pendentes["valor_comissao"].sum()), 2
                ),
                "serie_de_vendas": resumo,
                "esteira": {str(k): round(v, 4) for k, v in sorted(esteira.items())},
                "defasagem": {str(k): round(v, 4) for k, v in sorted(defasagem.items())},
                "meses": linhas,
                "trimestre": {
                    "ja_vendido": round(total_firme, 2),
                    "venda_nova_mediana": round(total_mediana - total_firme, 2),
                    "total_mediana": round(total_mediana, 2),
                },
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    np.save(config.PASTA_SAIDA / "_nuvem.npy", nuvem)
    print(f"\n  saída em {config.PASTA_SAIDA / 'previsao.json'}")
    print("  para conferir contra o que aconteceu: python src/backtest.py")


if __name__ == "__main__":
    main()

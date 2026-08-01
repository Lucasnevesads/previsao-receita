"""Desenha as duas imagens do README.

    python docs/gerar_grafico.py

    previsao-*.png   quanto entra, separando o firmado do estimado
    backtest-*.png   o que a previsão disse contra o que aconteceu

Não faz parte do produto: é documentação. Por isso o matplotlib está em
requirements-dev.txt e este arquivo vive em docs/ e não em src/.
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["text.parse_math"] = False

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import carteira  # noqa: E402
import config  # noqa: E402
import fontes  # noqa: E402
import prever  # noqa: E402
import vendas  # noqa: E402
from backtest import CORTE_DO_TESTE, realizado  # noqa: E402

MES = {
    1: "jan", 2: "fev", 3: "mar", 4: "abr", 5: "mai", 6: "jun",
    7: "jul", 8: "ago", 9: "set", 10: "out", 11: "nov", 12: "dez",
}

# Paleta validada com scripts/validate_palette.js da skill de dataviz.
TEMAS = {
    "light": {
        "surface": "#fcfcfb", "primaria": "#0b0b0b", "secundaria": "#52514e",
        "muted": "#898781", "grid": "#e1e0d9", "eixo": "#c3c2b7",
        "firme": "#2a78d6", "estimado": "#eb6834", "real": "#0b0b0b",
    },
    "dark": {
        "surface": "#1a1a19", "primaria": "#ffffff", "secundaria": "#c3c2b7",
        "muted": "#898781", "grid": "#2c2c2a", "eixo": "#383835",
        "firme": "#3987e5", "estimado": "#d95926", "real": "#ffffff",
    },
}


def rotulo(periodo):
    p = pd.Period(periodo, freq="M")
    return f"{MES[p.month]}/{str(p.year)[2:]}"


def milhares(valor):
    return f"R$ {valor / 1000:.0f} mil"


def _moldura(eixo, figura, t, titulo, subtitulo):
    eixo.set_title(titulo, color=t["primaria"], fontsize=15, loc="left",
                   pad=36, fontweight="bold")
    eixo.text(0, 1.055, subtitulo, transform=eixo.transAxes,
              color=t["secundaria"], fontsize=10)
    eixo.grid(axis="y", color=t["grid"], linewidth=0.8)
    eixo.set_axisbelow(True)
    for lado in ("top", "right", "left"):
        eixo.spines[lado].set_visible(False)
    eixo.spines["bottom"].set_color(t["eixo"])
    eixo.tick_params(colors=t["muted"], labelsize=9.5, length=0)
    figura.tight_layout()


# ---------------------------------------------------------------------
# 1. A previsão
# ---------------------------------------------------------------------
def desenhar_previsao(tema_nome, dados):
    t = TEMAS[tema_nome]
    meses = dados["meses"]
    x = np.arange(len(meses))
    firme = np.array([m["ja_vendido"] for m in meses])
    nova = np.array([m["venda_nova_mediana"] for m in meses])
    piso = np.array([m["total_p10"] for m in meses])
    teto = np.array([m["total_p90"] for m in meses])

    figura, eixo = plt.subplots(figsize=(9.6, 5.0), dpi=170)
    figura.patch.set_facecolor(t["surface"])
    eixo.set_facecolor(t["surface"])

    largura = 0.5
    eixo.bar(x, firme, largura, color=t["firme"], zorder=3, label="já vendido")
    # A folga de 2px entre os blocos separa os dois sem precisar de borda.
    eixo.bar(x, nova, largura, bottom=firme + (teto.max() * 0.004),
             color=t["estimado"], zorder=3, label="venda que ainda não veio")

    total = firme + nova
    eixo.errorbar(x, total, yerr=[total - piso, teto - total], fmt="none",
                  ecolor=t["muted"], elinewidth=1.6, capsize=7, zorder=4)

    for i, mes in enumerate(meses):
        eixo.text(i, teto[i] + teto.max() * 0.045, milhares(total[i]),
                  ha="center", va="bottom", color=t["primaria"],
                  fontsize=11, fontweight="bold")
        eixo.text(i, firme[i] / 2, f"{mes['parcela_firme_pct']:.0f}%",
                  ha="center", va="center", color="#ffffff",
                  fontsize=11, fontweight="bold", zorder=5)

    _moldura(
        eixo, figura, t,
        "Janeiro já está 87% vendido. Março, 10%.",
        f"{config.EMPRESA['nome']} · comissão a entrar no caixa · "
        f"posição em {pd.Timestamp(dados['posicao_em']):%d/%m/%Y} · base sintética",
    )
    eixo.set_xticks(x)
    eixo.set_xticklabels([rotulo(m["mes"]) for m in meses])
    eixo.set_ylim(0, teto.max() * 1.24)
    eixo.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(
            lambda v, _: "0" if v == 0 else f"R$ {v / 1000:.0f} mil"
        )
    )
    eixo.legend(loc="upper right", frameon=False, fontsize=10,
                labelcolor=t["secundaria"])

    saida = RAIZ / "docs" / f"previsao-{tema_nome}.png"
    figura.savefig(saida, facecolor=t["surface"], bbox_inches="tight")
    plt.close(figura)
    return saida


# ---------------------------------------------------------------------
# 2. O backtest
# ---------------------------------------------------------------------
def desenhar_backtest(tema_nome):
    t = TEMAS[tema_nome]
    apolices, parcelas = fontes.carregar()
    corte = pd.Timestamp(CORTE_DO_TESTE)
    meses = prever.meses_previstos(corte, config.HORIZONTE)

    defasagem = carteira.defasagem_historica(parcelas, corte)
    pendentes = carteira.a_receber(parcelas, apolices, corte)
    firme = carteira.espalhar(pendentes, defasagem, meses)
    serie = vendas.serie_de_vendas(apolices, corte)
    esteira = vendas.esteira_de_recebimento(apolices, parcelas, corte)
    nuvem = prever.simular(
        np.random.default_rng(config.SEED), serie, esteira, meses,
        config.SIMULACAO["rodadas"],
    )
    baixo, meio, alto = config.SIMULACAO["percentis"]
    verdade = realizado(parcelas, meses)

    x = np.arange(len(meses))
    base = np.array([firme[m] for m in meses])
    previsto = base + np.percentile(nuvem, meio, axis=0)
    piso = base + np.percentile(nuvem, baixo, axis=0)
    teto = base + np.percentile(nuvem, alto, axis=0)
    real = np.array([verdade[m] for m in meses])
    firme_pct = base / previsto * 100

    figura, eixo = plt.subplots(figsize=(9.6, 5.0), dpi=170)
    figura.patch.set_facecolor(t["surface"])
    eixo.set_facecolor(t["surface"])

    eixo.bar(x, teto - piso, 0.52, bottom=piso, color=t["firme"],
             alpha=0.22, zorder=2)
    # Anel da cor do fundo nos dois marcadores: em outubro eles quase
    # coincidem, e sem o anel o previsto some atrás do realizado como se
    # o dado estivesse faltando. A coincidência é o resultado, e ela
    # precisa ser visível.
    # O previsto é desenhado MAIOR que o realizado de propósito. Em
    # outubro os dois praticamente coincidem, e com o marcador menor o
    # azul sumia atrás do preto como se faltasse dado. Maior, sobra um
    # anel azul em volta, e a coincidência aparece como o que ela é: o
    # melhor resultado dos três meses.
    eixo.scatter(x, previsto, s=150, color=t["firme"], zorder=4,
                 edgecolors=t["surface"], linewidths=1.6, label="previsto")
    eixo.scatter(x, real, s=80, color=t["real"], marker="D", zorder=5,
                 edgecolors=t["surface"], linewidths=1.4, label="realizado")

    for i in range(len(meses)):
        eixo.annotate("", xy=(i, real[i]), xytext=(i, previsto[i]),
                      arrowprops={"arrowstyle": "-", "color": t["muted"],
                                  "linewidth": 1.2, "linestyle": (0, (2, 2))})
        erro = (previsto[i] - real[i]) / real[i] * 100
        eixo.text(i + 0.3, (previsto[i] + real[i]) / 2, f"{erro:+.1f}%",
                  va="center", ha="left", color=t["secundaria"],
                  fontsize=10, fontweight="bold")

    _moldura(
        eixo, figura, t,
        "Quanto mais o mês depende de venda nova, maior o erro",
        f"{config.EMPRESA['nome']} · previsão feita em {corte:%d/%m/%Y}, "
        "conferida depois · a faixa é o intervalo de 10% a 90%",
    )
    # O "% já vendido" vira segunda linha do rótulo do eixo em vez de
    # texto solto: solto, ele briga com a legenda por espaço vazio.
    eixo.set_xticks(x)
    eixo.set_xticklabels(
        [f"{rotulo(m)}\n{p:.0f}% já vendido" for m, p in zip(meses, firme_pct)]
    )
    eixo.set_ylim(piso.min() * 0.88, teto.max() * 1.08)
    eixo.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(
            lambda v, _: "0" if v == 0 else f"R$ {v / 1000:.0f} mil"
        )
    )
    # Canto inferior esquerdo: é o único pedaço que fica vazio nos três
    # meses. No alto ela brigava com a faixa de dezembro, e na linha do
    # subtítulo escrevia por cima dele.
    eixo.legend(loc="lower left", frameon=False, fontsize=10,
                labelcolor=t["secundaria"])

    saida = RAIZ / "docs" / f"backtest-{tema_nome}.png"
    figura.savefig(saida, facecolor=t["surface"], bbox_inches="tight")
    plt.close(figura)
    return saida


def main():
    dados = json.loads(
        (config.PASTA_SAIDA / "previsao.json").read_text(encoding="utf-8")
    )
    for tema in TEMAS:
        print("gerado:", desenhar_previsao(tema, dados))
        print("gerado:", desenhar_backtest(tema))


if __name__ == "__main__":
    main()

# previsao-receita

> **Quanto de comissão entra no caixa nos próximos três meses**, separando o que já está vendido do que ainda precisa ser vendido.
>
> A descoberta que organiza o projeto: **a maior parte dessa resposta não é previsão, é soma.**

![Dados sintéticos](https://img.shields.io/badge/dados-sintéticos-7C3AED?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=flat-square&logo=python&logoColor=white)
![Três dependências](https://img.shields.io/badge/dependências-3_e_nenhuma_de_série_temporal-16A34A?style=flat-square)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/previsao-dark.png">
  <img alt="Gráfico de barras empilhadas com a comissão prevista para janeiro, fevereiro e março de 2026. Janeiro soma R$ 389 mil, dos quais 87% já estão vendidos. Fevereiro soma R$ 281 mil com 22% já vendido. Março soma R$ 301 mil com 10% já vendido. Cada barra tem uma linha de erro mostrando o intervalo, e ela cresce conforme a parte já vendida diminui." src="docs/previsao-light.png">
</picture>

> Repare no azul encolhendo e na barra de erro crescendo junto. **São o mesmo fato visto de dois jeitos:** quanto menos do mês já está contratado, mais o número depende de uma venda que ninguém fez ainda. Janeiro é quase um extrato; março é quase uma aposta.

---

## O problema

"Quanto entra nos próximos três meses" é a pergunta que a diretoria faz toda semana, e a resposta costuma ser um número só, sem faixa e sem origem. Quem recebe não sabe se está olhando um compromisso ou um palpite, e trata os dois igual.

O reflexo de quem trabalha com dado é pegar a série mensal de receita e ajustar um modelo. O problema é que, numa corretora de seguro garantia, **a maior parte do dinheiro dos próximos meses já foi vendida**: são parcelas de apólices que existem, com vencimento marcado e valor definido em contrato.

Prever o que já está contratado é trocar um número certo por um número aproximado.

## O que eu fiz

Uma previsão em duas partes, somadas e mostradas separadas:

```
receita prevista  =  carteira já vendida  +  venda que ainda não veio
                     (soma de contrato)     (aí sim, estimativa)
```

Quatro decisões que não eram óbvias:

**1. Só a segunda parte é prevista.** A carteira é somada, não modelada. O que resta de incerteza nela é apenas **quando** o dinheiro cai, e mesmo isso é medido no histórico: a seguradora repassa no mês do vencimento em 29% dos casos e no mês seguinte em 67%.

**2. Nenhuma biblioteca de série temporal.** A série tem doze pontos mensais. Doze pontos não sustentam ARIMA, Prophet nem sazonalidade: qualquer um deles encontraria um padrão que não existe e o apresentaria com casas decimais. O que doze pontos sustentam é uma média com dispersão, e a honestidade de dizer que é isso.

**3. A previsão é de venda, não de recebimento.** A série de recebimento dos primeiros meses é baixa porque a operação ainda não tinha carteira, não porque vendeu pouco. Usá-la para estimar o futuro confundiria arranque com desempenho. Prevê-se a venda e depois ela é convertida em caixa pela esteira de recebimento medida no histórico.

**4. A faixa vem de simulação, não de fórmula.** São 4.000 futuros sorteados a partir do histórico, cada um espalhado pela esteira. A faixa sai dos percentis dessa nuvem. Fórmula fechada exigiria supor normalidade e independência que ninguém verificou.

## O resultado

```
  posição em           31/12/2025
  carteira a receber   R$ 444.412,22
  venda mensal         R$ 329.797,04 ± R$ 84.096,31  (25,5% de variação)

  esteira de recebimento: de cada real vendido no mês,
     14,1% cai no mesmo mês
     49,2% cai 1 mês depois
     16,4% cai 2 meses depois
      6,0% cai 3 meses depois
```

| Mês | Já vendido | Venda nova | Total | Faixa |
|---|---:|---:|---:|---|
| jan/26 | R$ 339.656 · **87%** | R$ 49.121 | **R$ 388.777** | R$ 375 mil a R$ 397 mil |
| fev/26 | R$ 61.607 · **22%** | R$ 219.881 | **R$ 281.488** | R$ 206 mil a R$ 318 mil |
| mar/26 | R$ 28.610 · **10%** | R$ 272.354 | **R$ 300.964** | R$ 227 mil a R$ 342 mil |
| **trimestre** | **R$ 429.873** | R$ 531.357 | **R$ 961.230** | |

**45% do trimestre já está contratado.** Isso não é previsão, é soma.

### O backtest

Previsão que não foi conferida contra a realidade é opinião com gráfico. Este projeto finge que é 30/09/2025, esconde tudo que veio depois, prevê o trimestre seguinte, e abre o envelope:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/backtest-dark.png">
  <img alt="Gráfico do backtest com três meses. Em outubro de 2025, com 85% já vendido, o previsto e o realizado praticamente coincidem, com erro de 0,2%. Em novembro, com 28% já vendido, o erro é de 6,8%. Em dezembro, com 12% já vendido, o realizado fica acima da faixa prevista e o erro é de 14,5%." src="docs/backtest-light.png">
</picture>

| Mês | Previsto | Realizado | Erro | Já contratado |
|---|---:|---:|---:|---:|
| out/25 | R$ 303.705 | R$ 303.063 | **+0,2%** | 85% |
| nov/25 | R$ 290.121 | R$ 271.647 | **+6,8%** | 28% |
| dez/25 | R$ 310.891 | R$ 363.488 | **−14,5%** | 12% |

**2 de 3 dentro da faixa, erro médio de 7,2%.** E a correlação salta aos olhos: o erro cresce exatamente na proporção em que o mês depende de venda nova. Dezembro, o único que escapou da faixa, era o mês com apenas 12% contratado.

Isso não é coincidência, é a tese do projeto se confirmando: **o que erra é a parte que foi prevista de verdade.**

## Como rodar

```bash
git clone https://github.com/Lucasnevesads/base-sintetica-seguros
cd base-sintetica-seguros && pip install -r requirements.txt && python src/gerar_base.py && cd ..

git clone https://github.com/Lucasnevesads/previsao-receita
cd previsao-receita
pip install -r requirements.txt
python src/prever.py
python src/backtest.py
```

---

## 🔍 Detalhe técnico

### As peças

| Arquivo | O que faz |
|---|---|
| `src/carteira.py` | a parte que **não** é previsão: soma o contratado e espalha pelos meses |
| `src/vendas.py` | a série de venda e a esteira que a converte em caixa |
| `src/prever.py` | junta as duas e simula a faixa |
| `src/backtest.py` | volta no tempo e confere |

### Um bug que só o backtest pegaria

A primeira versão dava **0 de 3** dentro da faixa, com 59% de erro médio, e uma linha impossível no rodapé: *"104% do trimestre já estava contratado"*.

Mais de 100% não existe, e foi esse número que denunciou o defeito. A função da carteira filtrava por data de pagamento e de vencimento, mas **não pela data de emissão da apólice**. Entravam parcelas de apólices vendidas depois do corte, e a simulação de venda nova somava essas mesmas vendas outra vez.

Com o filtro certo: 2 de 3 na faixa e 7,2% de erro médio.

Nenhuma métrica pegaria isso sozinha. O backtest pegou porque comparou com a realidade, e o rodapé pegou porque tinha uma quantidade que **não podia** passar de 100%. Número com limite conhecido é um teste de graça.

### O primeiro mês da série fica de fora

Janeiro de 2025 é o primeiro mês da operação e vendeu pouco por ser o primeiro, não por ser ruim. Incluí-lo na estimativa de venda futura puxaria a média para baixo por um motivo que não vai se repetir.

Está em configuração, não no código, para que a escolha seja visível e discutível.

### Limitações

- **Doze pontos mensais.** É pouco para qualquer coisa. Não dá para separar tendência de sazonalidade, nem afirmar que dezembro é forte: pode ser sazonal, pode ser sorte. A reamostragem não assume tendência nenhuma justamente por isso.
- **A esteira de recebimento é estável por suposição.** Se uma seguradora mudar o prazo de repasse, a conversão de venda em caixa muda e o modelo demora meses para perceber.
- **Não há funil.** Uma corretora de verdade sabe quantas propostas estão em cotação, e isso é informação de futuro muito melhor que a média histórica. A base não tem funil, e com ele o primeiro mês de "venda nova" deixaria de ser estimativa cega.
- **Não há inadimplência de seguradora.** Toda parcela pendente é tratada como certa, só com data incerta. O projeto de [alerta](https://github.com/Lucasnevesads/alerta-comissao-atrasada) mostra que parte dela atrasa de verdade.
- **A faixa depende do passado ser parecido com o futuro.** É a suposição de toda reamostragem, e ela quebra exatamente quando mais importaria: numa virada de mercado.

---

## 🧪 Sobre os dados

Os dados são da **Norte Garantia**, uma corretora de seguro garantia **fictícia**, gerada em [`base-sintetica-seguros`](https://github.com/Lucasnevesads/base-sintetica-seguros). As seguradoras também são fictícias.

Nenhum dado de cliente ou de empresa real é usado, em nenhuma etapa.

O nome da empresa fica isolado em [`config/empresa.yml`](config/empresa.yml). O código tem uma trava: se alguém mudar `sintetico: true` para `false`, o projeto para de rodar.

---

## 📄 Documentação

- [`docs/decisoes.md`](docs/decisoes.md) · por que cada escolha foi feita, e o que ela custou
- [`saida/previsao.json`](saida/previsao.json) · a previsão, a esteira e a defasagem medidas

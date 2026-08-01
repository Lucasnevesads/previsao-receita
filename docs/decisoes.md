# Decisões do projeto

Registro do **porquê**, não do que foi feito. O código já mostra o que foi feito.

---

## A maior parte da resposta não é prevista, é somada

**A escolha:** a receita dos próximos meses é dividida em duas partes. A carteira já vendida é **somada** a partir dos contratos que existem. Só a venda que ainda não aconteceu passa por um modelo.

**Por quê:** o reflexo diante de "quanto entra nos próximos três meses" é pegar a série mensal e ajustar alguma coisa nela. Mas numa corretora de seguro garantia boa parte desse dinheiro já tem apólice emitida, parcela definida e vencimento marcado. Prever isso é trocar um número certo por um número aproximado.

O ganho não é só precisão. É que a divisão diz a quem lê **em que parte confiar**: janeiro está 87% contratado e março 10%, e tratar os dois como o mesmo tipo de número é o que faz uma diretoria se surpreender.

**O que custa:** duas mecânicas para manter em vez de uma, e a necessidade de explicar a divisão toda vez. Vale: o número único é mais fácil de produzir e mais fácil de usar errado.

---

## Nenhuma biblioteca de série temporal

**A escolha:** sem statsmodels, sem Prophet, sem sktime. A venda futura é estimada por reamostragem do histórico.

**Por quê:** a série tem doze pontos mensais. Isso não sustenta ARIMA, não sustenta decomposição sazonal e não sustenta tendência. Qualquer um desses métodos devolveria um resultado, com casas decimais e intervalo, e o resultado seria um padrão encontrado no ruído.

Usar uma ferramenta forte sobre dado insuficiente não melhora a previsão: melhora a **aparência** da previsão, o que é pior, porque quem lê passa a confiar mais do que deveria.

**O que custa:** o modelo não captura sazonalidade nem tendência, e se elas existirem ele erra. Com três ou quatro anos de série a conta inverte e a decisão precisa ser revista. Está registrada assim de propósito.

---

## Prever venda, e não recebimento

**A escolha:** a série modelada é a comissão por **mês de emissão**. Ela é depois convertida em caixa pela esteira de recebimento medida no histórico.

**Por quê:** a série de recebimento tem um vício no começo. Janeiro de 2025 recebeu R$ 51 mil e maio recebeu R$ 412 mil, e a diferença não é desempenho comercial: é que em janeiro ainda não havia carteira para receber. Estimar venda futura a partir dessa série confundiria arranque com capacidade.

A série de venda não tem esse vício, porque uma apólice emitida em janeiro conta em janeiro inteira.

**O que custa:** uma etapa a mais, a esteira, que precisa ser estimada e pode mudar. Em compensação ela é observável e fica no relatório: de cada real vendido, 14,1% cai no mesmo mês e 49,2% no seguinte.

---

## A faixa vem de simulação, não de fórmula

**A escolha:** 4.000 futuros sorteados, cada um espalhado pela esteira, e a faixa sai dos percentis da nuvem.

**Por quê:** uma fórmula fechada de intervalo exigiria supor normalidade dos erros e independência entre meses, e nenhuma das duas foi verificada. Simulação não precisa dessas suposições: ela precisa apenas do histórico e da mecânica, e as duas coisas estão à vista.

Simular também deixa a incerteza aparecer onde ela existe de verdade. A faixa de janeiro é estreita porque quase tudo já está contratado, e a de março é larga pelo motivo oposto. Uma fórmula única daria a mesma largura relativa aos três, o que seria falso.

**O que custa:** o resultado depende de semente. Ela está fixa em configuração e a saída é reprodutível, mas quem rodar com outra vai ver a faixa mudar nas casas finais.

---

## O primeiro mês da série fica de fora

**A escolha:** `meses_de_arranque: 1` em configuração, e não uma constante no código.

**Por quê:** janeiro de 2025 é o primeiro mês da operação. Vendeu pouco por ser o primeiro, não por ser fraco, e incluí-lo puxa a estimativa para baixo por um motivo que não vai se repetir.

Ficar em configuração é o ponto: descartar dado é uma decisão que precisa estar visível e ser discutível, não escondida numa linha de código.

**O que custa:** é um julgamento, não um teste. Alguém pode discordar de que janeiro foi arranque, e a única defesa é o número estar à vista para ser contestado.

---

## A carteira filtra por data de emissão, e a primeira versão esquecia isso

**O que aconteceu:** o backtest deu 0 de 3 dentro da faixa, 59% de erro médio, e um rodapé impossível: *"104% do trimestre já estava contratado"*.

**O que era:** a função da carteira filtrava por data de pagamento e de vencimento, mas não pela **data de emissão da apólice**. Entravam parcelas de apólices vendidas depois do corte, ou seja, dinheiro que naquele dia não estava na carteira de ninguém. E como a simulação de venda nova gera exatamente essas vendas, o mesmo dinheiro era contado duas vezes.

Com o filtro correto: 2 de 3 na faixa, 7,2% de erro médio.

**Por que fica registrado:** nenhuma métrica pegaria isso sozinha, porque um modelo que erra para mais continua produzindo números plausíveis. Quem pegou foram duas coisas: o backtest, que compara com a realidade, e um número com **limite conhecido**. "Percentual já contratado" não pode passar de 100%, e passou. Grandeza com teto natural é um teste de sanidade de graça, e vale colocar no relatório mesmo quando ela não é o assunto.

---

## O status da parcela não serve para saber o que já foi pago

**A escolha:** tudo que precisa saber "isso já tinha sido pago naquele dia?" olha `data_pagamento` comparada com a data de corte, e nunca o campo `status_comissao`.

**Por quê:** `status_comissao` é uma foto do fim da base. Uma parcela paga em novembro aparece como "Recebido" mesmo quando a pergunta é sobre setembro. Usar esse campo num backtest é vazamento puro: o modelo acertaria porque viu o futuro, e o resultado bonito esconderia que a mecânica está errada.

**O que custa:** o código fica mais verboso, com filtros de data repetidos em vez de uma comparação de texto. É o preço de o backtest significar alguma coisa.

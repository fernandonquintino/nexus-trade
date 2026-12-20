# Estratégias em ensemble: base e vencedor, no treino e no holdout

Mini-índice (WIN), barras de 5 minutos, com taxas e slippage já descontados e antes do imposto, salvo onde indicado. Todos os resultados estão na escala de 1 contrato, para comparar com a [página das estratégias simples](estrategias_simples.md). As porcentagens são sobre R$ 10.000.

**Resumo:** o melhor ensemble do treino ganhou R$ +38 por mês, com oscilação bem menor que a de uma estratégia sozinha. No holdout, perdeu R$ 117 por mês. Nenhum ensemble ganhou dinheiro no holdout, e a SMA 50/200 sozinha foi melhor que todos eles nos dois períodos em R$ por mês.

## Ensemble base, vencedor e a SMA 50/200

![Ensemble base, vencedor e SMA 50/200](figures/ensemble_principal.png)

- **Base (cinza):** média das 7 estratégias com parâmetros padrão.
- **Vencedor (laranja):** média das 7 estratégias com os parâmetros escolhidos no treino. Foi o único ensemble positivo no treino.
- **SMA 50/200 (azul):** uma estratégia só, como referência.

## Todos os ensembles

![Os quatro ensembles](figures/ensemble_todos.png)

| Ensemble | Treino: R$/mês | Treino: %/mês | Holdout: R$/mês | Holdout: %/mês | Holdout: intervalo de 95% (R$/mês) | Holdout após IR (R$/mês) | Sharpe treino | Sharpe holdout | Maior queda treino (R$) | Maior queda holdout (R$) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pesos iguais, 7 padrão (base) | −112 | −1,12% | −124 | −1,24% | [−270; 26] | −125 | −1,49 | −1,21 | 4.034 | 3.271 |
| **Pesos iguais, 7 ajustadas (vencedor)** | +38 | +0,38% | −117 | −1,17% | [−217; −17] | −117 | 0,75 | −1,69 | 677 | 2.909 |
| Volatilidade inversa, 7 padrão | −62 | −0,62% | −144 | −1,44% | [−250; −68] | −144 | −2,21 | −2,19 | 2.235 | 3.379 |
| Metade tendência, metade reversão | −101 | −1,01% | −144 | −1,44% | [−266; −19] | −145 | −1,63 | −1,67 | 3.647 | 3.594 |
| *Referência: SMA 50/200 sozinha* | +101 | +1,01% | +86 | +0,86% | [−175; 363] | +57 | 0,69 | 0,44 | 1.657 | 2.647 |

O significado das colunas está na [página das estratégias simples](estrategias_simples.md#as-sete-famílias).

## Como os ensembles foram feitos

### A ideia

Um ensemble é uma equipe de estratégias. Em vez de confiar todo o dinheiro a uma só, ele é dividido entre várias. A esperança é que, quando uma erra, outra acerte, e que o resultado do conjunto oscile menos.

Aqui a equipe sempre parte das mesmas sete famílias. Quatro seguem o movimento do preço (SMA, EMA, Donchian e ORB) e três apostam na volta dele (Bollinger, IFR e gap).

### Passo a passo

1. **Cada estratégia opera sozinha.** Ela segue as próprias regras, com o próprio contrato e os próprios custos, como se tivesse uma conta só dela. Uma não sabe o que a outra está fazendo.
2. **Anotamos o resultado de cada uma em cada dia**, já sem taxas e slippage. Nos dias em que não opera, o resultado é zero.
3. **Cada estratégia recebe um peso**, que é a fatia do dinheiro que cabe a ela. Os pesos somam 100%, o equivalente a 1 contrato.
4. **O resultado do ensemble no dia é a soma de cada resultado vezes o seu peso.** Com pesos iguais, é a média simples.
5. **Os pesos e os participantes foram definidos só com o treino** e congelados. No holdout, nada foi reajustado.

Portanto, **não há votação**. O ensemble não espera que a maioria concorde para comprar ou vender. Se a SMA está comprada e o IFR está vendido, as duas posições existem ao mesmo tempo, e somamos o que cada uma ganhou ou perdeu.

### Um exemplo real

Em 09/11/2022, as sete estratégias do ensemble vencedor tiveram estes resultados. Cada uma pesa 1/7:

| Estratégia | Resultado do dia (R$) | Parte no ensemble, 1/7 (R$) |
| --- | ---: | ---: |
| SMA | +395,50 | +56,50 |
| EMA | +360,50 | +51,50 |
| Donchian | +149,50 | +21,36 |
| Bollinger | −265,00 | −37,86 |
| IFR (RSI) | +71,50 | +10,21 |
| ORB | −31,50 | −4,50 |
| Gap | −31,50 | −4,50 |
| **Total** | +649,00 | **+92,71** |

A Bollinger teve uma perda grande, mas SMA, EMA e Donchian compensaram. Quem operasse só a Bollinger teria perdido R$ 265 e quem operasse só a SMA teria ganhado R$ 395,50. O ensemble ficou no meio, com R$ 92,71.

### Os cinco jeitos de montar a equipe

1. **Pesos iguais, 7 padrão (base).** As sete estratégias com parâmetros padrão, cada uma com 1/7. É o mais simples e serve de comparação, porque nada foi ajustado aos dados.
2. **Pesos iguais, 7 ajustadas (vencedor).** Também 1/7 para cada, mas usando a versão vencedora de cada família no treino (SMA 50/200, EMA 20/50 e assim por diante).
3. **Volatilidade inversa.** Quem oscila mais recebe menos dinheiro, e quem oscila menos recebe mais. O peso é proporcional a 1 dividido pela oscilação diária no treino. O cálculo olha só a oscilação, não o lucro. Como ORB e gap fazem no máximo uma operação por dia, com stop curto, ficaram com quase três quartos do total.
4. **Metade tendência, metade reversão.** Metade do dinheiro vai para as quatro que seguem o movimento (12,5% cada) e metade para as três que apostam na volta (16,7% cada). A ideia é equilibrar os dois estilos.
5. **Só as que ganharam no treino.** Entrariam apenas as estratégias padrão com resultado positivo no treino. Como nenhuma das sete foi positiva, a equipe ficou vazia e não operou. Por isso não aparece nos gráficos.

Pesos dos ensembles que usam as versões padrão:

| Estratégia | Pesos iguais | Volatilidade inversa | Metade / metade |
| --- | ---: | ---: | ---: |
| SMA | 14,3% | 4,3% | 12,5% |
| EMA | 14,3% | 4,5% | 12,5% |
| Donchian | 14,3% | 4,1% | 12,5% |
| Bollinger | 14,3% | 5,3% | 16,7% |
| IFR (RSI) | 14,3% | 7,8% | 16,7% |
| ORB | 14,3% | 31,1% | 12,5% |
| Gap | 14,3% | 42,9% | 16,7% |

### O que acontece quando juntamos as sete

![As sete estratégias e a média delas](figures/ensemble_construcao.png)

Cada linha cinza é uma das sete estratégias ajustadas. A laranja é a média delas, isto é, o ensemble vencedor.

| Estratégia ajustada | Treino: R$/mês | Holdout: R$/mês |
| --- | ---: | ---: |
| SMA | +101 | +86 |
| EMA | −47 | −112 |
| Donchian | +38 | −173 |
| Bollinger | +95 | −278 |
| IFR (RSI) | +107 | −105 |
| ORB | −17 | −55 |
| Gap | −9 | −181 |
| **Média = ensemble** | **+38** | **−117** |

## Por que não funcionou no holdout

- **Juntar reduz a oscilação, mas não cria lucro.** O ganho médio do ensemble é sempre a média dos participantes. No holdout, seis dos sete perderam, e a SMA 50/200 sozinha não compensou.
- **A redução da oscilação foi real.** No treino, a maior queda do ensemble foi de R$ 677, contra R$ 1.657 da SMA 50/200. O Sharpe também foi um pouco melhor (0,75 contra 0,69).
- **Os dois estilos se anulam.** Quando quem segue o movimento ganha, quem aposta na volta costuma perder. Os ganhos se cancelam, mas os custos das sete estratégias continuam sendo pagos: cerca de R$ 39 por mês no ensemble vencedor, contra R$ 19 na SMA 50/200.
- **Os parâmetros foram escolhidos no passado.** Parte do bom desempenho no treino era ajuste àquele período.

## Cuidados

- **Não dá para operar 1/7 de contrato.** O ensemble é uma conta de pesquisa. Na prática, seriam sete contas com 1 contrato cada, e os valores em R$ (ganhos, perdas e quedas) seriam sete vezes maiores no caso de pesos iguais.
- **Numa conta só, a corretora junta as posições.** Uma compra e uma venda de WIN se anulam, o que esta simulação não reproduz.
- **Um teste mais rigoroso dentro do treino já indicava pouco.** Escolhendo os parâmetros com dados anteriores e testando no semestre seguinte (2023 e 2024), o ensemble vencedor fez cerca de R$ +7 por mês, com intervalo de 95% de −55 a 67.
- **O dia 26/10/2026** (linha pontilhada) custou R$ 185 ao vencedor e R$ 945 ao de volatilidade inversa, que dá 43% do peso ao gap. Sem esse dia, todos continuariam negativos no holdout. O que aconteceu está explicado na [página das estratégias simples](estrategias_simples.md#parâmetros-e-o-dia-26102026).
- O holdout já tinha sido visto antes de os ensembles serem desenhados, então não é um teste totalmente novo.

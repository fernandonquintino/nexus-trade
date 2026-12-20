# Estratégias simples: versão base e vencedora, no treino e no holdout

Mini-índice (WIN), barras de 5 minutos, 1 contrato, com taxas e slippage já descontados e antes do imposto, salvo onde indicado. As porcentagens são sobre R$ 10.000.

**Resumo:** a SMA 50/200 é a única vencedora que ganhou nos dois períodos: R$ +101 por mês no treino e R$ +86 no holdout. Mesmo assim, o ganho não está comprovado: o intervalo de 95% do holdout vai de R$ −175 a R$ 363 por mês e inclui o zero. As outras seis vencedoras perderam dinheiro no holdout.

## O que está sendo comparado

- **Base:** a estratégia com os parâmetros padrão, definidos antes de olhar os dados.
- **Vencedora:** os parâmetros escolhidos dentro de cada família usando só o treino. Entre as combinações testadas, vence a que tem o melhor Sharpe considerando também as combinações vizinhas, para evitar um acerto isolado.
- **Treino:** 2022 a 2024. A vencedora foi escolhida aqui, então é normal que ela pareça boa nesse gráfico.
- **Holdout:** 2025 até 16/12/2026. Não foi usado na escolha, e por isso é o período que mais importa.

Cada gráfico recomeça do zero no início de cada período. O treino tem cerca de 36 meses e o holdout, 23; por isso a tabela usa valores por mês.

## A SMA 50/200 contra a SMA 9/21

![SMA 50/200 contra SMA 9/21](figures/simples_sma.png)

- **No treino**, a 50/200 acumulou R$ 3.620, enquanto a 9/21 perdeu R$ 8.134. A 50/200 usa médias mais lentas, opera menos e paga menos custos.
- **No holdout**, as duas terminaram próximas: R$ 1.999 e R$ 1.547. A vantagem da 50/200 foi o caminho mais suave: a maior queda foi de R$ 2.647, contra R$ 4.939.

## As sete famílias

![Base e vencedora das sete famílias](figures/simples_todas.png)

O padrão se repete: a linha azul fica acima da cinza no treino em todas as famílias, como esperado de uma escolha feita ali. No holdout, essa vantagem some ou se inverte em EMA, Donchian e IFR.

| Estratégia | Treino: R$/mês | Treino: %/mês | Holdout: R$/mês | Holdout: %/mês | Holdout: intervalo de 95% (R$/mês) | Holdout após IR (R$/mês) | Sharpe treino | Sharpe holdout | Maior queda treino (R$) | Maior queda holdout (R$) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA – base | −228 | −2,28% | +66 | +0,66% | [−499; 607] | +32 | −0,79 | 0,17 | 8.421 | 4.939 |
| SMA – vencedora | +101 | +1,01% | +86 | +0,86% | [−175; 363] | +57 | 0,69 | 0,44 | 1.657 | 2.647 |
| EMA – base | −291 | −2,91% | −45 | −0,45% | [−570; 497] | −50 | −1,06 | −0,12 | 11.486 | 4.524 |
| EMA – vencedora | −47 | −0,47% | −112 | −1,12% | [−281; 66] | −112 | −0,46 | −0,87 | 1.910 | 3.219 |
| Donchian – base | −127 | −1,27% | +56 | +0,56% | [−567; 649] | +32 | −0,42 | 0,13 | 7.896 | 6.045 |
| Donchian – vencedora | +38 | +0,38% | −173 | −1,73% | [−650; 326] | −182 | 0,15 | −0,45 | 5.579 | 6.669 |
| Bollinger – base | −30 | −0,30% | −574 | −5,74% | [−1.058; −71] | −574 | −0,13 | −1,69 | 4.351 | 14.726 |
| Bollinger – vencedora | +95 | +0,95% | −278 | −2,78% | [−796; 245] | −279 | 0,37 | −0,77 | 2.660 | 10.044 |
| IFR (RSI) – base | −17 | −0,17% | −91 | −0,91% | [−480; 270] | −91 | −0,11 | −0,34 | 2.379 | 7.348 |
| IFR (RSI) – vencedora | +107 | +1,07% | −105 | −1,05% | [−484; 269] | −106 | 0,53 | −0,40 | 2.697 | 5.369 |
| ORB – base | −67 | −0,67% | −73 | −0,73% | [−128; −19] | −74 | −1,67 | −1,83 | 2.815 | 1.879 |
| ORB – vencedora | −17 | −0,17% | −55 | −0,55% | [−112; −1] | −57 | −0,43 | −1,37 | 1.731 | 1.726 |
| Gap – base | −23 | −0,23% | −203 | −2,03% | [−408; −83] | −204 | −0,79 | −1,59 | 1.388 | 4.859 |
| Gap – vencedora | −9 | −0,09% | −181 | −1,81% | [−380; −66] | −181 | −0,40 | −1,43 | 627 | 4.205 |

**Como ler:** *Sharpe* compara o ganho com a oscilação (quanto maior, melhor; negativo significa perda). *Maior queda* é a maior perda entre um pico e o fundo seguinte. Quando o *intervalo de 95%* inclui o zero, o resultado pode ser apenas sorte ou azar.

## Parâmetros e o dia 26/10/2026

| Família | Base | Vencedora | Base em 26/10/2026 (R$) | Vencedora em 26/10/2026 (R$) |
| --- | --- | --- | ---: | ---: |
| SMA | 9/21 | **50/200** | −1.626 | −131 |
| EMA | 9/21 | 20/50 (médias reiniciam a cada dia) | −932 | 0 |
| Donchian | 20 barras | 100 barras, folga de 20 pontos | 684 | −131 |
| Bollinger | 20 barras, 2 desvios | 50 barras, 1,5 desvio | −491 | 420 |
| IFR (RSI) | 14 barras, 30/70 | 21 barras, 40/60 | 887 | 665 |
| ORB | 15 minutos | 5 minutos | −32 | −32 |
| Gap | 300 pontos | 500 pontos | −2.087 | −2.087 |

A linha pontilhada nos gráficos marca **26/10/2026**. O índice abriu 14,9% abaixo do fechamento anterior, ficou parado nesse preço por cerca de 30 minutos, teve uma pausa e reabriu ainda mais baixo. O volume é alto e os preços permaneceram no novo patamar nos dias seguintes, então o dia foi tratado como movimento real e mantido.

Ele pesa muito no resultado do gap: a ordem de stop só foi executada na reabertura, muito além dos 150 pontos. Sozinho, esse dia responde por R$ 2.087 dos R$ 4.205 perdidos pela vencedora do gap no holdout. Sem ele, a perda seria de R$ 2.118. Na SMA 50/200, o efeito foi pequeno (R$ −131).

## Cuidados

- O holdout já tinha sido visto antes de parte do estudo. Um teste realmente novo só virá com os pregões a partir de 21/12/2026.
- A vencedora de Bollinger aqui (50 barras, 1,5 desvio) é a da seleção refeita sem limite de margem, a mesma usada nos ensembles. A seleção original, em `selection.json`, tinha 2 desvios.
- São simulações sem limite de margem, isto é, a estratégia continua operando mesmo depois de perdas grandes.

Veja também: [estratégias em ensemble](estrategias_ensemble.md) e o [resumo do estudo](summary.md) (em inglês).

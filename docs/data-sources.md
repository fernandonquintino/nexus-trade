# Data sources

**Most useful purchase or request: WIN and WDO minute candles from before 2022.** Those years were never used here, so they would give the first untouched test in a long time. No published price was found for an individual, so the first step is to ask.

Prices were read on 23 December 2026. "Unconfirmed" means that the provider's own page could not be read.

## What the project already has

| Data | Candles | Years | From |
| --- | --- | --- | --- |
| WIN | 1 and 5 minutes | Dec 2021 to Dec 2026 | Clear's MetaTrader 5 |
| WDO, S&P 500 micro future, interest rate future (DI), full index (IND) | 1 minute | Dec 2021 to Dec 2026 | Clear's MetaTrader 5 |
| PETR3, PETR4, VALE3, ITUB4, BBDC4, BOVA11 | 1 minute | Dec 2021 to Dec 2026 | Clear's MetaTrader 5 |
| Brent | 1 minute | Jan 2021 to 13 Nov 2026 | HistData, which goes back to 2010 |
| Ibovespa, S&P 500, gold, dollar | Daily | 2003 to 2026 | Yahoo |
| CDI | Daily | 2000 to 2026 | Central bank |

The intraday files stay on the local machine; the daily series are downloaded when a study needs them. Provider terms do not allow publishing them.

## Brazilian market

| Source | What it offers | Price | How to get it | Watch out |
| --- | --- | --- | --- | --- |
| **Another broker's MetaTrader 5** | Minute candles; the server may go further back than Clear's five years | Often free with an account; confirm | Open a demo or real account and scroll back in the chart | Depth is unknown until checked |
| **Clear MetaTrader 5, real server** | Same as today; only the demo server was checked | Listed as free for real accounts; unconfirmed | Log in to the real server and compare the first date | May have the same depth |
| **B3 licensed distributors** | Historical series not shown on B3's site | Ask for a quote | [Distributor list](https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/distribuidores/distribuidores-licenciados/) | Ask for WIN and WDO, 1 minute, unadjusted, with contract dates |
| **B3 UP2DATA On Demand** | A store for past series, announced in 2018 with intraday data | Ask for a quote | [Announcement](https://www.b3.com.br/pt_br/noticias/up2data-on-demand-8AA8D0CC963AC85801963E19F1E219E6.htm) | Old page; confirm that the store still exists |
| **B3 UP2DATA subscription** | End-of-day data for every market | R$ 1,698.24 a month | [Price policy, October 2025](https://b3.com.br/data/files/78/85/A9/CB/DD3F1A108E6A2C1AAC094EA8/UP2DATA_Politica_Comercial_2.4.5.pdf) | Companies only, and no minute candles: **not worth it here** |
| **B3 historical quotes (COTAHIST)** | Daily stock prices since 1986, without dividend adjustment | Free | [Download by hand](https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/) | The page forbids automated collection, including by AI tools |
| **ProfitChart (Nelogica)** | Trading platform with intraday history | Unconfirmed: figures from R$ 160 to R$ 460 a month were found | Ask Nelogica or the broker | Before paying, ask how many years of minutes it keeps and whether they can be exported |
| **brapi.dev** | Stocks and futures through an API | Free plan; Pro R$ 116.66 a month, billed yearly | [Prices](https://brapi.dev/pricing) | Futures are daily, about 1 year; minute candles only for 7 days. **Too short** |

## International markets

Useful for gold, oil, the S&P 500 and swing trading.

| Source | What it offers | Price | Watch out |
| --- | --- | --- | --- |
| **[HistData](https://www.histdata.com/f-a-q/)** | 1-minute gold, S&P 500, Brent, WTI and currencies | Free | Broker prices, not exchange prices; no contract-change dates; no guarantee |
| **[Dukascopy](https://github.com/Leo4815162342/dukascopy-node)** | Tick data for currencies, gold, Brent and indexes; Brent from 2006 | Free | Broker prices. Facts come from a third-party download tool |
| **[Databento](https://databento.com/futures)** | Exchange data. CME since 2010, ICE Brent since 2018 | Pay per use, from US$ 0.50 per GB (CME) and US$ 1.75 per GB (Brent). US$ 125 of free credit for new users | The site shows the price before the download. B3 is not listed |
| **[Kibot](https://www.kibot.com/buy.aspx)** | 1-minute futures since 2009 | US$ 110 for the S&P 500 future; US$ 220 for 10 markets; US$ 520 for all | One-time payment. Check that Brent and gold are included |
| **[FirstRate Data](https://firstratedata.com/b/29/futures-most-active)** | 1-minute data for 130 futures since 2008, with Brent, gold, S&P 500 and the Brazilian real | US$ 299 according to a third-party listing; unconfirmed | Updates cost US$ 59.95 a month after the first month |
| **Yahoo Finance** | Daily prices for most markets; minutes for recent weeks only | Free | Personal use; unofficial access |
| **[Central bank of Brazil](https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados/ultimos/5?formato=json)** | CDI, dollar and other official rates | Free | Daily only |

## Suggested order

1. **Free, this week:** check the first date available for WIN and WDO on Clear's real server and on another broker's MetaTrader. If either goes back before December 2021, download everything.
2. **Free, one message:** ask two or three B3 distributors for WIN and WDO minute candles from 2015 to 2021. The message below can be used as it is.
3. **Free, when starting the gold or swing study:** Yahoo for daily prices and HistData for gold minutes.
4. **Paid, only if a study needs it:** Databento's free credit first, then Kibot or FirstRate.

> Hello. I am an individual doing personal research, with no redistribution. I need historical 1-minute candles (open, high, low, close, volume) for the B3 futures WIN and WDO, from January 2015 to December 2021, by individual contract or as a continuous series without adjustment and with the contract-change dates. Could you tell me the price, the format, the exact period available and the terms of use?

**A price limit worth setting.** The best strategy here made about R$ 100 a month before tax on one contract. A data set that costs R$ 1,000 takes ten good months to pay for itself, and its most likely result is to show that a rule does not work. That is still useful, since it is cheaper than finding out with real money.

## What to check in any new data

- Trading hours and time zone, and missing days.
- Contract-change dates, and whether prices were adjusted for them.
- Dividends: Clear's stock prices are adjusted, so they are not the prices really traded.
- The overlap with current data: the same days should give almost the same candles.
- The licence: personal use is enough for research, but nothing can be published in this repository.

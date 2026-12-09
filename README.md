# riesgo-default: default probabilities implied by Argentine USD bonds, and the NY-law vs local-law gap

Reads the market price of eleven USD sovereign bonds (six New York law Globales, GD; five local-law
Bonares, AL/AE) and backs out the **risk-neutral** default probability each price implies, for
several recovery assumptions, using the US Treasury curve as the risk-free curve. Then it compares
New York law and local law bonds that have identical cash flows.

Risk-neutral probabilities include risk premia and liquidity effects. They are **not** forecasts of
default frequency.

Data: closing prices of 2026-12-07 from [data912.com](https://data912.com) (hobby source, USD-settled
segment, tickers ending in `D`) and the
[US Treasury daily par yield curve](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/)
of the same day. Downloaded on 2026-12-09.

## Findings

Constant hazard rate (annual) and cumulative 5-year default probability (PD) implied by each price.
Recovery is a pure assumption, shown for a grid; this project does not estimate it.

| Bond | Law | Price | Yield % | Z-spread % | Hazard %/yr R=0 | R=25% | R=40% | R=55% | 5y PD % R=0 | R=25% | R=40% | R=55% |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AE38 | AR | 66.72 | 14.86 | 9.51 | 9.1 | 13.7 | 19.9 | 38.3 | 37 | 50 | 63 | 85 |
| AL29 | AR | 51.76 | 13.26 | 8.14 | 7.8 | 10.8 | 14.1 | 20.2 | 32 | 42 | 51 | 64 |
| AL30 | AR | 50.88 | 15.83 | 10.57 | 10.0 | 14.2 | 19.0 | 28.9 | 39 | 51 | 61 | 76 |
| AL35 | AR | 63.49 | 14.24 | 8.93 | 8.5 | 12.7 | 18.1 | 33.8 | 35 | 47 | 60 | 82 |
| AL41 | AR | 59.85 | 13.84 | 8.48 | 8.1 | 12.7 | 19.6 | 50.0 | 33 | 47 | 63 | 92 |
| GD29 | NY | 52.20 | 12.50 | 7.41 | 7.2 | 9.9 | 12.8 | 18.3 | 30 | 39 | 47 | 60 |
| GD30 | NY | 52.50 | 13.66 | 8.50 | 8.2 | 11.4 | 15.1 | 22.3 | 33 | 44 | 53 | 67 |
| GD35 | NY | 67.52 | 12.89 | 7.64 | 7.4 | 10.7 | 14.9 | 25.1 | 31 | 41 | 52 | 71 |
| GD38 | NY | 72.52 | 12.61 | 7.37 | 7.1 | 10.4 | 14.4 | 24.0 | 30 | 40 | 51 | 70 |
| GD41 | NY | 63.76 | 12.52 | 7.22 | 7.0 | 10.6 | 15.6 | 31.6 | 29 | 41 | 54 | 79 |
| GD46 | NY | 61.25 | 11.28 | 5.97 | 5.8 | 8.8 | 13.0 | 25.7 | 25 | 36 | 48 | 72 |

- **The recovery assumption dominates the level.** The price fixes the spread, roughly hazard x
  (1 - recovery). Moving the assumed recovery from 0% to 40% roughly doubles the implied hazard
  (for example GD30: 8.2% to 15.1% per year). Any single "probability of default" quoted without its
  recovery assumption is not meaningful.
- **At R=55% the numbers are unreliable.** For bonds trading close to 55% of outstanding principal
  (AL41: price 59.85 on 100 outstanding) the solution is extremely sensitive to the price: AL41's
  5-year PD jumps to 92%. Read the R=55% columns as a warning, not a result.
- **5y PD extrapolates the constant hazard** beyond the maturity of the 2029 and 2030 bonds.

### New York law vs local law

The two laws have the same cash flows for each maturity (checked, see `riesgo/schedules.py`), so
the price gap is a clean comparison.

| Maturity | NY | Local | Price NY | Price local | Yield gap (bp) | Hazard gap R=40% (pp) | 5y PD NY % | 5y PD local % |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 29 | GD29 | AL29 | 52.20 | 51.76 | 76 | 1.3 | 47 | 51 |
| 30 | GD30 | AL30 | 52.50 | 50.88 | 217 | 3.9 | 53 | 61 |
| 35 | GD35 | AL35 | 67.52 | 63.49 | 135 | 3.2 | 52 | 60 |
| 38 | GD38 | AE38 | 72.52 | 66.72 | 224 | 5.5 | 51 | 63 |
| 41 | GD41 | AL41 | 63.76 | 59.85 | 132 | 4.0 | 54 | 63 |

- On 2026-12-07 every local-law bond traded at a lower price than its New York twin: a yield gap of
  76 to 224 bp.
- Over the daily history since 2021-09 (`results/yield_gap_summary.csv`), the local bond yielded more than
  its New York twin on 90% to 100% of days (exact shares in the summary file), depending on the maturity. The median gap fell for the
  last 250 observations compared with the whole sample for 2029, 2030, 2038 and 2041 and rose slightly
  for 2035; the gap is not stable.

![Yield gap history](results/law_gap_history.png)

- **What this does not show**: the gap is a market-price fact. Attributing it to legal risk
  (restructuring under local law can be changed by Argentine statute, as in 2020) is an interpretation.
  Liquidity, the settlement segment, the investor base and tax treatment are not separated. Several of
  the prices come from very small traded volumes (GD38: 289 nominal on the day).



## Method

- **Cash flows**: `riesgo/schedules.py`, copied from the `curvas-bonos` project. Amortisation,
  step-up coupons and dates are transcribed from the official 2020 documents cited there and in
  the sources below. Per 100 of original face.
- **Model**: reduced form, constant hazard h. If default happens, the holder receives R x the
  principal still outstanding (accrued interest is lost). The recovery leg is integrated on monthly
  cells. The hazard is found by root-finding so that the model price equals the dirty price
  (quoted price plus accrued interest, assumed clean).
- **Risk-free**: Treasury par yields of the day, linearly interpolated, read as annually compounded
  zero rates. This is an approximation (par is not zero).
- **Z-spread**: the constant spread over that curve reproducing the price, shown for comparison.
  With R=0, h = ln(1 + z-spread) exactly (a test checks it).

## Limitations

- Single day of prices; unofficial source; some bonds barely trade.
- The USD-MEP price embeds the local-dollar market premium; a price in offshore dollars would differ.
- Constant hazard rate: one number per bond, no term structure of default risk, no joint fit.
- Default is modelled as a single event with recovery of outstanding principal; no restructuring
  dynamics, no cross-default or acceleration terms.
- Treasury par yields treated as zero rates.
- Not investment advice.

## Reproduce

```bash
pip install -r requirements.txt
python run.py --download   # fetches prices and the Treasury curve, rebuilds results/
pytest
```

New data will change the numbers above.

## Sources and related work

- Bond terms, New York law: Republic of Argentina, Prospectus Supplement for the 2020 exchange
  (Decree 676/2020, Annex I), [copy hosted by Banco Nacion](https://www.bna.com.ar/Downloads/DECRETO676-2020-AnexoI-Suplemento_de_Prospecto_en_Ingles.pdf).
- Bond terms, local law: Ministerio de Economia, Resolucion 381/2020, Anexo II (Boletin Oficial 2020-08-18),
  [Biblioteca del Congreso, Legislacion Oficial Actualizada n. 137](https://bcn.gob.ar/uploads/Legislacion-Oficial-Actualizada-No-137-18-08-2020.pdf).
- Prices: [data912.com](https://data912.com). Risk-free: [US Treasury](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/).
- Inspiration (no code copied): [QuantLib](https://www.quantlib.org) (credit curve bootstrapping
  concepts). FinancePy is GPL and was not used.

Built with AI assistance.

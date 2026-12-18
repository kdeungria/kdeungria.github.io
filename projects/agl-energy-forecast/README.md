# AGL Energy: Forecasting Electricity Demand and Prices, and Hedging the Risk

An end-to-end energy markets project: public **AEMO** market data, cleaned in **Python** and **DuckDB**, forecast with statistical, machine learning and foundation models, turned into cost, risk and hedging decisions, and reported in **Power BI**.

**Business question:** how much will AGL's customers use tomorrow, what will that energy cost, how wrong could those forecasts be, and how should AGL protect itself on the days no forecast sees coming?

![Power BI dashboard](docs/screenshots/overview.png)

## Headline results (test period January to October 2026)

| Demand forecast error (NSW) | Price error vs benchmark | Spot exposure cut | South Australia shape premium | South Australia tail risk, hedged |
|:---:|:---:|:---:|:---:|:---:|
| **2.1%** | **40–50% lower** | **58–68%** | **34.6%** | **−17.6%** |

The test period was never used to train or tune any model.

## Key findings

**1. Rooftop solar is reshaping the grid.** In South Australia, midday grid demand is now less than half the evening peak (48%, down from 71% in FY2019), and 31% of half-hours have a negative price.

![The midday dip in grid demand deepens every year](docs/images/duck_curve.png)

**2. A few half-hours decide the year's cost.** The most expensive 1% of half-hours make up 19% of wholesale spend in NSW and 27% in South Australia.

![Share of wholesale spend from the most expensive half-hours](docs/images/cost_concentration.png)

**3. The forecasts are accurate on normal days.** Chronos-2 had the lowest error (2.1% of NSW demand), and LightGBM was the best model trained in-house (2.7%). Both beat the seasonal naive benchmark by a wide margin, and Diebold-Mariano tests confirm the ranking is not luck.

![Model accuracy, 2025 validation vs 2026 test](docs/images/model_accuracy_validation_vs_test.png)

![Demand forecasts in the 2026 peak week](docs/images/demand_forecast_peak_week.png)

**4. No model foresaw the price spikes.** The calibrated 80% ranges held 79–81% of outcomes overall, but only 25–40% of the most expensive half-hours. South Australia hit the $20,300/MWh price cap on 22 June 2026.

![Price forecasts in the most volatile week of 2026](docs/images/price_forecast_spike_week.png)

**5. South Australia carries the risk.** AGL's coal plants make it long in NSW and Victoria, and cut the cost of serving customers there by 76–78%. South Australia is short 99.4% of the time, and own generation saves only 15%.

![Cost of serving customers by region](docs/images/cost_to_serve.png)

**6. Swaps beat caps, and plant reliability is the biggest hedge.** All-swap books are on the efficient frontier; at published prices, $300 caps cost more than they pay back. An early plant closure would add $529M in NSW and $222M in Victoria, and no financial hedge covers it.

![Cost versus tail risk for every hedge mix](docs/images/hedge_frontier.png)

## Top recommendations

1. **Run Chronos-2 for day-ahead demand, with LightGBM as the in-house backup.** Together they cut energy bought or sold at spot by 58–68% against a rule of thumb.
2. **Hedge South Australia's whole net short with swaps.** This cuts tail risk (CVaR 95%) by 17.6% for 2.8% more expected cost.
3. **Treat plant reliability as the main hedge in NSW and Victoria.** Unit outages and early closure move the result far more than any contract does.

All findings, methods, assumptions and how to run the project are in the **[Project Guide](docs/PROJECT_GUIDE.md)**.

## How it works

```mermaid
flowchart LR
    A[AEMO, Open-Meteo<br/>public data] --> B[Python download] --> C[(DuckDB)]
    C --> D[EDA] --> E[Forecasting<br/>demand and price]
    E --> F[Cost, risk<br/>and hedging] --> G[Power BI]
```

| Tool | Used for |
|---|---|
| **Python** | Downloading 8 years of half-hourly data, cleaning, modelling, Monte Carlo simulation |
| **DuckDB** | One local database for the cleaned tables, queried with SQL |
| **Models** | Seasonal naive, GAM, SARIMAX, LEAR, LightGBM quantile, Chronos-2, conformal intervals, GARCH, extreme value theory |
| **Power BI** | Six-page dashboard for an energy markets team, saved as a Power BI project (.pbip) |

## Quick start

```bash
pip install -r requirements.txt
python python/01_download.py      # AEMO and weather data, 2019-01 to 2026-11 (30-60 minutes)
```

Then run the notebooks in order, 01 to 04. Open `powerbi/AGL-Energy_Dashboard.pbip` to see the dashboard. Prerequisites and manual downloads are in the [Project Guide](docs/PROJECT_GUIDE.md#how-to-run-it).

---

*All AGL positions, volumes and contracts are hypothetical. AGL's real customer load and hedge book are confidential. Market data is public (AEMO, Open-Meteo).*

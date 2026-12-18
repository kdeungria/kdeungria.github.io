# Project Guide: AGL Energy Forecasting, Risk and Hedging

The full write-up behind the [README](../README.md): every insight, the methods, the assumptions, the dashboard, and how to run the project.

An end-to-end energy markets project: public AEMO market data, cleaned in **Python** and **DuckDB**, forecast with statistical, machine learning and foundation models, turned into cost, risk and hedging decisions, and reported in **Power BI**. It answers one question an energy retailer's wholesale team cares about:

> **How much will our customers use tomorrow, what will it cost, how wrong could we be, and how do we protect ourselves on the days no forecast sees coming?**

AGL Energy is used as the example because it is a *gentailer*: it both generates electricity (Bayswater in NSW, Loy Yang A in Victoria, Torrens Island B in South Australia) and sells it to households. **All AGL positions, volumes and contracts are hypothetical.**

![Power BI dashboard](screenshots/overview.png)

---

## Headline results (test period January to October 2026)

| Metric | Result | What it means |
|---|---|---|
| Day-ahead demand error, NSW | **181 MW (2.1%)** with Chronos-2; 236 MW (2.7%) with LightGBM | Typical miss per half-hour, as a share of demand |
| Price error vs seasonal naive | **rMAE 0.47–0.60** | The models cut the "same as last week" error by about 40–50% |
| Energy exposed to spot | **58–68% less** than the benchmark | Less energy bought or sold at the last minute |
| Interval coverage | **79–81%** overall, **25–40%** in the top 1% price half-hours | Ranges are honest on normal days, not on spike days |
| Shape premium | NSW 7.0%, VIC 15.0%, **SA 34.6%** | How much more customers' load costs than the average price |
| Worst 5% of years, unhedged (CVaR 95%) | NSW $46M, VIC $88M, **SA $91M** loss | Several times a typical year's margin |
| Best hedge | Swaps only: **SA 100%**, NSW 70%, VIC 20% of the net short | SA tail risk −17.6% for +2.8% expected cost |

**The short version:**
- **Forecasts plan the normal day.** Demand is highly predictable, and the best models cut spot exposure by up to two-thirds.
- **Hedges protect against the days no forecast sees.** Price spikes are not predictable a day ahead, so they are managed with contracts.
- **The risk is different in each region.** NSW and VIC are covered by AGL's own coal plants, so their biggest risk is plant reliability. South Australia buys almost everything at spot, so its contract book matters most.

---

## Key insights

### 1. Customers use more electricity, but the grid supplies less of it

![Rooftop solar vs grid demand](images/rooftop_solar_vs_demand.png)

- NSW rooftop solar more than quadrupled, from 281 MW to 1,163 MW on average (FY2019 to FY2026).
- NSW grid (operational) demand slipped from 8,145 MW to about 7,480 MW, while customer (underlying) demand grew from 8,426 MW to 8,645 MW.
- So the models forecast **underlying** demand and treat solar as a separate input.

### 2. The duck curve gets deeper every year

![Duck curve](images/duck_curve.png)

- NSW midday grid demand fell from 90% of the evening level (FY2019) to 68% (FY2026). In South Australia it is now **48%**, down from 71%.
- The evening peak has not shrunk, so the climb from midday to evening is much steeper. That ramp is when prices are highest.

### 3. Temperature has a U-shaped effect

![Temperature vs demand](images/temperature_u_shape.png)

- Demand is lowest at 16–19 °C and rises on both hot and cold days. Each extra degree above the comfort point adds about 300 MW in NSW.
- A straight-line correlation misses this almost completely (−0.18 to 0.26), so the models use heating and cooling degrees or learn the curve directly.

### 4. Midday prices are now often negative

![Price by hour of day](images/price_by_hour.png)

![Negative prices and spikes](images/negative_prices_and_spikes.png)

- In FY2026 the median midday price was −$3/MWh in Victoria and −$8 in South Australia. The most expensive time is 6:30–7pm.
- Negative prices rose from 1.2% to **30.7%** of half-hours in South Australia (FY2019 to FY2026). Spikes above $300 peaked in the 2022 energy crisis and have fallen back, but not gone away.

### 5. A few half-hours decide the year's cost

![Cost concentration](images/cost_concentration.png)

- The most expensive 1% of half-hours make up 19% of wholesale spend in NSW and **27%** in South Australia. The top 10% make up 44–54%.
- This is why a retailer hedges: a forecast that is excellent on average but misses the spikes gets wrong exactly the half-hours that decide the year.

### 6. The best forecasts held up on unseen data

![Model accuracy, validation vs test](images/model_accuracy_validation_vs_test.png)

- **Demand** (average rMAE on the 2026 test): Chronos-2 **0.347**, LightGBM 0.476, SARIMAX 0.840, GAM 0.902.
- **Price:** Chronos-2 **0.469**, LightGBM 0.565, LEAR 0.599.
- Chronos-2 and the price models held steady or improved from 2025. The tuned demand models slipped (LightGBM 0.404 → 0.476), which is why an untouched test period matters.

![Diebold-Mariano tests](images/diebold_mariano_tests.png)

- Diebold-Mariano tests show the ranking is real: Chronos-2 is significantly better than every other demand model (p < 0.01), and LightGBM is significantly better than LEAR for price.

### 7. Forecasts catch heatwaves, but not price spikes

![Demand forecasts, 2026 peak week](images/demand_forecast_peak_week.png)

- On 8 January 2026, NSW demand peaked at about 14,800 MW. Chronos-2 forecast about 14,800 MW; LightGBM about 12,500 MW; the seasonal naive about 8,000 MW.

![Price forecasts, 2026 spike week](images/price_forecast_spike_week.png)

- South Australia hit the **$20,300/MWh** price cap on 22 June 2026. No model forecast it.
- The calibrated ranges hold 79–81% of all half-hours, but only 25–40% of the top 1% price half-hours.

### 8. A realistic forecast costs little accuracy

![Forecast drivers](images/forecast_drivers_cost.png)

- With *forecast* demand and solar instead of actual values (what AGL would really know the day before), price error rises by only 3–8%. The ranking does not change.

### 9. AGL is long in NSW and VIC, short in South Australia

![Net position](images/net_position.png)

- NSW and VIC are long on average (+296 MW and +303 MW) and short only in 20–23% of half-hours, mostly at midday when solar pushes coal down.
- South Australia is short **99.4%** of the time (−338 MW on average).

![Cost to serve](images/cost_to_serve.png)

- Own generation cuts the cost of serving customers by 76% in NSW and 78% in VIC, but only **15%** in South Australia.

### 10. A bad year costs several times a typical margin

![Earnings at risk](images/earnings_at_risk.png)

- With the energy charge at P75, the worst 5% of 500 simulated years lose $46M in NSW, $88M in VIC and $91M in SA (CVaR 95%).
- The risk sits in early summer and winter in NSW, summer heatwaves in VIC, and winter evenings in SA.

### 11. Swaps beat caps

![Hedge frontier](images/hedge_frontier.png)

- The efficient hedge is all swaps: 100% of the net short in SA, 70% in NSW, 20% in VIC.
- In SA, CVaR falls from $161.2 to $132.8/MWh (−17.6%) for $3.4/MWh more expected cost. At published premiums, $300 caps cost more than they pay back in every region.
- The setup reproduced the AER's hedged wholesale cost within 7% in NSW and 12–16% below it in VIC and SA, a gap explained by the flatter shape of the modelled load.

### 12. A hedge is insurance, not a bet

![Replaying 2026 with the hedged book](images/hedge_replay_2026.png)

- On 22 June 2026, the SA hedge cut the day's cost from $11.9M to $3.5M (−71%).
- Over January to October it cost $57M more than staying unhedged, because spot prices averaged $77.8/MWh against swaps struck at $98–112/MWh.

### 13. Plant reliability is the biggest risk in NSW and VIC

![Stress scenarios](images/stress_scenarios.png)

![Tornado](images/tornado.png)

![Reverse stress test](images/reverse_stress.png)

- Early closure adds **$529M** in NSW and **$222M** in VIC, and no financial hedge set on today's position covers it.
- In SA, the hedge absorbs 68% of a 2022-style gas shock and 58% of a heatwave.
- Results depend most on the size of the retail book and plant outages. Two half-hours at the cap with the largest unit out would wipe out a typical year's margin in NSW.

---

## Recommendations

1. **Run Chronos-2 for day-ahead demand, with LightGBM as the in-house backup.** Chronos-2 is the most accurate, but it is slow on a CPU (about 27 minutes for a year) and pre-trained outside AGL's control. LightGBM is fast, explainable and second best.
2. **Use the calibrated ranges to size everyday risk, not spike risk.** They are honest on normal days and at the evening peak, but miss most spikes.
3. **Hedge South Australia's whole net short with swaps.** It is short almost all the time and pays a 35% shape premium.
4. **Don't buy $300 caps at published premiums.** In this setup they cost more than they pay back in every region.
5. **In NSW and VIC, invest in plant reliability.** Outages and early closure move the result far more than any contract.

---

## Methodology

### Data

| Source | What | Resolution |
|---|---|---|
| AEMO aggregated price and demand | Spot price, operational demand | 5 and 30 minutes |
| AEMO MMSDM unit SCADA | Output of AGL's 13 units | 5 minutes, aggregated to 30 |
| AEMO rooftop PV | Estimated rooftop solar output | 30 minutes |
| AEMO DWGM and STTM | Gas prices (Victoria, Sydney, Adelaide) | Daily |
| Open-Meteo | Temperature for each region | Aggregated to 30 minutes |

Regions: NSW, Victoria and South Australia, January 2019 to October 2026.

### Train, validate, test

| Window | Period | Used for |
|---|---|---|
| Context | Jan 2019 to Sep 2021 | Lags, EDA and stress tests only |
| Train | Oct 2021 to Dec 2024 | Fitting the models |
| Validate | 2025 | Choosing settings and tuning (Optuna) |
| Test | Jan to Oct 2026 | Final scores, never seen before |

### Models

| Model | Target | Why |
|---|---|---|
| Seasonal naive | Both | The benchmark: "same time last week" |
| GAM | Demand | Smooth, explainable temperature and calendar effects |
| SARIMAX | Demand | Classic statistical time-series model |
| LEAR | Price | The standard price benchmark from the research (Lago et al., 2021) |
| LightGBM quantile | Both | Gradient boosting with P10/P50/P90 forecasts |
| Chronos-2 | Both | Pre-trained foundation model, zero-shot comparison |

Prices are transformed with **asinh** before modelling to tame the spikes. Prediction intervals are **conformally calibrated** on held-out errors.

### Risk and hedging

- **GARCH** to measure how long volatile spells last; **extreme value theory** for the spike tail.
- **Monte Carlo**: 500 simulated years of 2026–27 from 7-day blocks of real days, centred on contract prices, with plant outages.
- **VaR and CVaR 95%** for earnings at risk; a cost-versus-CVaR **frontier** across swap and cap mixes.
- **Stress tests**: heatwave, gas shock, early closure, extra outages; tornado sensitivity; reverse stress test.

### Metric definitions

| Metric | Definition |
|---|---|
| MAE | Average absolute error per half-hour |
| rMAE | MAE divided by the seasonal naive's MAE. Below 1 beats the benchmark |
| Coverage | Share of actual values inside the 80% range (target 80%) |
| Shape premium | Load-weighted price ÷ time-weighted price − 1 |
| VaR 95% | The loss exceeded in only 5% of simulated years |
| CVaR 95% | The average loss in the worst 5% of years |

### Key assumptions

| Item | Value |
|---|---|
| AGL's share of regional grid demand | NSW 20%, VIC 25%, SA 30% (hypothetical) |
| Running cost of own plants | Bayswater $19/MWh, Loy Yang A $12/MWh, Torrens Island B gas-indexed |
| Market price cap | $20,300/MWh (2025–26), $23,200/MWh (2026–27) |
| Cap contract strike | $300/MWh |
| Contract prices | ACIL Allen (DMO) and Frontier Economics (VDO) reports |

The full assumptions table, with every source, is at the top of notebook 04.

---

## Power BI report

`powerbi/AGL-Energy_Dashboard.pbip` is saved as a Power BI project (.pbip), so the report and model are plain text and can be version-controlled. It reads the CSV extracts in `data/powerbi/`. Pages:

1. **Overview**: the result, why it matters, and the recommendation, in dollar terms
2. **Forecasts**: forecast vs actual with P10–P90 ranges, by region and model
3. **Model accuracy**: rMAE and interval coverage
4. **Cost and risk**: cost to serve, shape premium, earnings at risk
5. **Hedging and stress tests**: hedge strategies, 2026 replay, scenarios
6. **Technical appendix**

![Forecasts page](screenshots/forecasts.png)
![Hedging and stress tests page](screenshots/hedging.png)

---

## Repository structure

```
agl-energy-forecast/
├── README.md
├── requirements.txt
├── docs/
│   ├── PROJECT_GUIDE.md        this guide
│   ├── images/                 charts from the notebooks
│   └── screenshots/            Power BI pages
├── python/
│   └── 01_download.py          downloads AEMO and weather data
├── notebooks/
│   ├── 01_data_preparation.ipynb
│   ├── 02_exploratory_data_analysis.ipynb
│   ├── 03_forecasting.ipynb
│   └── 04_cost_risk_and_hedging.ipynb
├── powerbi/
│   ├── AGL-Energy_Dashboard.pbip
│   ├── AGL-Energy_Dashboard.Report/
│   └── AGL-Energy_Dashboard.SemanticModel/
└── data/
    └── powerbi/                CSV extracts the dashboard reads (raw data is not committed)
```

---

## How to run it

You need Python 3.10 or newer.

```bash
# 1. Install the packages
python -m venv .venv
pip install -r requirements.txt

# 2. Test with one month first (about a minute)
python python/01_download.py --start 2024-01 --end 2024-01

# 3. Download everything, 2019-01 to 2026-11 (30-60 minutes; safe to re-run)
python python/01_download.py
```

4. **Manual downloads:** gas price history from the AEMO DWGM and STTM pages into `data/raw/gas_dwgm/` and `data/raw/gas_sttm/`, and AEMO's Generating Unit Expected Closure Year workbook into `data/raw/aemo_generation/`.
5. **Run the notebooks in order**, 01 to 04, in JupyterLab. Notebook 01 builds `data/energy.duckdb` and `data/processed/`; notebooks 03 and 04 write the Power BI extracts to `data/powerbi/`. Chronos-2 takes about 27 minutes on a laptop CPU.
6. **Open the dashboard** `powerbi/AGL-Energy_Dashboard.pbip` in Power BI Desktop. To refresh on another machine, point each table's source in Power Query to your copy of `data/powerbi/`.

The raw and processed data (about 900 MB) is not stored in the repository.

---

## Limitations

- **Positions are hypothetical.** AGL's real load, hedge book and plant costs are confidential; the retail share and running costs are estimates.
- **Chronos-2 may have seen 2025.** It was released in October 2025, so its validation scores could be flattering. The 2026 test is clean.
- **Plant running costs exclude fixed and capital costs**, so the NSW and VIC cost to serve is a lower bound.
- **Dollar values of forecast accuracy show scale only**; they assume a flat share of regional demand.
- **The modelled load is grid demand scaled down**, which is flatter than household load. This explains most of the gap to the AER's benchmark in VIC and SA.
- **No environmental certificate costs** are included.

---

## Skills demonstrated

- Time-series forecasting: feature engineering, GAM, SARIMAX, LEAR, LightGBM quantile regression, foundation models
- Forecast evaluation: rolling refits, Optuna tuning, conformal intervals, Diebold-Mariano tests
- Risk modelling: GARCH, extreme value theory, block-bootstrap Monte Carlo, VaR and CVaR
- Energy markets: NEM pricing, the merit order, shape premium, swaps and caps, hedge frontier, stress testing
- Data engineering: AEMO data download and cleaning, DuckDB, star schema
- Communication: Power BI dashboard, business-first write-up

---

## Sources

- AEMO, NEM data: price and demand, MMSDM, rooftop PV, DWGM, STTM
- Open-Meteo historical weather API
- AER (2025). *Assessing the performance of the wholesale cost model.*
- ACIL Allen (2025, 2026). *Default market offer: wholesale energy and environmental cost estimates.*
- Diebold, F. X. & Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics*, 13(3).
- Lago, J., Marcjasz, G., De Schutter, B. & Weron, R. (2021). Forecasting day-ahead electricity prices. *Applied Energy*, 293.
- Rockafellar, R. T. & Uryasev, S. (2000). Optimization of conditional value-at-risk. *Journal of Risk*, 2(3).

The full reference lists are at the end of notebooks 03 and 04.

---

*All AGL positions, volumes and contracts are hypothetical. Market data is public.*

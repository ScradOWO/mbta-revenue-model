# MBTA Revenue Forecasting & Fare Optimization Model

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-FF4B4B.svg)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.3+-orange.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## Overview

A predictive analytics model and interactive dashboard to estimate MBTA ridership (accounting for fare evasion at ungated stations), forecast revenue loss, and simulate optimization scenarios.

### Key Findings

| Metric | Value |
|--------|-------|
| Estimated Annual Revenue Loss | $20.4 million |
| Highest Evasion Rate | Green-B (20.1%) |
| Potential Recovery (Gate All) | $13.7 million |
| University Peak Evasion | Up to 35% |

---

## Quick Start

### Run the Interactive Dashboard

```bash
# Clone the repo
git clone https://github.com/ScradOwO/mbta-revenue-model.git
cd mbta-revenue-model

# Install dependencies
pip install -r requirements.txt

# Launch dashboard
streamlit run app.py
```

Then open **http://localhost:8501** in your browser.

### Use the Python API

```python
from src.revenue_model import MBTARevenueModel

model = MBTARevenueModel()

# Get current revenue loss
loss = model.calculate_daily_revenue_loss()
print(f"Annual Loss: ${loss['annual_loss_estimate']/1e6:.1f}M")

# Run scenarios
gate_all = model.run_scenario("gate_all")
print(f"Recovery from gating: ${gate_all['annual_improvement']/1e6:.1f}M")
```

---

## Dashboard Pages

| Page | Description |
|------|-------------|
| Overview | Key metrics, evasion rates by line, problem statement |
| Line Analysis | Deep dive into each transit line |
| Station Deep Dive | Filter and explore individual stations |
| Scenario Simulator | Interactive "what-if" modeling with adjustable parameters |
| Historical Trends | 25-year financial data (2000-2025) and deficit projections |
| University Corridor | Focus on Heath St to Northeastern high-evasion area |
| ML Models | Train and evaluate predictive models |

---

## Machine Learning Models

This project includes three trained ML models:

### 1. Ridership Forecaster
- **Algorithm:** Gradient Boosting Regressor
- **R2 Score:** 0.978
- **MAPE:** 9.0%
- **Features:** Temporal (day/month/quarter), cyclical encoding, lag features (1, 7, 14, 28 days), rolling statistics

### 2. Evasion Predictor
- **Algorithm:** Gradient Boosting Regressor
- **R2 Score:** 0.930
- **MAE:** 2.2%
- **Top Features:** Station type (65%), University proximity (26%), Hour of day (5%)

### 3. Revenue Optimizer
- **Method:** Grid Search Optimization
- **Parameters:** Fare ($2.00-$3.50) x Enforcement (0-100%)
- **Objective:** Maximize net revenue accounting for elasticity and enforcement costs

```python
from src.ml_models import train_all_models

# Train all models
models = train_all_models(ridership_df, stations_df)

# Get predictions
evasion = models['evasion_predictor'].predict(
    station_type='ungated',
    near_university=True,
    line='Green-E',
    hour=9,
    day_of_week=1
)
print(f"Predicted evasion: {evasion:.1%}")
```

---

## Data

### Historical Financial Data (2000-2025)
- 26 years of MBTA budget, fare revenue, and ridership data
- Sources: National Transit Database, MBTA Budget Reports, Massachusetts Taxpayers Foundation

### Daily Ridership Data (2015-2025)
- 10 years of synthetic daily ridership by line
- Incorporates COVID impact, seasonal patterns, university calendar

### Station-Level Data (2015-2025)
- 10 years of gated entry data by station
- Includes evasion differential between gated and ungated stations

---

## Project Structure

```
mbta-revenue-model/
├── app.py                    # Streamlit Dashboard
├── README.md
├── requirements.txt
├── notebooks/
│   └── analysis.ipynb        # Jupyter notebook version
├── src/
│   ├── station_metadata.py   # 100+ station definitions
│   ├── revenue_model.py      # Core forecasting engine
│   ├── data_loader.py        # Data generation and loading
│   ├── ml_models.py          # ML model implementations
│   └── visualizations.py     # Static chart generation
├── data/
│   ├── ridership_daily.csv   # 10 years daily ridership
│   ├── gated_entries_daily.csv
│   └── financial_history.csv # 26 years financial data
└── outputs/figures/          # Publication-quality charts
```

---

## Fare Structure (2024)

| Fare Type | Price |
|-----------|-------|
| Subway (Single) | $2.40 |
| Bus (Single) | $1.70 |
| Monthly LinkPass | $90.00 |
| Weekly LinkPass | $22.50 |
| Reduced Subway | $1.10 |
| Reduced Bus | $0.85 |
| Student Monthly | $30.00 |

---

## Technical Notes

- All visualizations use official MBTA line colors
- Financial projections assume 7% expense growth, 5.6% revenue growth
- Evasion estimates based on differential analysis of gated vs ungated stations
- Price elasticity default: -0.30 (30% ridership drop per 100% fare increase)

---

## References

- [MBTA Performance Metrics](https://www.mbta.com/performance-metrics)
- [MBTA Budget Reports](https://www.mbta.com/financials/mbta-budget)
- [TransitMatters Dashboard](https://dashboard.transitmatters.org/)
- [Massachusetts Taxpayers Foundation - The End of Its Line](https://www.masstaxpayers.org)

---

## Author

**Atharva Keskar**  
MS in Artificial Intelligence, Northeastern University  
[GitHub](https://github.com/ScradOwO) | [LinkedIn](https://linkedin.com/in/ahkeskar)

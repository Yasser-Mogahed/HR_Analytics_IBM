# HR Analytics — Retention Optimizer (IBM attrition data)

BUA 305 Prescriptive Analytics · Yasser Mogahed

From **who leaves** to **what we should do about it**: a calibrated attrition model feeds a budget-constrained MILP (PuLP + CBC) that picks one retention action per employee to maximise net value, then stress-tests the plan (budget sweep, tornado, Monte Carlo, policy scenarios, fairness audit).

**Data:** 1,470 employees, 237 leavers (16.1%). **Model:** calibrated logistic regression (ROC-AUC 0.842, PR-AUC 0.649). **Base case:** $150K budget, 50% replacement cost, 50% effectiveness → net ≈ $417K, ROI 2.78x, 73 people funded.

## Run the app

```bash
pip install -r requirements.txt
streamlit run streamlit_app/app.py
```

The app reads precomputed files from `outputs/`. To regenerate them from the notebook (needs `nbformat`, `nbclient`, `ipykernel`):

```bash
python scripts/build_app_data.py
```

## App map

| Section | Page | Purpose |
|---|---|---|
| Start | Home | The story, headline KPIs, strategy race |
| Understand | Data Trust · Who Leaves | Quality checks; filterable attrition drivers |
| Predict | Risk Engine · Risk Simulator | Model leaderboard, calibration, drivers; score any profile live |
| Decide | Optimizer Lab · Scenarios · Fairness & Equity | Live MILP, sensitivity/Monte Carlo, equity audit and trade-offs |
| Act | Employee Lookup · Action Plan | Per-employee verdicts; rollout plan and downloads |

The sidebar "Control room" (budget, replacement cost, effectiveness, cost multiplier) re-solves the optimizer on every decision page.

## Repo layout

`Notebook/` analysis · `scripts/` output builder · `outputs/` generated results · `streamlit_app/` app (`views/`, `ui/`, `utils/`, `assets/`)

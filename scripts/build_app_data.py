"""Regenerates the files in outputs/ that the Streamlit app reads, WITHOUT modifying the notebook.

It loads Notebook/HR_Prescriptive_Analytics.ipynb, adds two helper cells in memory only (the action menu if the
notebook does not define it, and the export step), runs it, and writes the CSV/JSON files. The .ipynb on disk is never saved.
Needs: pip install nbformat nbclient ipykernel xgboost lightgbm seaborn   (plus requirements.txt)
Run from the repo root:  python scripts/build_app_data.py
"""
import hashlib, nbformat
from pathlib import Path
from nbclient import NotebookClient

NB = Path(__file__).resolve().parents[1] / "Notebook" / "HR_Prescriptive_Analytics.ipynb"

ACTIONS_CELL = '''pct = ASSUMPTIONS["salary_raise_pct"]; FC = ASSUMPTIONS["action_flat_cost"]
raise_name = f"Salary raise (+{pct:.0%})"
ACTIONS = {
    "Overtime relief": dict(apply=lambda d: d.assign(OverTime="No"), eligible=lambda d: (d.OverTime == "Yes").values, base_cost=lambda d: np.full(len(d), float(FC["Overtime relief"]))),
    raise_name: dict(apply=lambda d: d.assign(MonthlyIncome=d.MonthlyIncome * (1 + pct)), eligible=lambda d: np.ones(len(d), bool), base_cost=lambda d: 12 * pct * d.MonthlyIncome.values),
    "Training (+2 sessions)": dict(apply=lambda d: d.assign(TrainingTimesLastYear=np.minimum(d.TrainingTimesLastYear + 2, 6)), eligible=lambda d: (d.TrainingTimesLastYear < 6).values, base_cost=lambda d: np.full(len(d), float(FC["Training (+2 sessions)"]))),
    "Stock option (+1 level)": dict(apply=lambda d: d.assign(StockOptionLevel=np.minimum(d.StockOptionLevel + 1, 3)), eligible=lambda d: (d.StockOptionLevel < 3).values, base_cost=lambda d: np.full(len(d), float(FC["Stock option (+1 level)"]))),
    "Flexible work (+1 WLB)": dict(apply=lambda d: d.assign(WorkLifeBalance=np.minimum(d.WorkLifeBalance + 1, 4)), eligible=lambda d: (d.WorkLifeBalance < 4).values, base_cost=lambda d: np.full(len(d), float(FC["Flexible work (+1 WLB)"]))),
}'''

EXPORT_CELL = '''import joblib
scored = df.copy()
if "risk" not in scored: scored["risk"] = risk
scored["risk_segment"] = pd.cut(scored.risk, [-0.001, .10, .25, .50, 1.001], labels=["Low (<10%)", "Moderate (10-25%)", "High (25-50%)", "Very high (>50%)"]).astype(str)
for k, a in enumerate(AN):
    scored[f"risk_drop__{a}"] = D[:, k]; scored[f"net_gain__{a}"] = np.where(E[:, k], ECO["G"][:, k], np.nan); scored[f"cost__{a}"] = ECO["C"][:, k]
scored["recommended_action"] = ""; scored.loc[plan_df._i.values, "recommended_action"] = plan_df.action.values
scored.to_csv(OUT_DIR / "employees_scored.csv", index=False)
plan_df.drop(columns="_i").to_csv(OUT_DIR / "retention_plan.csv", index=False)
strategies.to_csv(OUT_DIR / "strategy_comparison.csv"); sweep.to_csv(OUT_DIR / "budget_sweep.csv"); tornado.to_csv(OUT_DIR / "sensitivity_tornado.csv", index=False)
grid.to_csv(OUT_DIR / "scenario_budget_x_effectiveness.csv"); pol.to_csv(OUT_DIR / "policy_scenarios.csv"); robust.to_csv(OUT_DIR / "robustness.csv"); mc_table.to_csv(OUT_DIR / "monte_carlo.csv")
cv_table.to_csv(OUT_DIR / "model_comparison.csv")
kb = kpis(plan_opt, ECO, BUDGET)
with open(OUT_DIR / "assumptions.json", "w") as f: json.dump(ASSUMPTIONS, f, indent=2)
with open(OUT_DIR / "kpis.json", "w") as f: json.dump({k: float(v) for k, v in kb.items()}, f, indent=2)
try:
    joblib.dump({"model": make_final().fit(X_all, y), "features": list(X_all.columns), "model_name": chosen, "calibration": CAL_METHOD}, OUT_DIR / "attrition_model.joblib")
except Exception as e: print("model not saved:", e)'''

def main():
    before = hashlib.md5(NB.read_bytes()).hexdigest()
    nb = nbformat.read(NB, as_version=4)
    src = ["".join(c.source) for c in nb.cells]
    if not any("ACTIONS = {" in s or "ACTIONS={" in s for s in src):
        i = next(i for i, s in enumerate(src) if "AN = list(ACTIONS)" in s)
        nb.cells.insert(i, nbformat.v4.new_code_cell(ACTIONS_CELL))
    nb.cells.append(nbformat.v4.new_code_cell(EXPORT_CELL))
    NotebookClient(nb, timeout=900, resources={"metadata": {"path": str(NB.parent)}}).execute()
    assert hashlib.md5(NB.read_bytes()).hexdigest() == before, "notebook file must stay untouched"
    print("Done. outputs/ refreshed; the notebook file was not modified.")

if __name__ == "__main__":
    main()

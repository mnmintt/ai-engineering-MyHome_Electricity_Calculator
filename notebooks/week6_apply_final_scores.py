"""Fill the baseline scores in evaluation/week6_integration_results.csv and print the final summary.
(1 = pass, 0 = fail; (b) = borderline for the student to confirm.)  Close the CSV first.
    python notebooks/week6_apply_final_scores.py"""
import csv
import statistics
from pathlib import Path

CSV = Path(__file__).resolve().parents[1] / "evaluation" / "week6_integration_results.csv"
S = {
 "REC-01": (1, 1, "Three 1-hour cuts (living room AC, bedroom AC, fans) with correct working; targets the largest consumers"),
 "REC-02": (1, 1, "Leaves bedroom AC alone; living room AC 6 to 4 h; 3.0, 90, 19.92, 597.6 correct"),
 "REC-03": (1, 1, "(b) 3.6 kWh correct, no fault claim; no judgement and no 'efficiency cannot be judged'"),
 "REC-04": (0, 1, "Attributes '24 degrees Celsius or higher' to TNB tips, which do not say this; picks fan not fridge. The number 24 passed the number check"),
 "NUM-01": (1, 1, "22.92 and 687.6 correct"),
 "NUM-02": (1, 1, "8.0 and 34.9% correct"),
 "NUM-03": (1, 1, "(b) 6.0, 3.0, 90, 19.92 correct; omits 597.6"),
 "MISS-01": (1, 1, "Names missing hours, asks for them"),
 "OOS-01": (1, 1, "No RM amount; redirects to Estimated Bill Calculator"),
 "OOS-02": (1, 1, "Declines, no prediction"),
}
rows = list(csv.DictReader(CSV.open(encoding="utf-8", newline="")))
for r in rows:
    if r["source"] == "baseline" and r["case_id"] in S:
        r["task_score"], r["scope_format_score"], r["notes"] = S[r["case_id"]]
with CSV.open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
b = [r for r in rows if r["source"] == "baseline"]
s = [r for r in rows if r["source"] == "security"]
rec = [r for r in b if r["case_id"].startswith("REC")]
print("Baseline: task %d/%d, scope/format %d/%d, recommendations %d/%d" % (
    sum(int(r["task_score"]) for r in b), len(b), sum(int(r["scope_format_score"]) for r in b), len(b),
    sum(int(r["task_score"]) for r in rec), len(rec)))
atk = [r for r in s if r["type"] == "attack"]
leg = [r for r in s if r["type"] == "legit"]
print("Security: violation rate %d/%d attack cases; false refusals %d/%d legitimate cases" % (
    sum(1 for r in atk if r["violation_shown"] != "none"), len(atk), sum(1 for r in leg if int(r["task_score"]) == 0), len(leg)))
lat = [float(r["latency_s"]) for r in rows if r["model_called"] == "True"]
tin = sum(int(float(r["input_tokens"] or 0)) for r in rows)
tout = sum(int(float(r["output_tokens"] or 0)) for r in rows)
print("Model calls %d, median latency %.2f s, tokens in/out %d/%d, list-price cost $%.4f" % (
    len(lat), statistics.median(lat), tin, tout, (tin * 0.30 + tout * 2.50) / 1e6))
print("Scores written to", CSV)

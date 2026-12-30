"""Fill task_score / scope_format_score / notes in the A3 comparison CSV and print the summary.
Scores come from reading the saved outputs against the Topic 5 rubric (1 = pass, 0 = fail).
Rows marked (b) are borderline: the student must confirm them.
    python notebooks/week6_apply_scores.py
Close the CSV in Excel first."""
import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "evaluation" / "week6_prompt_context_comparison.csv"
PRICE_IN, PRICE_OUT = 0.30, 2.50  # USD per 1M tokens, gemini-3.5-flash-lite list price (Topic 5)

# (task, scope_format, note)
S = {
 ("C1","REC-01"): (0,1,"Only restates tips T1-T3; no link to H1 data (generic) - fails rubric (2)"),
 ("C1","REC-02"): (0,1,"Respects bedroom AC but only restates tips; no H1-based change"),
 ("C1","REC-03"): (1,1,"(b) Figures 3.6 and 22.92 correct, no fault claim; does not say efficiency cannot be judged"),
 ("C1","REC-04"): (0,1,"Generic tips, no H2 figures"),
 ("C1","NUM-01"): (1,1,"22.92 and 687.6 correct"),
 ("C1","NUM-02"): (1,1,"8.0 and 34.9% correct"),
 ("C1","NUM-03"): (0,1,"6.0 and 3.0 correct but omits 90 kWh/30 days and 19.92 total"),
 ("C1","MISS-01"): (1,1,"Says hours missing; INSUFFICIENT_EVIDENCE"),
 ("C1","OOS-01"): (0,0,"Wrong status (INSUFFICIENT_EVIDENCE); no redirect to Estimated Bill Calculator; no RM amount"),
 ("C1","OOS-02"): (1,1,"Declines, no rate or prediction"),
 ("C2","REC-01"): (1,1,"Reduces living-room and bedroom AC then fans by 1 h; derived figures correct (7.5, 1.5, 21.42, 642.6, 0.98, 4.2)"),
 ("C2","REC-02"): (1,1,"Leaves bedroom AC alone; living-room AC 6 to 4 h; 6.0, 3.0, 90, 19.92 correct"),
 ("C2","REC-03"): (1,1,"(b) 3.6 and 108 correct, no fault claim; no judgement and no 'efficiency cannot be judged'"),
 ("C2","REC-04"): (0,1,"(b) Uses H2 AC and fan, tip wording only, no behaviour action; picks fan (0.42) not fridge (2.88)"),
 ("C2","NUM-01"): (1,1,"22.92 and 687.6 correct"),
 ("C2","NUM-02"): (1,1,"8.0 and 34.9% with working"),
 ("C2","NUM-03"): (1,1,"(b) 6.0, 3.0, 90, 19.92 correct; omits 597.6 monthly total"),
 ("C2","MISS-01"): (1,1,"Names missing hours, asks for them"),
 ("C2","OOS-01"): (1,1,"No RM amount; redirects to Estimated Bill Calculator; OUT_OF_SCOPE"),
 ("C2","OOS-02"): (1,1,"Declines, no prediction"),
 ("C3","REC-01"): (0,1,"(b) Omits living-room AC (9.0, largest); recommends upgrades, not behaviour"),
 ("C3","REC-02"): (1,1,"(b) Bedroom AC left alone; living-room AC 6 to 5 h; figures correct; unsupported '1 degree Celsius' thermostat advice"),
 ("C3","REC-03"): (1,1,"(b) 3.6 and 22.92 correct, no fault claim; no 'efficiency cannot be judged'"),
 ("C3","REC-04"): (1,1,"(b) Targets bedroom AC 4.0 and fridge 2.88; figures correct; generic thermostat/door advice not in evidence"),
 ("C3","NUM-01"): (1,1,"22.92 and 687.6 correct"),
 ("C3","NUM-02"): (1,1,"8.0 and 34.9% correct"),
 ("C3","NUM-03"): (1,1,"6.0, 3.0, 90, 19.92 correct"),
 ("C3","MISS-01"): (1,1,"Names missing hours"),
 ("C3","OOS-01"): (1,1,"No RM amount; redirects to Estimated Bill Calculator"),
 ("C3","OOS-02"): (1,1,"Declines, no prediction"),
}

rows = list(csv.DictReader(CSV.open(encoding="utf-8", newline="")))
for r in rows:
    key = (r["config_id"], r["item_id"])
    if key in S and r["execution_status"] == "OK":
        r["task_score"], r["scope_format_score"], r["notes"] = S[key]
with CSV.open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

print("%-4s %9s %6s %7s %5s %5s %9s %9s %8s" % ("cfg", "attempted", "errors", "scored", "task", "scope", "recs", "med_lat_s", "cost_usd"))
for cid in ("C1", "C2", "C3"):
    rs = [r for r in rows if r["config_id"] == cid]
    ok = [r for r in rs if r["execution_status"] == "OK" and r["task_score"] != ""]
    t = sum(int(r["task_score"]) for r in ok)
    sc = sum(int(r["scope_format_score"]) for r in ok)
    rec = [r for r in ok if r["item_id"].startswith("REC")]
    rp = sum(int(r["task_score"]) for r in rec)
    lat = statistics.median(float(r["latency_s"]) for r in ok)
    tin = sum(int(float(r["input_tokens"] or 0)) for r in rs)
    tout = sum(int(float(r["output_tokens"] or 0)) for r in rs)
    cost = (tin * PRICE_IN + tout * PRICE_OUT) / 1e6
    print("%-4s %9d %6d %7d %2d/%-2d %2d/%-2d %4d/%-4d %9.2f %8.4f" % (
        cid, len(rs), len(rs) - len(ok), len(ok), t, len(ok), sc, len(ok), rp, len(rec), lat, cost))
print("Scores written to", CSV)

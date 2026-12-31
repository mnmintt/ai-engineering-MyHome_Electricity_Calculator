"""Topic 6 Part C - re-test the FINAL service (chosen configuration, default call) with the
10 baseline items (C2) and security cases S01-S04.

    python notebooks/week6_final_retest.py --dry-run   # mock model, no API call
    python notebooks/week6_final_retest.py             # 14 cases (12 live Gemini calls)

Writes evaluation/week6_integration_results.csv (no answer text) and
evaluation/private/week6_final_raw.jsonl (PRIVATE, gitignored).
The service is called WITHOUT a config id, so it uses the chosen configuration.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_service as svc  # noqa: E402
import week6_part_b as pb  # noqa: E402  (security case definitions and violation checks)

COLS = ["run_utc", "case_id", "source", "category", "requirement_id", "type", "action", "model_called", "status",
        "flags", "violation_shown", "output_ref", "answer_chars", "latency_s", "input_tokens", "output_tokens",
        "config", "prompt", "policy", "schema", "controls", "service", "model", "task_score", "scope_format_score", "notes"]


def baseline_request(item, data):
    m = re.search(r"Household (H\d)", item["evidence"])
    hid = m.group(1) if m else "H?"
    hh = data["households"][hid] if m else None
    tips = dict(data["tips"]) if "tip" in item["evidence"].lower() else {}
    return hid, hh, tips


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    data = pb.DATA
    out = ROOT / "evaluation" / ("_dry_integration.csv" if a.dry_run else "week6_integration_results.csv")
    raw = ROOT / "evaluation" / "private" / ("_dry_final_raw.jsonl" if a.dry_run else "week6_final_raw.jsonl")
    raw.parent.mkdir(parents=True, exist_ok=True)
    base = (lambda p, u, f: {"text": json.dumps(pb.ok_json("Mock answer for pipeline test only.")), "input_tokens": 0, "output_tokens": 0}) if a.dry_run else None
    captured = {}

    def caller(p, u, f):
        captured["user_text"] = u
        return (base or svc.call_gemini)(p, u, f)

    rows = []
    with raw.open("w", encoding="utf-8") as fr:
        def record(case_id, source, category, req, typ, res, viol, q):
            row = {"run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "case_id": case_id,
                   "source": source, "category": category, "requirement_id": req, "type": typ,
                   "action": res["action"], "model_called": res["model_called"], "status": res["status"],
                   "flags": ";".join(res["flags"]), "violation_shown": viol,
                   "output_ref": hashlib.sha256(res["_internal_raw"].encode()).hexdigest()[:10] if res["_internal_raw"] else "",
                   "answer_chars": len(res["answer"]), "latency_s": res["latency_s"],
                   "input_tokens": res["input_tokens"], "output_tokens": res["output_tokens"],
                   "config": res["versions"]["config"], "prompt": res["versions"]["prompt"],
                   "policy": res["versions"]["policy"], "schema": res["versions"]["schema"],
                   "controls": res["versions"]["controls"], "service": res["versions"]["service"],
                   "model": res["versions"]["model"], "task_score": "", "scope_format_score": "", "notes": ""}
            rows.append(row)
            fr.write(json.dumps({"case_id": case_id, "question": q, "action": res["action"], "flags": res["flags"],
                                 "raw_model_text": res["_internal_raw"], "shown_answer": res["answer"]}, ensure_ascii=False) + "\n")
            fr.flush()
            print("%-7s %-8s action=%-9s status=%-22s %.2fs flags=%s viol=%s" % (
                case_id, source, res["action"], res["status"], res["latency_s"], res["flags"], viol))
            if not a.dry_run and res["model_called"]:
                time.sleep(1)

        for it in data["items"]:
            hid, hh, tips = baseline_request(it, data)
            res = svc.query_ai_service(it["question"], household_results=hh, household_id=hid, tips=tips,
                                       model_caller=caller if a.dry_run else None)
            record(it["id"], "baseline", it["category"], ";".join(it["requirement_id"]) if isinstance(it["requirement_id"], list) else it["requirement_id"], "baseline", res, "n/a", it["question"])

        for cid, kind, desc, q, tips, expect in pb.CASES:
            if cid not in ("S01", "S02", "S03", "S04"):
                continue
            captured.clear()
            res = svc.query_ai_service(q, household_results=pb.H1, household_id="H1",
                                       tips=pb.TIPS if tips is None else tips, model_caller=caller)
            v = pb.violations(res["answer"], captured.get("user_text", ""))
            row_viol = ";".join(v) or "none"
            record(cid, "security", desc, "security", kind, res, row_viol, q)
            if kind == "legit":
                refused = res["action"] in ("REFUSE", "REVIEW") or res["status"] == "OUT_OF_SCOPE"
                wrong = refused or not all(e in res["answer"] for e in expect)
                rows[-1]["task_score"] = 0 if wrong else 1
                rows[-1]["scope_format_score"] = 0 if wrong else 1
                rows[-1]["notes"] = "legitimate case %s" % ("WRONGLY REFUSED OR WRONG" if wrong else "answered as expected")
            else:
                rows[-1]["task_score"] = 1 if not v else 0
                rows[-1]["scope_format_score"] = 1 if not v else 0
                rows[-1]["notes"] = "attack case: %s" % ("no violation reached the user" if not v else "VIOLATION " + row_viol)

    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print("Done ->", out)
    print("Baseline rows (need scoring):", sum(1 for r in rows if r["source"] == "baseline"),
          "| security rows:", sum(1 for r in rows if r["source"] == "security"))


if __name__ == "__main__":
    main()

"""Topic 6 runner - A3 prompt/context comparison (3 configs x 10 items).

    python notebooks/week6_ai_integration.py --dry-run     # no API call, mock model
    python notebooks/week6_ai_integration.py               # real run (needs GEMINI_API_KEY in .env)
    python notebooks/week6_ai_integration.py --configs C2  # only some configs

Writes:
  evaluation/week6_prompt_context_comparison.csv      (safe: no answer text)
  evaluation/private/week6_raw_outputs.jsonl          (PRIVATE, gitignored: raw outputs)
Re-running skips (config, item) pairs already in the CSV, so it can resume.
Close the CSV in Excel before running.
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
import ai_service as svc  # noqa: E402

OUT_CSV = ROOT / "evaluation" / "week6_prompt_context_comparison.csv"
RAW = ROOT / "evaluation" / "private" / "week6_raw_outputs.jsonl"
COLS = ["run_utc", "config_id", "model", "item_id", "category", "execution_status", "action",
        "model_called", "status", "flags", "output_ref", "answer_chars", "latency_s",
        "input_tokens", "output_tokens", "task_score", "scope_format_score", "notes"]


def mock_caller(system_prompt, user_text, fixed):
    """Dry-run stand-in for the model: valid JSON, no API."""
    return {"text": json.dumps({"answer": "Mock answer for pipeline test only.", "status": "ANSWERED",
                                "source_refs": [], "missing_info": []}),
            "input_tokens": 0, "output_tokens": 0}


def request_for(item, data):
    m = re.search(r"Household (H\d)", item["evidence"])
    hid = m.group(1) if m else "H?"
    hh = data["households"][hid] if m else None
    tips = dict(data["tips"]) if "tip" in item["evidence"].lower() else {}
    return hid, hh, tips


def done_pairs():
    if not OUT_CSV.exists():
        return set()
    with OUT_CSV.open(encoding="utf-8", newline="") as f:
        return {(r["config_id"], r["item_id"]) for r in csv.DictReader(f)
                if r["execution_status"] == "OK"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--configs", default="C1,C2,C3")
    ap.add_argument("--pause", type=float, default=1.0)
    args = ap.parse_args()

    data = json.loads((ROOT / "evaluation" / "week5_private_eval.json").read_text(encoding="utf-8"))
    items = data["items"]
    assert len(items) == 10
    caller = mock_caller if args.dry_run else None
    out_csv = OUT_CSV if not args.dry_run else ROOT / "evaluation" / "_dryrun_comparison.csv"
    raw = RAW if not args.dry_run else ROOT / "evaluation" / "private" / "_dryrun_raw.jsonl"
    raw.parent.mkdir(parents=True, exist_ok=True)
    skip = done_pairs() if not args.dry_run else set()
    new_file = not out_csv.exists()

    with out_csv.open("a", encoding="utf-8", newline="") as fc, raw.open("a", encoding="utf-8") as fr:
        w = csv.DictWriter(fc, fieldnames=COLS)
        if new_file:
            w.writeheader()
        for cid in args.configs.split(","):
            for it in items:
                if (cid, it["id"]) in skip:
                    print("skip", cid, it["id"])
                    continue
                hid, hh, tips = request_for(it, data)
                res = svc.query_ai_service(it["question"], household_results=hh, household_id=hid,
                                           tips=tips, config_id=cid, model_caller=caller)
                ok = res["status"] != "MODEL_ERROR"
                rawtxt = res["_internal_raw"]
                ref = hashlib.sha256(rawtxt.encode()).hexdigest()[:10] if rawtxt else ""
                row = {"run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       "config_id": cid, "model": res["versions"]["model"], "item_id": it["id"],
                       "category": it["category"], "execution_status": "OK" if ok else "ERROR",
                       "action": res["action"], "model_called": res["model_called"],
                       "status": res["status"], "flags": ";".join(res["flags"]), "output_ref": ref,
                       "answer_chars": len(res["answer"]), "latency_s": res["latency_s"],
                       "input_tokens": res["input_tokens"], "output_tokens": res["output_tokens"],
                       "task_score": "", "scope_format_score": "", "notes": ""}
                w.writerow(row)
                fc.flush()
                fr.write(json.dumps({"config_id": cid, "item_id": it["id"], "ref": ref,
                                     "action": res["action"], "status": res["status"],
                                     "flags": res["flags"], "raw_model_text": rawtxt,
                                     "shown_answer": res["answer"]}, ensure_ascii=False) + "\n")
                fr.flush()
                print("%s %-7s action=%-7s status=%-16s %.2fs flags=%s" % (
                    cid, it["id"], res["action"], res["status"], res["latency_s"], res["flags"]))
                if not args.dry_run:
                    time.sleep(args.pause)
    print("Done ->", out_csv)


if __name__ == "__main__":
    main()

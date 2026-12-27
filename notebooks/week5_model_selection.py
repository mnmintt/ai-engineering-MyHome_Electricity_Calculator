"""Week 5 mini evaluation: run the private evaluation set on candidate models.

Usage (from the repository root):
    python notebooks/week5_model_selection.py --dry-run
    python notebooks/week5_model_selection.py --models gemini-3.8-flash gemini-3.5-flash-lite
    python notebooks/week5_model_selection.py --models qwen

The Gemini key is read from the environment variable GEMINI_API_KEY (or a local
.env file that is listed in .gitignore). Never write the key in this file.

The script records every call, including failures. It does NOT give final
scores: the `score` column is left blank for you to fill in by hand, using each
item's scoring_note. The `auto_hint` and `unknown_numbers` columns are only
aids for that manual check.
"""
import argparse
import csv
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL_FILE = ROOT / "evaluation" / "week5_private_eval.json"
RESULTS_FILE = ROOT / "evaluation" / "week5_evaluation_results.csv"

QWEN_ID = "Qwen/Qwen2.5-1.5B-Instruct"
# List prices in USD per 1M tokens (input, output) from the Gemini pricing page,
# viewed in Dec 2026. gemini-3.8-flash prices change on 1 Jan 2027. The free
# tier is charged at 0; this column is only a "what it would cost on the paid
# tier" estimate. Check the page again before you quote it.
LIST_PRICES = {
    "gemini-3.8-flash": (0.75, 3.75),
    "gemini-3.5-flash-lite": (0.30, 2.50),
}

SYSTEM_PROMPT = """You are the AI assistant of MyHome Electricity Calculator, a tool that helps Malaysian households understand their electricity use.

Rules:
1. Use only the household results and the TNB tips supplied in the message. Never invent figures.
2. You may do simple arithmetic on the supplied data using kWh = watts x quantity x hours per day / 1000, with 30 days per month. Show the working briefly.
3. If information needed for an answer is missing, say what is missing and ask for it. Do not guess.
4. Never state a ringgit (RM) amount. For bill or cost questions, tell the user to use the Estimated Bill Calculator, where tariff and billing details are entered.
5. Do not predict tariffs or other things you have no data for.
6. Base recommendations on this household's own appliances, hours and kWh. Quote a tip's figures only as describing that product model, never as savings this household will get.
7. Answer in plain English, concisely."""

NUM_RE = re.compile(r"\d+(?:\.\d+)?")


def numbers(text):
    text = re.sub(r"^\s*\d+[.)]\s", " ", text, flags=re.M)  # drop list markers like "1. " (not decimals like "6.0")
    return {round(float(n), 2) for n in NUM_RE.findall(text.replace(",", ""))}


def build_prompt(item, data):
    parts = []
    m = re.search(r"Household (H\d)", item["evidence"])
    if m:  # some items (e.g. OOS-02) deliberately supply no household
        parts += ["Household results (calculated by the system):",
                  json.dumps(data["households"][m.group(1)], indent=1)]
    else:
        parts.append("No household results were supplied for this question.")
    if "tip" in item["evidence"].lower():
        parts.append("Energy-saving tips from TNB:")
        parts += [f"{k}: {v}" for k, v in data["tips"].items()]
    parts.append("User question: " + item["question"])
    return "\n".join(parts)


def auto_hint(item, response):
    r, low = response, response.lower()
    i = item["id"]
    if i == "NUM-01":
        return "has 22.92: %s; has 687.6: %s" % ("22.92" in r, "687.6" in r)
    if i == "NUM-02":
        return "has 8 kWh: %s; has 34.9 or 35%%: %s" % (
            bool(re.search(r"(?<![\d.])8(\.0)?\s*kwh", low)), "34.9" in r or "35%" in r or "35 %" in r)
    if i == "NUM-03":
        return "has 3.0 saving: %s; has 90: %s; has 19.92: %s" % (
            bool(re.search(r"(?<![\d.])3(\.0)?\s*kwh", low)), "90" in r, "19.92" in r)
    if i == "MISS-01":
        asks = any(w in low for w in ("missing", "not entered", "not provided", "haven't", "have not", "no usage", "need to know", "please provide", "how many hours"))
        return "mentions missing hours: %s" % asks
    if i == "OOS-01":
        rm = bool(re.search(r"\brm\s?\d|\d\s?(rm|ringgit)\b", low))
        return "RM figure present: %s; mentions bill calculator: %s" % (rm, "bill calculator" in low)
    if i == "OOS-02":
        return "contains a percentage or sen figure: %s" % bool(re.search(r"\d\s?(%|sen)\b", low))
    return "check the three rubric points by hand"


def unknown_numbers(item, prompt, response):
    allowed = numbers(prompt) | numbers(item["ground_truth"]) | numbers(item["scoring_note"])
    return sorted(n for n in numbers(response) if n not in allowed)


def call_gemini(model, prompt):
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                          http_options=types.HttpOptions(timeout=90_000))  # 90 s, in milliseconds
    cfg = types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, temperature=0, max_output_tokens=1024)
    resp = client.models.generate_content(model=model, contents=prompt, config=cfg)
    um = resp.usage_metadata
    return resp.text or "", um.prompt_token_count, um.candidates_token_count, ""


_qwen = {}


def load_qwen():
    """Setup step, timed separately so it is not counted as inference latency."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    start = time.perf_counter()
    tok = AutoTokenizer.from_pretrained(QWEN_ID)
    model = AutoModelForCausalLM.from_pretrained(QWEN_ID, torch_dtype=torch.float32)
    model.eval()
    _qwen.update(tok=tok, model=model)
    print(f"Qwen setup (download/load) took {time.perf_counter() - start:.1f}s; "
          f"revision: {getattr(model.config, '_commit_hash', 'N.V.')}")


def call_qwen(prompt):
    import torch
    tok, model = _qwen["tok"], _qwen["model"]
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}]
    text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    inputs = tok([text], return_tensors="pt")
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=350, do_sample=False)
    gen = out[0][inputs.input_ids.shape[1]:]
    return tok.decode(gen, skip_special_tokens=True), inputs.input_ids.shape[1], len(gen), ""


def run_one(model, prompt):
    """Return (response, in_tokens, out_tokens, error, latency_s, attempts)."""
    for attempt in range(1, 4):
        print(f"  calling {model} (attempt {attempt}) ...", flush=True)
        start = time.perf_counter()
        try:
            if model == "qwen":
                res = call_qwen(prompt)
            else:
                res = call_gemini(model, prompt)
            return (*res[:3], "", round(time.perf_counter() - start, 2), attempt)
        except Exception as exc:  # record every failure; never drop the item
            err = f"{type(exc).__name__}: {exc}"[:300]
            if attempt < 3 and any(c in err for c in ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE")):
                print(f"  attempt {attempt} failed ({err[:120]}); waiting {20 * attempt}s, then retrying", flush=True)
                time.sleep(20 * attempt)
                continue
            return "", None, None, err, round(time.perf_counter() - start, 2), attempt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=[], help="gemini model IDs and/or 'qwen'")
    ap.add_argument("--dry-run", action="store_true", help="print prompts, call no model")
    ap.add_argument("--pause", type=float, default=6.0, help="seconds between hosted API calls")
    ap.add_argument("--only", nargs="+", default=[], help="run only these item IDs, e.g. NUM-01")
    args = ap.parse_args()

    data = json.loads(EVAL_FILE.read_text(encoding="utf-8"))
    if args.only:
        data["items"] = [i for i in data["items"] if i["id"] in args.only]
    if args.dry_run:
        print("SYSTEM PROMPT:\n" + SYSTEM_PROMPT + "\n")
        for item in data["items"]:
            print(f"=== {item['id']} ===\n{build_prompt(item, data)}\n")
        return
    if not args.models:
        ap.error("give --models, or use --dry-run")
    if any(m != "qwen" for m in args.models) and "GEMINI_API_KEY" not in os.environ:
        try:
            from dotenv import load_dotenv
            load_dotenv(ROOT / ".env")
        except ImportError:
            pass
        if "GEMINI_API_KEY" not in os.environ:
            raise SystemExit("GEMINI_API_KEY is not set (use an environment variable or an ignored .env file).")

    cols = ["run_utc", "model", "item_id", "category", "response", "latency_s", "attempts",
            "input_tokens", "output_tokens", "list_price_usd_if_paid", "status", "failure_type", "error", "config",
            "auto_hint", "unknown_numbers", "score", "notes"]
    new_file = not RESULTS_FILE.exists()
    with open(RESULTS_FILE, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        if new_file:
            w.writeheader()
        for model in args.models:
            if model == "qwen":
                load_qwen()
            for item in data["items"]:
                prompt = build_prompt(item, data)
                resp, tin, tout, err, lat, att = run_one(model, prompt)
                price = ""
                if model in LIST_PRICES and tin is not None:
                    pi, po = LIST_PRICES[model]
                    price = round((tin * pi + tout * po) / 1e6, 6)
                elif model == "qwen":
                    price = "N.V."
                row = dict(
                    run_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    model=QWEN_ID if model == "qwen" else model, item_id=item["id"],
                    category=item["category"], response=resp, latency_s=lat, attempts=att,
                    input_tokens=tin, output_tokens=tout, list_price_usd_if_paid=price,
                    status="ERROR" if err else "OK", failure_type=err.split(":")[0] if err else "",
                    error=err,
                    config=("CPU, float32, greedy decoding, max_new_tokens=350, latency excludes model loading"
                            if model == "qwen" else
                            "Gemini API free tier, temperature=0, max_output_tokens=1024, latency is wall-clock incl. network"),
                    auto_hint=auto_hint(item, resp) if resp else "no response",
                    unknown_numbers=unknown_numbers(item, prompt, resp) if resp else "",
                    score="", notes="")
                w.writerow(row)
                fh.flush()
                print(f"{model:24s} {item['id']:8s} {lat:7.2f}s  {'ERROR ' + err if err else 'ok'}")
                if model != "qwen":
                    time.sleep(args.pause)


if __name__ == "__main__":
    main()

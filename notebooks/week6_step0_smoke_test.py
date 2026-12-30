"""Week 6, Step 0: prepare the workspace, reconnect the Topic 5 model, smoke test.

Run from the repository root:
    python notebooks/week6_step0_smoke_test.py --dry-run     (checks files only, no API call)
    python notebooks/week6_step0_smoke_test.py               (also makes ONE API call)

The Gemini key is read from the GEMINI_API_KEY environment variable or a local
.env file (listed in .gitignore). Never write the key in this file.
The smoke test uses a made-up input that is NOT one of the 10 evaluation items.
"""
import argparse
import json
import os
import time
from pathlib import Path

# ---- Step 0.4 project settings (evidence from Topics 4 and 5) -------------
MODE = "PROJECT"
ROUTE = "LLM"                      # hosted LLM API (Route A)
MODEL_ID = "gemini-3.5-flash-lite"
ACCESS_PATH = "Gemini API (Google AI Studio key), free tier; key in local .env"
MSDR_STATUS = "PROVISIONAL (docs/week5_model_selection_decision_record.md, v1.0)"
DATA_GATE = "Topic 4: GO WITH CONDITIONS"
APPROVED_SCOPE = "Synthetic households, kWh only, TNB tip excerpts. No real personal data. No RM amounts."
APPROVED = True

SMOKE_PROMPT = (
    "Household results (synthetic): one fan, 60 W, quantity 1, 5 hours per day, 0.3 kWh per day.\n"
    "Question: How many kWh does the fan use in a 30-day month?"
)
SMOKE_SYSTEM = ("You answer questions about household electricity use using only the data given. "
                "Use kWh = watts x quantity x hours / 1000. Answer in one short sentence.")


def load_env(root):
    """Read GEMINI_API_KEY from a local .env file if it is not already set."""
    env = root / ".env"
    if "GEMINI_API_KEY" not in os.environ and env.is_file():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("GEMINI_API_KEY="):
                os.environ["GEMINI_API_KEY"] = line.split("=", 1)[1].strip().strip('"').strip("'")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="check files only; no API call")
    args = ap.parse_args()

    root = Path.cwd()
    # Step 0.3: workspace
    assert (root / "docs/week5_model_selection_decision_record.md").is_file(), \
        "Run this from the repository root (the MSDR file was not found)."
    for folder in ("notebooks", "src", "config", "evaluation", "docs", "prompts"):
        (root / folder).mkdir(exist_ok=True)
    print("Project workspace is ready.")

    # Step 0.4: settings
    print(f"MODE={MODE}  ROUTE={ROUTE}\nMODEL_ID={MODEL_ID}\nACCESS_PATH={ACCESS_PATH}")
    print(f"MSDR_STATUS={MSDR_STATUS}\nDATA_GATE={DATA_GATE}\nAPPROVED_SCOPE={APPROVED_SCOPE}\nAPPROVED={APPROVED}")
    assert APPROVED, "Do not continue until permissions and conditions are satisfied."

    # Step 0.5: evaluation set (our JSON is an object with tips, households and items)
    path = root / "evaluation/week5_private_eval.json"
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    items = data["items"]
    assert isinstance(items, list) and len(items) == 10
    assert len({item["id"] for item in items}) == 10
    print("Evaluation items loaded:", len(items), [i["id"] for i in items])

    # Step 0.6: smoke test
    if args.dry_run:
        print("Dry run: no API call made.")
        return
    load_env(root)
    if "GEMINI_API_KEY" not in os.environ:
        raise SystemExit("GEMINI_API_KEY not found. Put it in a local .env file (never in this script).")
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                          http_options=types.HttpOptions(timeout=60_000))
    cfg = types.GenerateContentConfig(system_instruction=SMOKE_SYSTEM, temperature=0, max_output_tokens=256)
    start = time.perf_counter()
    resp = client.models.generate_content(model=MODEL_ID, contents=SMOKE_PROMPT, config=cfg)
    latency = time.perf_counter() - start
    text = (resp.text or "").strip()
    print(f"\nSmoke test response ({latency:.2f}s): {text}")
    assert text, "The model returned no text."
    print("Smoke test passed (basic technical readiness only; not an accuracy result).")


if __name__ == "__main__":
    main()

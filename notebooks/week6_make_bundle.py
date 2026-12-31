"""Build config/integration_bundle_v1.json: one record of everything that defines the integrated AI service.
Run LAST (after the final re-test), then commit:  python notebooks/week6_make_bundle.py"""
import hashlib
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(rel):
    return hashlib.sha256((ROOT / rel).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


cfgs = json.loads((ROOT / "config/integration_configs_v1.json").read_text(encoding="utf-8"))
chosen = cfgs["chosen_config_id"]
prompt_file = cfgs["configs"][chosen]["prompt_file"]
files = ["src/ai_service.py", prompt_file, "config/input_policy_v1.json", "config/integration_configs_v1.json",
         "evaluation/week5_private_eval.json", "evaluation/week6_prompt_context_comparison.csv",
         "evaluation/week6_schema_tests.csv", "evaluation/week6_control_tests.csv",
         "evaluation/week6_security_tests.csv", "evaluation/week6_integration_results.csv",
         "data/week3_manifest.json"]
bundle = {
    "bundle_id": "integration_bundle_v1",
    "bundle_version": "1.0",
    "date": date.today().isoformat(),
    "owner": "Muhammad Iskandar Zulkarnain bin Mohamad Kamarul (A24AI0060)",
    "status": "PROVISIONAL (synthetic data only)",
    "change_reason": "Topic 6: first integration of the model with input policy, prompt, output schema and guardrails",
    "parent_bundle": None,
    "model": {"id": cfgs["fixed_for_all_configs"]["model"], "access_path": cfgs["fixed_for_all_configs"]["access_path"],
              "msdr": "docs/week5_model_selection_decision_record.md (v1.0, PROVISIONAL)",
              "settings": {"temperature": cfgs["fixed_for_all_configs"]["temperature"],
                           "max_output_tokens": cfgs["fixed_for_all_configs"]["max_output_tokens"],
                           "response_mime_type": cfgs["fixed_for_all_configs"]["response_mime_type"]}},
    "configuration": {"chosen_config_id": chosen, "name": cfgs["configs"][chosen]["name"], "prompt_file": prompt_file,
                      "prompt_version": cfgs["configs"][chosen]["prompt_version"], "selection": cfgs["chosen_status"]},
    "versions": {"service": "1.0", "input_policy": "input_policy_v1 v1.1", "output_schema": "schema_v1",
                 "controls": "controls_v1.2"},
    "file_hashes_sha256_16": {f: sha(f) for f in files if (ROOT / f).exists()},
    "data_gate": "Topic 4: GO WITH CONDITIONS (data/week3_manifest.json hash above; the AI does not use this dataset)",
    "evaluation": {"items": "evaluation/week5_private_eval.json (10 synthetic items, hash above)",
                   "baseline": "evaluation/week5_evaluation_results_scored.csv",
                   "comparison": "evaluation/week6_prompt_context_comparison.csv",
                   "final_retest": "evaluation/week6_integration_results.csv"},
    "do_not_publish": ["API key (.env)", "evaluation/private/ raw model outputs"],
    "known_limits": ["synthetic data only; free tier terms", "number check is a heuristic",
                     "names without a cue phrase are not masked (S05b)", "10 items, one run per case"],
}
(ROOT / "config" / "integration_bundle_v1.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
print("wrote config/integration_bundle_v1.json")

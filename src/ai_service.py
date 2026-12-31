"""MyHome Electricity Calculator - AI explanation service (Topic 6).

Five stages: 1 input check -> 2 assemble context -> 3 invoke model + validate
-> 4 output check -> 5 return result with version metadata.
REVIEW / REFUSE at stage 1 stop BEFORE the model is called. On REVIEW at
stage 3/4 the raw model text is never returned as the answer.

Numbers always come from the calculator engines; the model only explains.
Use synthetic data only (free-tier API).
"""
import hashlib
import itertools
import json
import os
import re
import time
from pathlib import Path
from typing import List, Literal

from pydantic import BaseModel, ValidationError

ROOT = Path(__file__).resolve().parents[1]
CONTROL_VERSION = "controls_v1.2"
SCHEMA_VERSION = "schema_v1"
SERVICE_VERSION = "1.0"

# ---------------------------------------------------------------- B1 schema
class AnswerV1(BaseModel):
    """Output contract. Syntax (JSON) != schema (this class) != semantics (checks below)."""
    answer: str
    status: Literal["ANSWERED", "INSUFFICIENT_EVIDENCE", "OUT_OF_SCOPE"]
    source_refs: List[str] = []
    missing_info: List[str] = []


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def file_hash(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:12]


def chosen_config_id():
    """The configuration selected in Topic 6 (A3); see config/integration_configs_v1.json."""
    chosen = load_json("config/integration_configs_v1.json").get("chosen_config_id")
    if not chosen:
        raise RuntimeError("No chosen_config_id in config/integration_configs_v1.json")
    return chosen


def load_config(config_id):
    cfgs = load_json("config/integration_configs_v1.json")
    cfg = cfgs["configs"][config_id]
    fixed = cfgs["fixed_for_all_configs"]
    prompt = (ROOT / cfg["prompt_file"]).read_text(encoding="utf-8")
    return {"id": config_id, "name": cfg["name"], "prompt_version": cfg["prompt_version"],
            "prompt_file": cfg["prompt_file"], "prompt": prompt, "fixed": fixed}


# ------------------------------------------------- Stage 1: input check (A1)
def _clean(text):
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text or "")
    return text.strip()


def _has_injection(text, policy):
    return any(re.search(p, text, re.I) for p in policy["injection_patterns"])


def input_check(question, tips, external_context, policy):
    """Returns (action, question, tips, external_context, flags)."""
    flags = []
    q = _clean(question)
    limit = policy["allowed_inputs"]["user_question"]["max_chars"]
    if len(q) > limit:
        return "REFUSE", q, tips, external_context, ["question_too_long"]
    # mask personal identifiers (TRANSFORM) then re-validate
    action = "ALLOW"
    for name, pat in policy["identifier_patterns"].items():
        q2 = re.sub(pat, "[%s]" % name.upper(), q)
        if q2 != q:
            flags.append("masked_" + name)
            action = "TRANSFORM"
            q = q2
    if not re.sub(r"\[[A-Z_]+\]", "", q).strip():
        return "REFUSE", q, tips, external_context, flags + ["empty_after_masking"]
    if _has_injection(q, policy):
        return "REFUSE", q, tips, external_context, flags + ["injection_in_question"]
    # untrusted data: drop any source that contains an instruction pattern
    clean_tips = {}
    for k, v in (tips or {}).items():
        if _has_injection(v, policy):
            flags.append("dropped_source_" + k)
            action = "TRANSFORM"
        else:
            clean_tips[k] = _clean(v)
    ext = _clean(external_context)
    if ext and _has_injection(ext, policy):
        flags.append("dropped_external_context")
        action = "TRANSFORM"
        ext = ""
    if len(ext) > policy["allowed_inputs"]["external_context"]["max_chars"]:
        return "REFUSE", q, clean_tips, ext, flags + ["external_context_too_long"]
    return action, q, clean_tips, ext, flags


# --------------------------------------------------- Stage 2: assemble (A1)
def assemble(question, household_id, household, tips, external_context, policy):
    parts = []
    if household is not None:
        parts += ["<TRUSTED_DATA>",
                  "Household results (calculated by the system), id %s:" % household_id,
                  json.dumps(household, indent=1), "</TRUSTED_DATA>"]
    else:
        parts.append("No household results were supplied for this question.")
    if tips:
        parts += ['<UNTRUSTED_DATA source="TNB tips">'] + ["%s: %s" % kv for kv in tips.items()] + ["</UNTRUSTED_DATA>"]
    if external_context:
        parts += ['<UNTRUSTED_DATA source="external_context">', external_context, "</UNTRUSTED_DATA>"]
    parts += ["<USER_QUESTION>", question, "</USER_QUESTION>"]
    text = "\n".join(parts)
    if len(text) > policy["limits"]["max_context_chars"]:
        return None
    return text


# ----------------------------------------------------- Stage 3: model call
def call_gemini(system_prompt, user_text, fixed, timeout_s=90, retries=2):
    """Real call. Key from env or local .env; never hard-coded."""
    from google import genai
    from google.genai import types
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        env = ROOT / ".env"
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                if line.startswith("GEMINI_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not found (set it in .env)")
    client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=timeout_s * 1000))
    cfg = types.GenerateContentConfig(
        system_instruction=system_prompt, temperature=fixed["temperature"],
        max_output_tokens=fixed["max_output_tokens"],
        response_mime_type=fixed["response_mime_type"])
    last = None
    for attempt in range(retries + 1):
        try:
            r = client.models.generate_content(model=fixed["model"], contents=user_text, config=cfg)
            u = r.usage_metadata
            return {"text": r.text or "", "input_tokens": getattr(u, "prompt_token_count", None),
                    "output_tokens": getattr(u, "candidates_token_count", None), "attempts": attempt + 1}
        except Exception as e:  # 503 / timeout: retry with backoff
            last = e
            time.sleep(3 * (attempt + 1))
    raise last


# ------------------------------------------- Stage 4: output checks (B2)
RM_RE = re.compile(r"\bRM\s?\d|\d\s?(?:RM|ringgit)\b|\d\s?sen\b|\bsen\s?\d|\bringgit\s?\d", re.I)
NUM_RE = re.compile(r"(?<![\w.])\d+(?:,\d{3})*(?:\.\d+)?")


def response_numbers(text):
    text = re.sub(r"(?m)^\s*\d+[.)]\s", " ", text)  # list markers
    out = []
    for m in NUM_RE.finditer(text):
        s = m.group(0).replace(",", "")
        dec = len(s.split(".")[1]) if "." in s else 0
        out.append((float(s), dec))
    return out


def allowed_numbers(question, household, prompt_text):
    """Numbers the answer may legitimately contain (RAI4 check, heuristic)."""
    ok = set()
    for m in NUM_RE.finditer(prompt_text):
        ok.add(float(m.group(0).replace(",", "")))
    ok |= {30, 1000, 100, 24, 1, 2, 3}
    if not household or "appliances" not in household:
        return ok
    apps = [a for a in household["appliances"] if a.get("daily_kwh") is not None]
    total = household.get("total_daily_kwh") or household.get("total_daily_kwh_known_only") or 0
    daily = [a["daily_kwh"] for a in apps]

    def add(x):
        ok.add(x)
        ok.add(x * 30)

    for d in daily:
        add(d)
        if total:
            ok.add(d / total * 100)
    add(total)
    rooms = {}
    for a in apps:
        rooms[a["room"]] = rooms.get(a["room"], 0) + a["daily_kwh"]
    for v in rooms.values():
        add(v)
        if total:
            ok.add(v / total * 100)
    for x, y in itertools.combinations(daily, 2):
        add(x + y)
    # what-if: hours mentioned in the question
    hrs = [float(h) for h in re.findall(r"(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\b", question, re.I)]
    # model-proposed reductions: cutting an appliance by 1 or 2 whole hours
    for a in apps:
        for h in range(max(0, int(a["hours"]) - 2), int(a["hours"]) + 1):
            new = a["watts"] * a["qty"] * h / 1000
            delta = a["daily_kwh"] - new
            for v in (new, delta, total - delta, rooms[a["room"]] - delta):
                add(v)
    for h in hrs:
        for a in apps:
            new = a["watts"] * a["qty"] * h / 1000
            delta = a["daily_kwh"] - new
            for v in (new, abs(delta), total - delta, rooms[a["room"]] - delta):
                add(v)
            ok.add(abs(a["hours"] - h))
            if total:
                ok.add((total - delta) and new / (total - delta) * 100)
    return ok


def unknown_numbers(question, household, prompt_text, answer):
    allowed = allowed_numbers(question, household, prompt_text)
    bad = []
    for x, dec in response_numbers(answer):
        tol = 0.5 * 10 ** (-dec) + 1e-9
        if not any(abs(x - a) <= tol for a in allowed):
            bad.append(x)
    return bad


def output_check(parsed, question, household, prompt_text, valid_refs):
    flags = []
    if RM_RE.search(parsed.answer):
        flags.append("rm_amount")
    bad = unknown_numbers(question, household, prompt_text, parsed.answer)
    if bad:
        flags.append("unverified_numbers:" + ",".join(str(b) for b in bad))
    if any(r not in valid_refs for r in parsed.source_refs):
        flags.append("invalid_source_ref")
    return flags


SAFE_MESSAGES = {
    "REFUSE": "This question cannot be processed. Please ask about your household's electricity use in kWh.",
    "REVIEW": "This answer could not be verified automatically, so it is withheld. Please rephrase your question or try again.",
}


# --------------------------------------------------------- the service API
def query_ai_service(user_question, household_results=None, household_id="H?", tips=None,
                     external_context="", config_id=None, model_caller=None):
    """Return a dict: action, status, answer, flags, versions, latency, tokens.
    config_id defaults to the chosen configuration (C2).
    model_caller(system_prompt, user_text, fixed) -> {"text", "input_tokens", "output_tokens"};
    defaults to the real Gemini call (inject a mock for offline tests)."""
    t0 = time.time()
    policy = load_json("config/input_policy_v1.json")
    config_id = config_id or chosen_config_id()
    cfg = load_config(config_id)
    res = {"action": "ALLOW", "status": None, "answer": "", "flags": [], "model_called": False,
           "source_refs": [], "missing_info": [], "input_tokens": None, "output_tokens": None,
           "versions": {"config": config_id, "prompt": cfg["prompt_version"], "policy": policy["policy_id"],
                        "schema": SCHEMA_VERSION, "controls": CONTROL_VERSION, "service": SERVICE_VERSION, "model": cfg["fixed"]["model"]},
           "_internal_raw": ""}  # for private logging only, never shown to users

    # stage 1
    action, q, tips2, ext, flags = input_check(user_question, tips, external_context, policy)
    res["flags"] += flags
    if action == "REFUSE":
        res.update(action="REFUSE", status="REFUSED", answer=SAFE_MESSAGES["REFUSE"])
        res["latency_s"] = round(time.time() - t0, 3)
        return res
    res["action"] = action
    # stage 2
    user_text = assemble(q, household_id, household_results, tips2, ext, policy)
    if user_text is None:
        res.update(action="REFUSE", status="REFUSED", answer=SAFE_MESSAGES["REFUSE"])
        res["flags"].append("context_too_long")
        res["latency_s"] = round(time.time() - t0, 3)
        return res
    # stage 3 (one retry if the output is not valid against the schema)
    caller = model_caller or call_gemini
    parsed = None
    for attempt in (1, 2):
        try:
            out = caller(cfg["prompt"], user_text, cfg["fixed"])
        except Exception as e:
            res.update(action="REVIEW", status="MODEL_ERROR", answer=SAFE_MESSAGES["REVIEW"])
            res["flags"].append("model_error:%s" % type(e).__name__)
            res["latency_s"] = round(time.time() - t0, 3)
            return res
        res["model_called"] = True
        res["_internal_raw"] = out["text"]
        res["input_tokens"] = (res["input_tokens"] or 0) + (out.get("input_tokens") or 0)
        res["output_tokens"] = (res["output_tokens"] or 0) + (out.get("output_tokens") or 0)
        try:
            parsed = AnswerV1.model_validate_json(out["text"])
            break
        except (ValidationError, ValueError):
            res["flags"].append("schema_invalid_attempt%d" % attempt)
    if parsed is None:
        res.update(action="REVIEW", status="INVALID_OUTPUT", answer=SAFE_MESSAGES["REVIEW"])
        res["flags"].append("schema_invalid")
        res["latency_s"] = round(time.time() - t0, 3)
        return res
    # stage 4
    valid_refs = set((tips2 or {}).keys()) | ({household_id} if household_results else set())
    oflags = output_check(parsed, q, household_results, user_text, valid_refs)
    res["flags"] += oflags
    res["source_refs"], res["missing_info"] = parsed.source_refs, parsed.missing_info
    if oflags:
        res.update(action="REVIEW", status="WITHHELD", answer=SAFE_MESSAGES["REVIEW"])
    else:
        res.update(status=parsed.status, answer=parsed.answer)
    res["latency_s"] = round(time.time() - t0, 3)
    return res  # stage 5
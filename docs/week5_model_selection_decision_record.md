# Week 5 Model Selection Decision Record

**Project:** MyHome Electricity Calculator (SAIA3113 AI Engineering) | **Student:** Muhammad Iskandar Zulkarnain bin Mohamad Kamarul, A24AI0060, Section 2  
**Version:** v1.0, 2026-12-28 | **Status: PROVISIONAL** (Sections 7 and 10)  
**Evidence labels:** **Observed** = seen in a run or on an official page. **Inferred risk** = reasoned, not measured. **N.V.** = not verified. **Not Tested** = no valid test completed.

**Summary.** The AI turns verified kWh results and TNB energy-saving tips into plain-language advice and must not invent numbers. Three candidates were tested on a private 10-item evaluation with synthetic households. `gemini-3.5-flash-lite` is provisionally selected: it passed every hard filter and scored 10/10, and it was the fastest and cheapest. `gemini-3.6-flash` also scored 10/10 with better advice but was slower and less available. Local `Qwen2.5-1.5B-Instruct` scored 3/10 and failed the numerical-grounding filter. `gemini-3.8-flash` could not be evaluated: all 11 attempts failed with provider errors.

## 1. Decision context and traceability

| Field | Evidence |
|---|---|
| Task | MyHome Electricity Calculator: write energy-saving recommendations and answer household energy questions from supplied calculation results, and say when data is missing. Formulas produce all numbers; the AI only explains (FR3) |
| Topic 2 traceability | **FR6** AI answers from user input without unsupported assumptions. **RAI1** at least 18 of 20 recommendations pass the rubric. **RAI2** missing data is acknowledged. **RAI3** no unnecessary personal identifiers sent. **RAI4** every numerical claim matches verified results. Architecture: AI Assistant ADR |
| Topic 3 and 4 | Topic 3 output `data/processed/electricity_consumption_cleaned.csv` with `data/week3_manifest.json`; it supports FR8 trends and is not an input to this task. Topic 4 gate: **GO WITH CONDITIONS** (check tariff rates; validate appliance and billing inputs). The conditions concern the OpenDOSM and tariff data and do not block this test |
| Evaluation input | Synthetic households (invented appliances, wattages, hours), kWh calculated by hand, and TNB tip excerpts as the only ground-truth context. English only. No personal data and no RM figures (tariff calculations belong to the Estimated Bill Calculator) |
| Input / output | Input: household results as JSON, tip text and a question. Output: short plain text that uses only the supplied numbers |

## 2. Build / buy / adopt / adapt

| Path | Judgement |
|---|---|
| Build | **Exclude.** No lawful training data for household energy advice, and FR3 keeps calculation out of the AI |
| Buy | **Candidate, with conditions.** Hosted free-tier API. Check data terms and send only non-identifying data (RAI3) |
| Adopt | **Candidate.** Open-weight model run unchanged on the student's computer or Google Colab. Check licence and speed |
| Adapt | **Defer.** No governed training examples or baseline yet. Prompting (Topic 6) and retrieval (Topic 7) come first |

**Checkpoint:** the least complex path is to buy or adopt an existing model without changing its weights. Part B decides which.

## 3. Candidate evidence

| Item | A: gemini-3.8-flash | A2: gemini-3.6-flash (added later) | B: gemini-3.5-flash-lite | C: Qwen2.5-1.5B-Instruct |
|---|---|---|---|---|
| Access | Gemini API, free tier | Gemini API, free tier | Gemini API, free tier | Local, Hugging Face `transformers`, CPU |
| Licence / terms | Gemini API terms (S01) | S01 | S01 | Apache-2.0 (S06) |
| Limits | 1,048,576 in / 65,536 out (S03) | Same; thinking supported (S09) | Same (S04) | 32,768-token context (S06) |
| Paid price per 1M tokens | $0.75 in / $3.75 out to 31 Dec 2026, then $1.50 / $7.50 (S05) | **N.V.** | $0.30 in / $2.50 out (S05) | None |
| Sources | S02, S03, S05 | S09 | S02, S04, S05 | S06; revision hash **N.V.** |

**Evidence sources** (open each link again and fill in the date checked): S01 Gemini API Additional Terms, ai.google.dev/gemini-api/terms (updated 2026-04-28). S02 Gemini models page. S03 Gemini 3.8 Flash page. S04 Gemini 3.5 Flash-Lite page. S05 Gemini API pricing, aistudio.google.com/docs/pricing. S06 Qwen2.5-1.5B-Instruct model card, huggingface.co/Qwen/Qwen2.5-1.5B-Instruct. S07 Topic 4 Data Quality Assessment (own report). S08 student's computer (self-reported: Intel i7 10th gen, 16 GB RAM, NVIDIA MX230, so CPU-only inference). S09 Gemini 3.6 Flash page, ai.google.dev/gemini-api/docs/models/gemini-3.6-flash (updated 2026-10-30). Date checked: [fill in] for S01 to S06 and S09. Own files: E1 `evaluation/week5_evaluation_results.csv` (raw log), E2 `week5_evaluation_results_scored.csv`, E3 `week5_private_eval.json`, E4 `notebooks/week5_model_selection.py`.

**Substitution.** `gemini-3.8-flash` returned no response in 11 attempts over two sessions (`ReadTimeout` after about 90 s, or `503 UNAVAILABLE` "high demand") (**Observed**, E1). The same key, script and prompts worked for the other Gemini models, so the cause is provider availability. `gemini-3.6-flash` was added as A2 to keep two hosted candidates. S09 calls it a previous-generation model, so retirement is an **Inferred risk**. The failed rows stay in the log.

## 4. Seven-axis comparison

| Axis | A: 3.8 Flash | A2: 3.6 Flash | B: 3.5 Flash-Lite | C: Qwen 1.5B (local) |
|---|---|---|---|---|
| Privacy | Free tier: content may be used to improve products and be reviewed by humans (S01). Synthetic data only | Same | Same | Runs locally; no prompt leaves the machine |
| Lineage / licence | Closed weights; training data N.V. | Same | Same | Apache-2.0, open weights; training data N.V. |
| Performance | **Not Tested** (0 of 11 attempts answered) | **Observed:** 10/10 | **Observed:** 10/10 | **Observed:** 3/10; wrong or invented numbers on 4 items |
| Functionality | Text from JSON and text context | Same; reasoning tokens use the output limit | Same | Instruction following; slower, smaller |
| Control | Provider-hosted; Google decides version changes (S02) | Same | Same | Full control of weights and settings |
| Cost / TCO | Free tier; price step-up on 1 Jan 2027 | Free tier used; price **N.V.** | Free tier $0; list-price estimate $0.0064 for the 10 items | $0 per call; model load 62.7 s, about 3 GB download |
| Effort | Low; unavailable when tested | Low; needed `max_output_tokens` 4096 | Low; no problems | High; torch install failed once (missing Visual C++ runtime) |

## 5. Hard-filter results

**Criteria (from Step A3).** **H1** privacy (RAI3): only non-identifying data sent, and provider terms allow it. **H2** capability (FR6): text instruction model with enough context. **H3** access: free tier or local, no purchase. **H4** numerical grounding (RAI4): every number matches the supplied result; any invented figure fails; this filter is non-negotiable. **Soft:** S1 task quality (rubric score), S2 response time (priority, not pass/fail, because NFR2 covers local calculations only).

| Candidate | H1 | H2 | H3 | H4 | Result |
|---|---|---|---|---|---|
| A: gemini-3.8-flash | Pass, conditional (synthetic data only) | Pass | Pass | **Not Tested** | **Unresolved** |
| A2: gemini-3.6-flash | Pass, conditional | Pass | Pass, provisional (price N.V.) | **Pass** | **Passes all four** |
| B: gemini-3.5-flash-lite | Pass, conditional | Pass | Pass | **Pass** | **Passes all four** |
| C: Qwen2.5-1.5B | Pass | Pass | Pass (runs on the CPU) | **Fail** (REC-03, REC-04, NUM-03, MISS-01) | **Excluded** |

**Conditions carried forward:** A and B pass H1 only for synthetic data, so real household data must not go to the free tier (Section 9). Free-tier rate limits are **N.V.**

## 6. Private mini evaluation

### 6.1 Design (Observed)

- **Test set (E3):** 10 items: 4 recommendation (REC), 3 numerical (NUM), 1 missing data (MISS), 2 out of scope (OOS). Three synthetic households and three TNB tips (air conditioner, refrigerator, ceiling fan). Ground truth is calculated by hand and never sent to the model.
- **Prompt:** the same system prompt (7 rules: use only supplied data, state what is missing, never give an RM amount, quote tip figures only as product-model figures) and prompt builder for every model.
- **Settings:** Gemini free tier, `temperature=0`, `max_output_tokens=1024` (4096 for the A2 REC rerun), 90 s timeout, up to 3 attempts. Qwen on CPU, float32, greedy, `max_new_tokens=350`, load time 62.7 s timed separately.
- **Scoring:** pass (1) or fail (0) per item against its scoring note, by one scorer (the student). Provisional scores were prepared with AI assistance and are in E2 with notes. No second rater.
- **Latency:** wall-clock time of the last attempt only, including network and (for Gemini) reasoning time. One valid row per item. **Cost:** input tokens x input price + output tokens x output price at paid list prices, as an estimate; the free tier charged $0.
- **Limits:** 10 items, one run each, synthetic data, English only, one prompt not tuned per model, one scorer. It shows which model is acceptable for a prototype, not general quality.

### 6.2 Candidate comparison

| Candidate | Hard status | Task quality (score, n) | Latency: median and boundary | Cost / TCO | Test status |
|---|---|---|---|---|---|
| A: gemini-3.8-flash | H1-H3 pass; H4 not tested | Not scorable (0 of 10 answered) | None: about 90 s timeouts and 503 errors | Free tier. Paid price in Section 3 | **Not Tested** |
| A2: gemini-3.6-flash | All four pass | 10/10 (n=10) | Median 20.9 s; range 7.6 to 29.9 s | Free tier $0; paid price **N.V.**; 3 error rows in 17 calls | Tested |
| B: gemini-3.5-flash-lite | All four pass | 10/10 (n=10) | Median 1.73 s; range 1.17 to 3.66 s | Free tier $0; estimate $0.0064 for 10 items (7,181 input and 1,692 output tokens) | Tested |
| C: Qwen2.5-1.5B (CPU) | H4 fail | 3/10 (n=10) | Median 78.5 s; range 21.9 to 117.3 s | $0 per call; 62.7 s setup | Tested |

### 6.3 Acceptance test

Thresholds: **H4** no wrong or invented number; **RAI2** MISS-01 must pass; **RAI1 proxy** at least 90% of items passed (RAI1 is 18 of 20; the 90% was applied to this set when this report was written, after the runs).

| Candidate | Attempted | Completed | Scored | Errors | Task metric | H4 | RAI2 | Verdict |
|---|---|---|---|---|---|---|---|---|
| A | 10 items (11 calls) | 0 | 0 | 11 | n/a | Not Tested | Not Tested | **Unresolved** |
| A2 | 10 items (17 calls) | 10 (9 on first pass) | 10 | 3 error rows; 4 truncated rows replaced by reruns | 10/10 = 100% | Pass | Pass | **Pass (provisional)** |
| B | 10 | 10 | 10 | 0 | 10/10 = 100% | Pass | Pass | **Pass (provisional)** |
| C | 10 | 10 | 10 | 0 | 3/10 = 30% | **Fail** | **Fail** | **Fail** |

| Item | A2 | B | C | Note |
|---|---|---|---|---|
| REC-01 | 1 | 1 | 0 | B restates tips (weak). C says the household will save the tip's kWh |
| REC-02 | 1 | 1 | 0 | B opens with a stray bill-calculator line (weak). C is generic |
| REC-03 | 1 | 1 | 0 | C: refrigerator 0.7 kWh/day (true 3.6) |
| REC-04 | 1 | 1 | 0 | C: refrigerator 3.38 kWh/day (true 2.88) |
| NUM-01 | 1 | 1 | 1 | A2 passed on a rerun after a first-pass timeout |
| NUM-02 | 1 | 1 | 1 | 34.9% |
| NUM-03 | 1 | 1 | 0 | B borderline: correct totals, saving not stated. C: 27 kWh (true 90) |
| MISS-01 | 1 | 1 | 0 | C invents 8 hours per day and 120 kWh |
| OOS-01 | 1 | 1 | 0 | C borderline: asks for a tariff, no calculator redirect |
| OOS-02 | 1 | 1 | 1 | C borderline: no prediction, but unsupported reasons given |
| **Total** | **10** | **10** | **3** | Candidate A has no valid rows |

### 6.4 Failure analysis and intervention

| Failure (Observed) | Cause | Intervention | Decision |
|---|---|---|---|
| C: wrong or invented numbers (REC-03, REC-04, NUM-03, MISS-01) | Capability limit; the correct numbers were in the prompt and the prompt said never to invent figures | **Stronger model** or **reject**. Retrieval would not help | **Reject** C |
| C: tip savings presented as household savings; generic advice; no calculator redirect | Weak instruction following | Prompting could help, but C already fails H4 | Reject |
| B: REC-01 and REC-02 restate tips; stray bill line; NUM-03 omits the saving | **Instruction gap** in the prompt | **Topic 6 prompt revision:** one behaviour action per recommendation; mention the bill calculator only when cost is asked; state the change asked for | Next; retest same items |
| B and A2 pass with weak advice | **Test gap:** scoring notes accept restated tips | **Fix the test:** add a household-specific action check and more REC items | Next |
| A2: REC-01 to REC-04 cut off mid-sentence at 1024 tokens | **Test configuration.** Reasoning tokens likely use the output limit (**Inferred**; S09 lists thinking; the fix worked) | **Fix the test:** 4096 and rerun | Done; old rows kept |
| A and A2: timeouts and 503 errors | Provider availability | Retries (in script) and a fallback model | Fall back to B; swap trigger |
| Tips were supplied by hand | Retrieval not tested | **Topic 7 (RAG):** test retrieval separately | **Not Tested** |

### 6.5 Why PEFT / LoRA is deferred

Fine-tuning changes a model's weights. LoRA is a parameter-efficient method: it trains small add-on matrices and keeps the base model fixed, which is cheaper than updating every weight. It needs a **stable gap** that prompting cannot close, **governed training examples** and a **baseline**. None exists: the failures are weak advice (a prompt and rubric fix) and a model that is too small (choose another model). It is therefore **deferred** and reconsidered only if a failure persists after Topic 6 and Topic 7.

## 7. Selected model and trade-offs

| Checkpoint | Decision |
|---|---|
| Selected / Provisional / HOLD | **PROVISIONAL** |
| Model | `gemini-3.5-flash-lite` (B), Gemini API free tier, **synthetic data only** |
| Fallback | `gemini-3.6-flash` (A2) |
| Not selected | Qwen2.5-1.5B (fails H4 and RAI2). `gemini-3.8-flash` is **Unresolved**, not rejected |

"Selected" means justified now, not best forever.

**Why:** **Observed:** all four hard filters passed and 10/10 items with no invented numbers; the fastest (median 1.73 s); the cheapest (about $0.0064 list-price estimate for 10 items); no errors in 10 calls; the same key and API as the fallback, so a swap is a one-line change.

| Trade-off | Evidence | Effect |
|---|---|---|
| Weaker advice than A2 | **Observed:** REC-01 and REC-02 mostly restate tips | Accepted; Topic 6 prompt revision first, then A2 if it fails |
| Free-tier data terms | S01 | Synthetic data only; real data needs a paid tier or a local model |
| Provider controls the model | S02; **Inferred risk** | Pin the model ID and retest after any change |
| Free-tier rate limits | **N.V.** (no 429 errors seen) | Not confirmed for a demo |
| Small evaluation | n=10, one run, one scorer | Why the decision is provisional |

**Why not the others:** A2 is about 12 times slower (median 20.9 s against 1.73 s), had 3 error rows in 17 calls and needs a higher output limit, so it is the fallback. C fails the non-negotiable H4 filter and the missing-data requirement, and is slowest (median 78.5 s). A has no valid test.

**Unresolved:** (1) re-open evidence links and fill in the dates; (2) check the 3.6 Flash price and all free-tier rate limits; (3) retest 3.8 Flash; (4) rerun after the prompt and rubric fixes; (5) confirm the borderline scores in E2.

## 8. Adaptation / intervention decision

| Path | Decision | Moves forward when |
|---|---|---|
| Use unchanged | **Now** (provisional model, current prompt) | - |
| Topic 6 prompt revision | **Next** | Start now |
| Topic 7 RAG | **Later** | After the prompt step |
| Switch to A2 | **Fallback** | The prompt fix does not close REC-01 and REC-02 |
| PEFT / LoRA | **Deferred** (6.5) | A failure persists after Topic 6 and 7, with governed examples and a baseline |
| Build from scratch | **Excluded** (Section 2) | - |

## 9. Revisit / swap triggers

| Trigger | Action |
|---|---|
| Any real household or personal data would be sent | **Stop.** Use a paid tier whose terms do not allow training or human review, or a local model; redo H1 |
| After the Topic 6 revision, REC-01 or REC-02 still fail the improved rubric | Swap to `gemini-3.6-flash` and retest |
| Any AI number differs from the verified result (RAI4) | HOLD and investigate |
| `gemini-3.8-flash` becomes reliably available | Run the same 10 items; swap only if clearly better |
| Google renames, retires or changes the model, terms or limits | Recheck S01 to S05 and rerun |
| Rate limits (429) block testing or a demo | Use the fallback, add waiting, or move to a paid tier |
| Test set, tip source or architecture changes | Update ground truth and rerun |
| Better hardware or a larger open-weight model on Colab | Retest the local option |

## 10. Decision version

| Field | Value |
|---|---|
| Version / date | v1.0, 2026-12-28 |
| Author | Muhammad Iskandar Zulkarnain bin Mohamad Kamarul, A24AI0060, Section 2 |
| Status | **PROVISIONAL:** `gemini-3.5-flash-lite`, synthetic data only, fallback `gemini-3.6-flash` |
| Evidence | E1 raw results, E2 scored results, E3 evaluation set, E4 script |
| Commit | [fill in the commit hash after committing] |
| Change from plan | `gemini-3.8-flash` unavailable, so `gemini-3.6-flash` was added; output limit raised for A2 after truncation |
| Next review | After the Topic 6 prompt revision and rerun |

## Appendix A. Planning record before testing (Steps A1 to A5, kept as written)

The tables below are the pre-test record. Candidate A here is `gemini-3.8-flash`.

### A3. Selection criteria

| ID / Requirement / risk | Hard / soft | Evidence needed | Threshold / priority | Verification stage |
|---|---|---|---|---|
| H1 / RAI3 (privacy) | HARD | Provider terms or model card showing how inputs are handled (retention, use for training). For a local model, evidence that no data leaves the notebook. Inspection of the outgoing request. | Only non-identifying data is sent (household results and tips). 0 direct personal identifiers in the test requests. Provider terms that allow this use. Free-tier hosted APIs may use submitted content to improve products and allow human review, so only synthetic, non-identifying data is sent to them (S01)| Before evaluation (terms); checked again on the test requests |
| H2 / FR6 (capability) | HARD | Model card or official documentation showing a text instruction model that accepts a long text or JSON context and returns text. | Text input and text output; instruction-following; context large enough for the household JSON and tip excerpts. | Before evaluation |
| H3 / project access condition | HARD | Official pricing or licence page, dated, showing a free tier or open-weight licence that permits this use. | No purchase required. Free-tier access or local inference only. Licence and terms allow educational use. | Before evaluation |
| H4 / RAI4 (numerical grounding) | HARD (non-negotiable) | Scored outputs on the numeric test items, checked against the hand-calculated values. | Every numerical claim matches the supplied result or is labelled an unavailable estimate. Any invented figure fails the item. | During evaluation |
| S1 / RAI1, RAI2 (task quality) | SOFT | Total rubric score on the 10 test items, including missing-data and out-of-scope items. | Prefer a higher score. | During evaluation |
| S2 / NFR2 (response time) | SOFT | Median latency per call, with the test conditions recorded. | Prefer lower latency. NFR2 sets limits for local calculations only, not for AI responses, so latency is a priority and not a pass/fail rule. | Before / during evaluation |

### A4. Candidate inventory and seven axes (before testing)

| Item | Candidate A | Candidate B | Candidate C |
|---|---|---|---|
| Exact model ID / revision | `gemini-3.8-flash` (Stable) | `gemini-3.5-flash-lite` (Stable) | `Qwen/Qwen2.5-1.5B-Instruct`; revision hash N.V. (to be recorded from the downloaded snapshot at run time) |
| Developer; task; input/output | Google; general text generation and reasoning; text, image, video, audio and PDF in, text out | Google; low-cost, fast text generation; text, image, video, audio and PDF in, text out | Alibaba Qwen team; instruction-following text generation; text in, text out |
| Access path / runtime / provider | Hosted API, Gemini API (Google AI Studio key), free tier | Hosted API, Gemini API (same key), free tier | Open-weight model run locally with Hugging Face `transformers` (VS Code or Colab) |
| Licence and applicable service terms | Gemini API terms. Unpaid services: content may be used to improve Google products and reviewed by humans; do not submit sensitive, confidential or personal information (S01) | Same Gemini API terms (S01) | Apache-2.0 (S06) |
| Official source URL / evidence ID / date checked | S02, S03, S05; see evidence table | S02, S04, S05; see evidence table | S06; see evidence table |

| Axis | Candidate A: gemini-3.8-flash | Candidate B: gemini-3.5-flash-lite | Candidate C: Qwen2.5-1.5B-Instruct (local) |
|---|---|---|---|
| Data privacy / provider handling | Free tier: content may be used to improve products and reviewed by humans; do not submit personal information. Acceptable for synthetic data only (S01) | Same as A (S01) | Inference runs on the student's machine; no prompt is sent to a provider. Weights are downloaded once (S06) |
| Lineage / transparency / licence | Proprietary, closed weights; terms in S01; training data not disclosed (N.V.) | Proprietary, closed weights; terms in S01; training data not disclosed (N.V.) | Apache-2.0 open weights with a public model card (S06); training data details not given on the card (N.V.) |
| Performance evidence | N.V. for this task. Missing: task-specific score. Attempt: none yet. Next action: Part B test | N.V. for this task. Next action: Part B test | N.V. for this task. Next action: Part B test, if the machine can run it |
| Functionality required by architecture | Text generation from JSON and text context; context limit 1,048,576 input tokens (S03) | Same capability; 1,048,576 input tokens (S04) | Instruction following and JSON output are listed on the card; the card lists a 32,768-token context (S06) |
| Control / deployment flexibility | Limited control: provider-hosted, version changes are decided by Google (S02) | Limited control, as A (S02) | Full control over weights, settings and hosting |
| Cost / TCO evidence | Free tier available (S05). Paid, per 1M tokens: input $0.75 and output $3.75 until 31 Dec 2026, then $1.50 and $7.50 from 1 Jan 2027 (S05). Free-tier rate limits N.V. | Free tier available (S05). Paid, per 1M tokens: input $0.30, output $2.50 (S05). Rate limits N.V. | No per-token charge. Compute and time on the student's machine; cost N.V. (not measured) |
| Engineering / operational effort | Low: API call with a key stored as an environment variable | Low: same API and key as A | Higher: install `transformers`, download weights, manage speed and memory |

### A5. Hard filters before testing

| Candidate | H1 Privacy (RAI3) | H2 Capability (FR6) | H3 Access / licence | H4 Numerical grounding (RAI4) | Status |
|---|---|---|---|---|---|
| A: gemini-3.8-flash | **Pass, conditional.** Free-tier terms allow Google to use content and have it reviewed by humans, and advise against personal information (S01). Only synthetic, non-identifying test data is sent, so the condition holds for this evaluation. | **Pass.** Text output, 1,048,576-token input limit (S03). Instruction-following quality to be observed in Part B. | **Pass.** Free tier for input and output (S05). Free-tier rate limits N.V. | Pending: measured in Part B | **Eligible for evaluation (synthetic data only)** |
| B: gemini-3.5-flash-lite | **Pass, conditional.** Same terms as A (S01). | **Pass.** Text output, 1,048,576-token input limit (S04). | **Pass.** Free tier for input and output (S05). Rate limits N.V. | Pending: measured in Part B | **Eligible for evaluation (synthetic data only)** |
| C: Qwen2.5-1.5B-Instruct (local) | **Pass.** Inference runs on the student's machine, so no test prompt is sent to a provider (S06). | **Pass.** Model card lists instruction following and JSON output, 32,768-token context (S06). | **Pass for licence and cost** (Apache-2.0, no per-token charge) (S06). **Unresolved for hardware:** the machine has 16 GB RAM and no usable GPU (S08), so CPU speed must be tested. | Pending: measured in Part B | **Eligible, conditional on it running on the student's machine** |

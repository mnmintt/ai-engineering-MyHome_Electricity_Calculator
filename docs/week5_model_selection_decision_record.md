## Step A1: Confirm project context and data readiness

| Field | Student response / evidence |
|---|---|
| Project / task | MyHome Electricity Calculator, for Malaysian households that want to understand their electricity use. The AI task is to write energy-saving recommendations and answer household energy questions. The model needs to follow instructions, write grounded text from supplied calculation results, and say when data is missing. |
| Topic 2 traceability | **FR6:** AI recommendations and answers from the user's input, without presenting unsupported assumptions as confirmed facts. **RAI1:** at least 18 of 20 recommendations meet the rubric. **RAI2:** missing or insufficient information is acknowledged. **RAI3:** no unnecessary personal identifiers are sent to the external AI service. **RAI4:** 100% of numerical claims match verified engine results or are labelled as unavailable estimates. **Architecture (AI Assistant ADR):** the assistant uses household data, an Energy Knowledge Source and verified calculation results. |
| Topic 3 output | `data/processed/electricity_consumption_cleaned.csv`, with matching manifest `data/week3_manifest.json`. This is the OpenDOSM sector-level dataset. It supports FR8 (national trends) and is not an input to the AI model task. |
| Topic 4 gate | **GO WITH CONDITIONS.** The OpenDOSM data passed the missing-value, duplicate and negative-value checks. Conditions: (1) check tariff rates and categories against official sources before use; (2) validate appliance and billing inputs. |
| Permitted evaluation input | Synthetic households (invented appliances, wattages and daily hours) with kWh calculated by hand using the repo formula (wattage × quantity × hours ÷ 1000), plus short TNB energy-saving tip excerpts as the only context used for ground truth. Tips written by the AI assistant are unverified model output and are not used as ground truth. All test items are in English. No real personal data is used. The Home Energy Calculator reports kWh only; tariff and RM calculations belong to the Estimated Bill Calculator, so no cost figures are used in these tests. Limitations: this is a practice-only alternative and OpenDOSM accuracy was not cross-checked. |
| Required input and output | Input: a JSON of calculated household results, retrieved tip text and a user question. Output: a short plain-text recommendation or answer that uses only the supplied numbers and states when a value is missing. |

**Scope note:** the Topic 4 conditions concern the OpenDOSM dataset and tariff data. They do not block this model-selection task, because the test uses synthetic households and does not depend on verified tariff rates.

## Step A2: Frame build / buy / adopt / adapt

| Decision path | What to assess | Current judgement |
|---|---|---|
| Build | Train a new task-specific or foundation model. Lawful training data, compute and effort differ greatly. | **Exclude.** No lawful training dataset exists for household energy advice, and there is no prediction task to train for. Training would need far more compute and effort than this project can justify. FR3 also forbids AI from replacing the calculation formula, so the model is only needed for wording and advice. |
| Buy / consume | Provider-hosted capability. Check terms, privacy, cost and integration. | **Candidate, with conditions.** A free-tier hosted API is the easiest to integrate and needs no local hardware. Before use, check each provider's terms on data retention and use of inputs for training. Send only non-identifying data (RAI3). A free tier does not mean zero total cost of ownership, because it has rate limits and may change. |
| Adopt | Existing pretrained model without changing weights. Check licence, hosting and capability. | **Candidate.** An open-weight instruction model can run unchanged on the local computer (VS Code) or on Google Colab, which keeps all data local. The trade-off is that a small model may follow instructions less reliably and respond more slowly. The licence must be checked for each model. |
| Adapt | Fine-tune an existing model. Needs a stable gap, governed examples and an evaluation baseline. | **Defer.** There are no governed training examples and no baseline results yet. Prompting (Topic 6) and retrieval of TNB energy-saving tips (Topic 7) are smaller steps and come first. Fine-tuning or LoRA is reconsidered only if a failure persists after those steps. |

**Checkpoint:** the capability needed is grounded text generation, the access is either a free-tier API or a local open-weight model, and the adaptation is none. The least complex path that can meet the requirements is to **buy or adopt an existing model without changing its weights**. The mini evaluation in Part B will decide which of the two is preferred.

## Step A3: Translate requirements into selection criteria

| ID / Requirement / risk | Hard / soft | Evidence needed | Threshold / priority | Verification stage |
|---|---|---|---|---|
| H1 / RAI3 (privacy) | HARD | Provider terms or model card showing how inputs are handled (retention, use for training). For a local model, evidence that no data leaves the notebook. Inspection of the outgoing request. | Only non-identifying data is sent (household results and tips). 0 direct personal identifiers in the test requests. Provider terms that allow this use. Free-tier hosted APIs may use submitted content to improve products and allow human review, so only synthetic, non-identifying data is sent to them (S01)| Before evaluation (terms); checked again on the test requests |
| H2 / FR6 (capability) | HARD | Model card or official documentation showing a text instruction model that accepts a long text or JSON context and returns text. | Text input and text output; instruction-following; context large enough for the household JSON and tip excerpts. | Before evaluation |
| H3 / project access condition | HARD | Official pricing or licence page, dated, showing a free tier or open-weight licence that permits this use. | No purchase required. Free-tier access or local inference only. Licence and terms allow educational use. | Before evaluation |
| H4 / RAI4 (numerical grounding) | HARD (non-negotiable) | Scored outputs on the numeric test items, checked against the hand-calculated values. | Every numerical claim matches the supplied result or is labelled an unavailable estimate. Any invented figure fails the item. | During evaluation |
| S1 / RAI1, RAI2 (task quality) | SOFT | Total rubric score on the 10 test items, including missing-data and out-of-scope items. | Prefer a higher score. | During evaluation |
| S2 / NFR2 (response time) | SOFT | Median latency per call, with the test conditions recorded. | Prefer lower latency. NFR2 sets limits for local calculations only, not for AI responses, so latency is a priority and not a pass/fail rule. | Before / during evaluation |

## Step A4: Compare at least three candidates

### Candidate inventory

| Item | Candidate A | Candidate B | Candidate C |
|---|---|---|---|
| Exact model ID / revision | `gemini-3.8-flash` (Stable) | `gemini-3.5-flash-lite` (Stable) | `Qwen/Qwen2.5-1.5B-Instruct`; revision hash N.V. (to be recorded from the downloaded snapshot at run time) |
| Developer; task; input/output | Google; general text generation and reasoning; text, image, video, audio and PDF in, text out | Google; low-cost, fast text generation; text, image, video, audio and PDF in, text out | Alibaba Qwen team; instruction-following text generation; text in, text out |
| Access path / runtime / provider | Hosted API, Gemini API (Google AI Studio key), free tier | Hosted API, Gemini API (same key), free tier | Open-weight model run locally with Hugging Face `transformers` (VS Code or Colab) |
| Licence and applicable service terms | Gemini API terms. Unpaid services: content may be used to improve Google products and reviewed by humans; do not submit sensitive, confidential or personal information (S01) | Same Gemini API terms (S01) | Apache-2.0 (S06) |
| Official source URL / evidence ID / date checked | S02, S03, S05; see evidence table | S02, S04, S05; see evidence table | S06; see evidence table |

### Evidence sources

| Evidence ID | Source | Purpose | Date checked |
|---|---|---|---|
| S01 | Gemini API Additional Terms of Service, https://ai.google.dev/gemini-api/terms (last updated 2026-04-28) | Data handling on unpaid services | [fill in the date you re-open it] |
| S02 | Gemini API models page, https://ai.google.dev/gemini-api/docs/models (last updated 2026-10-28) | Current model IDs and stable status | [fill in] |
| S03 | Gemini 3.8 Flash model page, https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash | Model ID, modalities, token limits | [fill in] |
| S04 | Gemini 3.5 Flash-Lite model page, https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite | Model ID, modalities, token limits | [fill in] |
| S05 | Gemini API pricing, https://aistudio.google.com/docs/pricing | Free tier and paid prices | [fill in] |
| S06 | Qwen2.5-1.5B-Instruct model card, https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct | Identity, licence, capabilities | [fill in] |
| S07 | Topic 4 Data Quality Assessment (own report) | Gate decision and conditions | N/A |
| S08 | Student's computer specification (self-reported) | Feasibility of local inference | 2026-12-26 |

### Seven engineering axes

| Axis | Candidate A: gemini-3.8-flash | Candidate B: gemini-3.5-flash-lite | Candidate C: Qwen2.5-1.5B-Instruct (local) |
|---|---|---|---|
| Data privacy / provider handling | Free tier: content may be used to improve products and reviewed by humans; do not submit personal information. Acceptable for synthetic data only (S01) | Same as A (S01) | Inference runs on the student's machine; no prompt is sent to a provider. Weights are downloaded once (S06) |
| Lineage / transparency / licence | Proprietary, closed weights; terms in S01; training data not disclosed (N.V.) | Proprietary, closed weights; terms in S01; training data not disclosed (N.V.) | Apache-2.0 open weights with a public model card (S06); training data details not given on the card (N.V.) |
| Performance evidence | N.V. for this task. Missing: task-specific score. Attempt: none yet. Next action: Part B test | N.V. for this task. Next action: Part B test | N.V. for this task. Next action: Part B test, if the machine can run it |
| Functionality required by architecture | Text generation from JSON and text context; context limit 1,048,576 input tokens (S03) | Same capability; 1,048,576 input tokens (S04) | Instruction following and JSON output are listed on the card; the card lists a 32,768-token context (S06) |
| Control / deployment flexibility | Limited control: provider-hosted, version changes are decided by Google (S02) | Limited control, as A (S02) | Full control over weights, settings and hosting |
| Cost / TCO evidence | Free tier available (S05). Paid, per 1M tokens: input $0.75 and output $3.75 until 31 Dec 2026, then $1.50 and $7.50 from 1 Jan 2027 (S05). Free-tier rate limits N.V. | Free tier available (S05). Paid, per 1M tokens: input $0.30, output $2.50 (S05). Rate limits N.V. | No per-token charge. Compute and time on the student's machine; cost N.V. (not measured) |
| Engineering / operational effort | Low: API call with a key stored as an environment variable | Low: same API and key as A | Higher: install `transformers`, download weights, manage speed and memory |

## Step A5: Apply hard filters and shortlist

| Candidate | H1 Privacy (RAI3) | H2 Capability (FR6) | H3 Access / licence | H4 Numerical grounding (RAI4) | Status |
|---|---|---|---|---|---|
| A: gemini-3.8-flash | **Pass, conditional.** Free-tier terms allow Google to use content and have it reviewed by humans, and advise against personal information (S01). Only synthetic, non-identifying test data is sent, so the condition holds for this evaluation. | **Pass.** Text output, 1,048,576-token input limit (S03). Instruction-following quality to be observed in Part B. | **Pass.** Free tier for input and output (S05). Free-tier rate limits N.V. | Pending: measured in Part B | **Eligible for evaluation (synthetic data only)** |
| B: gemini-3.5-flash-lite | **Pass, conditional.** Same terms as A (S01). | **Pass.** Text output, 1,048,576-token input limit (S04). | **Pass.** Free tier for input and output (S05). Rate limits N.V. | Pending: measured in Part B | **Eligible for evaluation (synthetic data only)** |
| C: Qwen2.5-1.5B-Instruct (local) | **Pass.** Inference runs on the student's machine, so no test prompt is sent to a provider (S06). | **Pass.** Model card lists instruction following and JSON output, 32,768-token context (S06). | **Pass for licence and cost** (Apache-2.0, no per-token charge) (S06). **Unresolved for hardware:** the machine has 16 GB RAM and no usable GPU (S08), so CPU speed must be tested. | Pending: measured in Part B | **Eligible, conditional on it running on the student's machine** |

### Shortlist

All three candidates move to Part B. Candidates A and B use the same API key, so at least two eligible models can be run. Candidate C will be run if it works on the student's CPU. If it does not, the attempt and the reason will be recorded and the evaluation will continue with A and B.

### Conditions carried forward

- **Privacy condition:** A and B pass H1 only for synthetic data. Real household data must not be sent to the free tier. Revisit before any real use (see Section 9, revisit triggers).
- **Open items:** free-tier rate limits for A and B (N.V.), and CPU speed for C.
- **H4 is untested.** No candidate has been shown to meet the numerical grounding requirement yet.


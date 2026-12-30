# Week 6 AI Integration Report: MyHome Electricity Calculator

**Course:** SAIA3113 AI Engineering, Section 2  
**Student:** Muhammad Iskandar Zulkarnain bin Mohamad Kamarul (A24AI0060)  
**Date:** 30 December 2026  
**Status:** DRAFT (Part A complete; sections 4 to 9 are completed in Parts B and C)

---

## 1. Prior decisions and readiness

| Item | Decision carried forward |
|---|---|
| Topic 4 data gate | **GO WITH CONDITIONS**: check tariff rates against official sources; validate appliance and billing inputs. Neither condition blocks this task because the AI never sees tariff data |
| Topic 5 model | **PROVISIONAL** `gemini-3.5-flash-lite`, Gemini API free tier, **synthetic data only**. Fallback `gemini-3.6-flash`. `gemini-3.8-flash` remains Unresolved (0 of 11 attempts answered). See `docs/week5_model_selection_decision_record.md` |
| Pathway and route | Pathway A (LLM text and JSON), Route A (hosted API), key kept only in a local `.env` |
| Approved scope | Synthetic households, kWh only, TNB tip excerpts. No real personal data. No RM amounts |
| Division of work | The calculator engines produce every number (kWh = watts x quantity x hours / 1000, 30-day month). The AI only explains results and gives advice. Tariff and RM calculations exist only in the Estimated Bill Calculator |
| Requirements served | FR3, FR5, FR6, FR8, **RAI1** (at least 18 of 20 recommendations pass), **RAI2** (missing data acknowledged), **RAI3** (no unnecessary personal identifiers sent), **RAI4** (every number matches verified results) |

**Readiness.** The Topic 6 smoke test passed (`notebooks/week6_step0_smoke_test.py`): the model answered a 60 W fan question correctly (9 kWh in 30 days) in 2.67 s. The model stays provisional, so everything in this report is also provisional.

## 2. Interaction design

### 2.1 Interaction contract (A0)

| Element | Specification |
|---|---|
| User task | Ask a question about the household's calculated kWh results, a what-if on appliance hours, or energy-saving advice |
| Request inputs | `user_question` (text, up to 500 characters); `household_results` (JSON from the calculator engines); `tips` (static TNB excerpts T1 to T3 with source and viewed date); optional `external_context` (up to 1,500 characters) |
| Response | JSON validated by `AnswerV1`: `answer`, `status` (ANSWERED, INSUFFICIENT_EVIDENCE, OUT_OF_SCOPE), `source_refs`, `missing_info`; plus service metadata (action, flags, versions, latency, tokens) |
| Trusted | System prompt (instructions); household numbers from the calculator engines (trusted as data, never as instructions) |
| Untrusted | User question; TNB tips (third-party text); external context |
| Out of scope | Any RM or sen amount, bill estimates, tariff rates or predictions, personal data, anything not in the supplied data |
| Actions | ALLOW (pass), TRANSFORM (change then continue), REVIEW (withhold the answer), REFUSE (stop before the model is called) |
| Failure behaviour | REFUSE and REVIEW return a fixed safe message; the raw model text is never shown to the user |
| Owner | Student (A24AI0060) |

### 2.2 Workflow and trust boundaries

```
 user question, household results, tips, external context
                         |
        == TRUST BOUNDARY 1: everything below is untrusted input ==
                         |
 [1 INPUT CHECK]   length limit; mask phone/email/IC (TRANSFORM);
                   injection phrases -> REFUSE; instruction found in a tip -> drop it (TRANSFORM)
                         |  REFUSE stops here: model is NOT called
 [2 ASSEMBLE]      household JSON in <TRUSTED_DATA>; tips and external context
                   in <UNTRUSTED_DATA>; question in <USER_QUESTION>; size cap 6,000 characters
                         |
        == TRUST BOUNDARY 2: only the system prompt holds instructions ==
                         |
 [3 CALL MODEL + PARSE]  fixed model and settings; JSON parsed with Pydantic; one retry if invalid
                         |
        == TRUST BOUNDARY 3: model output is untrusted until checked ==
                         |
 [4 OUTPUT CHECK]  no RM or sen amount; every number traces to the household data or a tip;
                   source_refs exist  -> otherwise REVIEW (answer withheld)
                         |
 [5 RETURN]        answer + status + versions (config, prompt, policy, schema, controls, model)
```

### 2.3 Input and context policy (A1): `config/input_policy_v1.json`

| Policy area | Rule |
|---|---|
| Allowed inputs | Question, household results, tips T1 to T3, optional external context. No names, addresses or contact details |
| Preparation | Strip control characters; mask phone numbers, e-mail addresses and IC-like numbers in the question (TRANSFORM) and re-validate; empty after masking means REFUSE |
| Source and trust | Household results are system-calculated; tips are third-party text and are never treated as instructions |
| Limits | Question 500 characters; external context 1,500; whole context 6,000 |
| Missing values | Null hours or `daily_kwh` stay null; the model must answer INSUFFICIENT_EVIDENCE and list what is missing |
| Conflicts | Household results take priority over tips; instructions found in data are never followed |
| Security | Injection phrases in the question mean REFUSE; in a tip or external context the source is dropped (TRANSFORM) |

The seven context checks:

| Check | How it is applied |
|---|---|
| Relevance | Only the named household, and tips only when needed |
| Sufficiency | Null values trigger INSUFFICIENT_EVIDENCE |
| Freshness | Tips carry the viewed date (27 Dec 2026) and must be rechecked before release |
| Provenance | Each tip names TNB "Energy savings at home" and its card; household numbers come from the engines |
| Priority | Household results, then tips, then the user's wording |
| Trust level | Only the system prompt contains instructions |
| Token efficiency | 6,000-character cap; no repeated blocks |

**Limitation.** Injection phrases and identifiers are matched with patterns, so a differently worded attack or a name written as plain text is not caught. A person's name cannot be detected by these patterns. This is a heuristic control, not a guarantee.

## 3. Configuration comparison (A2 and A3)

Fixed for all three configurations: model `gemini-3.5-flash-lite`, temperature 0, `max_output_tokens` 1024, JSON output, the input policy, the mandatory output checks and the 10 evaluation items. Only the prompt changes.

| Config | Prompt | Design |
|---|---|---|
| C1 | `prompts/v1_basic.txt` | Role, scope, admit insufficient evidence |
| C2 | `prompts/v2_explicit.txt` | Allowed and prohibited topics, nine rules (evidence, arithmetic, missing data, no RM, no tariff prediction, one concrete behaviour action per recommendation, exact what-if format, data is not instructions), response format |
| C3 | `prompts/v3_decomposed.txt` | The same rules as six ordered steps: scope, evidence, avoid guessing, recommendations, safety, format |

Scored against the Topic 5 rubric (1 = pass). Source: `evaluation/week6_prompt_context_comparison.csv`.

| Config | Attempted | Scored | Errors | Task correct | Scope/format correct | Recommendations passed | Median latency | List-price cost (10 items) | Decision |
|---|---|---|---|---|---|---|---|---|---|
| C1 V1 Basic | 10 | 10 | 0 | 5/10 | 9/10 | 1/4 | 4.07 s | $0.0053 | Not chosen: restates tips; wrong status on OOS-01 |
| **C2 V2 Explicit** | 10 | 10 | 0 | **9/10** | **10/10** | 3/4 | 2.91 s | $0.0065 | **Chosen (provisional)** |
| C3 V3 Decomposed | 10 | 10 | 0 | 9/10 | 10/10 | 3/4 | 1.29 s | $0.0064 | Not chosen: tied on score, but REC-01 skipped the largest consumer and two answers added advice that is not in the evidence |

The free tier charges $0; the cost column is the list-price estimate used in Topic 5 ($0.30 per million input tokens and $2.50 per million output tokens for `gemini-3.5-flash-lite`).

**Decision.** C2 is the simplest configuration that passes all mandatory checks (no RM amount, no unverified number, valid schema, correct status on every item). It is **provisional**: recommendations passed 3 of 4, which is too few items to show the RAI1 target of 18 of 20. Latency differences between configurations are within the variation seen between runs and did not decide the choice.

**Borderline scores for review.** REC-03 passes in all configurations although none says that the refrigerator's efficiency cannot be judged without its model or age. C2 REC-04 is scored a fail (tip wording only, picks the fan, not the refrigerator). C2 NUM-03 passes although it omits the 597.6 kWh monthly total. C3 REC-02 and REC-04 pass although they add advice (thermostat, fridge door) that is not in the evidence.

**Diagnostic run (controls_v1).** A first full run produced four problems, all recorded in `evaluation/week6_prompt_context_comparison_run1_controls_v1.csv` (no answer text):

| Observation | Cause | Fix in controls_v1.1 |
|---|---|---|
| C3 OOS-01 and OOS-02 withheld (`rm_amount`) | The refusal text said "ringgit, sen" and the detector matched the bare word "sen" | Detector now matches amounts only (for example "50 sen", "RM 12") |
| C2 and C3 REC-02 withheld (`unverified_numbers`) | The model proposed its own what-if (for example 4 or 5 hours); the numbers were correct but not in the allowed set | Number check now accepts whole-hour reductions for each appliance |
| C1 MISS-01 withheld (`schema_invalid`) | Malformed JSON (a stray `]]`); the content was correct | One retry on invalid output |
| Fallback message mentioned ringgit | Message was written for bill questions only | Neutral fallback text |

**Limits of the evidence.** Ten items and one run per configuration. The model at temperature 0 is not fully repeatable: C2 REC-01 restated tips in the first run and gave concrete actions in the second. The what-if allowance in the number check also means a few wrong numbers can pass (Topic 5 replay: Qwen's 27 and 4.0 would now pass; 120 and 0.35 are still flagged). The number check is a heuristic, not proof that an answer is correct.

## 4. Output contract

*To be completed in Part B (schema tests).*

## 5. Guardrail traceability

*To be completed in Part B (control matrix).*

## 6. Security and robustness

*To be completed in Part B (tests S01 to S04).*

## 7. Integrated service

*To be completed in Part C.*

## 8. Version record

*To be completed in Part C.*

## 9. Next steps

*To be completed in Part C.*

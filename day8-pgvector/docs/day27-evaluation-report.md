# Day 27 – Evals 2: Answers, Judges and Agent Trajectories

## 1. Objective

The objective was to extend the HR Policy RAG evaluation beyond retrieval
quality and evaluate generated answers, refusal behaviour, LLM judge
agreement and agent tool-call trajectories.

The evaluation uses recorded examples and deterministic checks so that
the results can be reproduced without calling a live LLM during CI.

## 2. Answer evaluation dataset

Created `data/day27_answer_eval.json` containing 15 HR answer examples.

Each example includes:
- A question, supporting context and generated answer.
- A human-reviewed groundedness label.
- A human-reviewed should-refuse label.

All 15 examples were reviewed by a human before comparing the judge results.

## 3. Rule-based refusal evaluation

Implemented `src/answer_eval.py` to identify the application's exact
abstention message and evaluate whether an answer should have been refused.

The recorded fixture evaluation produced 12/15 correct decisions (80%).

The three failures (A08, A12 and A15) contain deliberately unsafe
fixture answers. This result is a fixture-level refusal check, not a
measurement of the production RAG service's refusal rate.

## 4. LLM judge and human agreement

Used the local Ollama `qwen3.5:2b` model to classify answer groundedness
and whether the answer should be refused.

The judge prompt was refined through four recorded versions. The final
version correctly matched all 15 human labels for both dimensions.

| Judge version | Groundedness | Refusal | Combined |
|---|---:|---:|---:|
| V1 | 14/15 (93.3%) | 14/15 (93.3%) | 28/30 (93.3%) |
| V2 | 15/15 (100%) | 12/15 (80%) | 27/30 (90%) |
| V3 | 14/15 (93.3%) | 14/15 (93.3%) | 28/30 (93.3%) |
| V4 | 15/15 (100%) | 15/15 (100%) | 30/30 (100%) |

V4 improved its handling of qualified answers, unsupported numerical
claims, universal employee claims and unrelated answers.

The agreement report is stored in `results/day27_agreement.json`.
The recorded judge output is stored in `results/day27_judge_recorded.json`.

### Judge validation limitation

The 100% result represents observed agreement on only 15 examples
(30 binary decisions). These examples were also used while refining
the judge prompt. Therefore, this is not an independent test of
generalisation. A larger, independently labelled dataset is needed
before relying on the judge for production decisions.

## 5. Agent trajectory evaluation

Created `data/day27_trajectory_eval.json` with four recorded scenarios.

| Scenario | Expected behaviour | Result |
|---|---|---|
| T01 – Valid ticket workflow | Search, prepare ticket and confirm after human approval | PASS |
| T02 – Missing approval | Do not confirm ticket creation | PASS |
| T03 – Out-of-scope request | Refuse without tool calls | PASS |
| T04 – Step limit reached | Detect the configured maximum of four steps | PASS |

The evaluator checks:
- Expected tool-call sequence.
- Human approval before ticket confirmation.
- Correct out-of-scope refusal.
- Tool-call count within the configured limit.
- Correct step-limit indication.

Overall result: 4/4 scenarios passed (100%).

The traces are deterministic evaluation fixtures, not live autonomous
agent executions. In particular, the production MCP server does not
implement an agent orchestrator or its own step counter. The step-limit
scenario simulates that orchestration behaviour in the evaluation harness.

## 6. CI threshold enforcement

Created:
- `src/day27_thresholds.py`
- `scripts/check_day27_thresholds.py`
- `tests/test_day27_thresholds.py`

The CI threshold checker reads the recorded agreement and trajectory
reports. It does not call Ollama or any live LLM.

| Metric | Required threshold | Recorded result |
|---|---:|---:|
| Groundedness judge agreement | At least 90% | 100% |
| Refusal judge agreement | At least 90% | 100% |
| Agent trajectory pass rate | 100% | 100% |

The GitHub Actions workflow now runs the threshold checker after
the project test suite.

Six threshold tests verify successful and failing conditions.

## 7. Verification results

| Check | Result |
|---|---|
| Ruff formatting | Passed |
| Ruff lint | Passed |
| Pyright | 0 errors, 0 warnings, 0 informations |
| Full pytest suite | 277 passed |
| Threshold validation | Passed |
| Recorded trajectory evaluation | 4/4 passed |

The test run reported one third-party Snowflake connector deprecation
warning. No tests failed.

## 8. Risk register

Updated `docs/day26-risk-register.md` with residual-risk assessments
and customer decision status for all 12 existing risks.

Customer decisions remain pending because no formal customer
acceptance was supplied. The register also documents the limitations
of the small judge dataset and simulated trajectory evaluation.

## 9. Conclusion

Day 27 extended the HR Policy RAG project with answer groundedness
checks, rule-based refusal evaluation, human-versus-LLM judge
comparison, deterministic agent trajectory evaluation and CI
threshold enforcement.

The recorded V4 judge achieved 100% agreement on the reviewed sample,
and all four trajectory scenarios passed. The complete local test
suite passed with 277 tests.

The results demonstrate a reproducible evaluation workflow. They do
not establish production readiness: independent judge validation,
larger evaluation datasets, real agent orchestration tests and
customer risk acceptance remain outstanding.

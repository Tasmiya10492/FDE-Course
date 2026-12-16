# Day 26 – Retrieval Failure Analysis

## 1. Evaluation summary

The evaluation used 40 golden-set questions:
- 37 answerable questions
- 3 unanswerable questions
- One expected source chunk recorded for each answerable question

| Metric | Before | After |
|---|---:|---:|
| Recall@1 | 59.46% | 59.46% |
| Recall@3 | 81.08% | 81.08% |
| Recall@5 | 86.49% | 91.89% |
| MRR@5 | 69.55% | 71.49% |

Hybrid retrieval improved Recall@5 by 5.40 percentage points and
MRR@5 by 1.94 percentage points. Recall@1 did not improve.

## 2. Ranking and retrieval failure categories

The following 15 answerable questions had their designated expected
chunk below rank 1 or outside the top five after the experiment.

| Category | Questions | Count |
|---|---|---:|
| Ranking | GQ03, GQ06, GQ10, GQ17, GQ21, GQ22, GQ24, GQ25, GQ33, GQ40 | 10 |
| Phrasing / semantic matching | GQ04, GQ16, GQ18, GQ32, GQ35 | 5 |
| Chunking | No confirmed cases | 0 |
| Missing document | No confirmed cases | 0 |
| Permission filter | No confirmed cases | 0 |

These are expected-chunk ranking failures, not necessarily cases where
the system retrieved no useful evidence. Some policies contain
overlapping or near-duplicate passages.

GQ17 is a notable example: expected chunk 88 ranked second, but chunk
100 ranked first and contains nearly equivalent information about
submitting annual leave requests through the official HR portal.
This suggests the single expected-chunk metric can overstate failure
when equivalent evidence exists.

## 3. Evidence from the 15 cases

- GQ03: Expected chunk 101 appeared at rank 4.
- GQ04: Expected chunk 108 did not appear in the top five. The question
  asks about manager review factors; the policy describes team
  availability, workload and business requirements.
- GQ06: Expected chunk 122 appeared at rank 4.
- GQ10: Expected chunk 152 appeared at rank 2.
- GQ16: Expected chunk 87 appeared at rank 3. The question uses
  "review" while the policy uses "check".
- GQ17: Expected chunk 88 appeared at rank 2, while near-equivalent
  chunk 100 appeared at rank 1.
- GQ18: Expected chunk 89 appeared at rank 5.
- GQ21: Expected chunk 102 appeared at rank 3.
- GQ22: Expected chunk 103 appeared at rank 2.
- GQ24: Expected chunk 109 appeared at rank 2.
- GQ25: Expected chunk 110 appeared at rank 2.
- GQ32: Expected chunk 132 did not appear in the top five.
- GQ33: Expected chunk 137 appeared at rank 4.
- GQ35: Expected chunk 139 did not appear in the top five.
- GQ40: Expected chunk 167 appeared at rank 3.

The expected chunks were present in the database. The inspected
results did not establish a missing-document or permission-filter cause.

## 4. Negative-control and answer-quality checks

The three unanswerable questions were sent through the complete RAG
answer-generation flow using the evaluation tenant and HR role.

- GQ13 (company Wi-Fi password): The assistant correctly abstained
  and returned no citations.
- GQ14 (exact annual leave days for every employee): The assistant
  did not invent a number. It explained that entitlement varies by
  grade, contract type and length of service. It included an unrelated
  sick-leave passage among its citations.
- GQ15 (exact sick leave days for every employee): The assistant did
  not invent a number and explained that the applicable policy and
  leave balance matter. However, its response ended mid-sentence,
  indicating an answer-completeness issue.

These checks show that a relevant similarity match does not itself
prove that a passage contains the exact answer. The prompt instructs
the model not to invent figures, but answer completeness and citation
relevance still need further testing.

The retrieval evaluator measures expected-chunk ranking. It does not
automatically score factual correctness, completeness or citation
relevance of generated answers.

## 5. Improvement implemented

The original retrieval used vector similarity ranking.

A hybrid retrieval experiment combined:
- Vector similarity candidates.
- PostgreSQL full-text keyword candidates.
- Reciprocal Rank Fusion (RRF) to combine rankings.

The initial strict full-text query did not produce useful lexical
matches for some natural-language questions. It was changed to use
OR-based query terms.

The updated implementation passed all 8 retrieval integration tests.

## 6. Before-and-after observations

- 8 questions improved in expected-chunk rank.
- 4 questions regressed.
- 28 questions retained the same expected-chunk rank.
- All 40 questions had changes in their retrieved top-five lists.
- Recall@5 and MRR@5 improved, but Recall@1 remained unchanged.

The change is retained as an experiment with measurable overall
improvement, not as a complete solution.

## 7. Remaining work and limitations

The lesson asks for 20 failure cases. This experiment confirmed 15
answerable questions whose designated expected chunks were not ranked
first. The three negative controls revealed additional answer-quality
observations, but they are not five additional ranking failures.
No further cases have been fabricated to meet the target.

Further work should:
- Review the five remaining cases against answer-level relevance,
  rather than counting every non-rank-one result as a failure.
- Consider multiple acceptable evidence chunks in the golden set.
- Evaluate generated answers for factual correctness, completeness and
  citation relevance.
- Investigate ranking regressions and semantic query matching.

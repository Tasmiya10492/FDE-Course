# Day 21 – Support Process Baseline

## 1. Purpose

Establish the current support-process baseline using the supplied synthetic dataset of 240 support cases.

## 2. Source files

| Source | Information used |
|---|---|
| support_case_file/README.md | Invented-data description and assumed handling cost of ₹600/hour |
| support_case_file/cases.csv | 240 support records, handling minutes, error flags and rework minutes |

Reporting period: 1 September 2026 to 23 September 2026 (23 calendar days, based on opened dates).

## 3. Baseline calculations

| Metric | Calculation | Result |
|---|---|---:|
| Total cases | CSV record count | 240 |
| Total handling time | Sum of minutes_spent | 7,232 minutes |
| Average handling time per case | 7,232 / 240 | 30.13 minutes |
| Average cases per week | 240 / 23 × 7 | 73.04 cases |
| Cases with errors | Count of had_error = yes | 23 |
| Error rate | 23 / 240 × 100 | 9.58% |
| Total rework time | Sum of rework_minutes | 672 minutes |
| Average rework per case | 672 / 240 | 2.80 minutes |
| Total time including rework | 7,232 + 672 | 7,904 minutes |
| Average total time including rework | 7,904 / 240 | 32.93 minutes |

## 4. Cost calculations

Assumed agent handling cost: ₹600 per hour.

| Metric | Calculation | Result |
|---|---|---:|
| Handling cost per case | 30.1333 / 60 × 600 | ₹301.33 |
| Total handling cost | 7,232 / 60 × 600 | ₹72,320.00 |
| Weekly handling cost | 72,320 / 23 × 7 | ₹22,010.43 |
| Cost per case including rework | 32.9333 / 60 × 600 | ₹329.33 |
| Total cost including rework | 7,904 / 60 × 600 | ₹79,040.00 |
| Weekly cost including rework | 79,040 / 23 × 7 | ₹24,055.65 |

## 5. Source and assumptions

- Case count, handling time, error flags and rework time come from cases.csv.
- The ₹600 hourly cost assumption comes from README.md.
- Weekly figures are averages calculated by normalising the 23-calendar-day dataset to seven days.
- Rework is added separately to handling time for the inclusive cost calculation.
- The dataset contains invented support cases and should not be treated as actual business performance.
- Error rate is calculated from the had_error field, not inferred from rework minutes.

## 6. Baseline summary

The existing process handles approximately 73 cases per week.

Average handling time is approximately 30.13 minutes per case, with an error rate of 9.58%.

The estimated weekly handling cost is ₹22,010.43, increasing to ₹24,055.65 when recorded rework time is included.

These figures provide a baseline for evaluating potential improvements from the Knowledge Assistant.

## 7. Day 21 status

- MCP server: Implemented and tested.
- MCP threat notes: Created.
- Coding-agent safe-use notes: Created.
- Support-process baseline: Calculated and documented.
- Mentor safe-use session sign-off: Pending.

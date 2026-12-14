# Day 23 – Consulting ROI Model

## 1. Objective

Estimate the financial impact of introducing governed MCP access to approved warehouse information, compared with the existing manual reporting process.

**Important:** The figures below are illustrative assumptions for the proof of concept. They are not measured client results.

## 2. Illustrative assumptions

| Input | Assumption |
|---|---:|
| Analysts involved | 3 |
| Manual reporting effort per analyst | 4 hours/week |
| Reporting effort after MCP | 1.5 hours/week |
| Blended analyst cost | ₹800/hour |
| Working weeks per year | 52 |
| One-time implementation/build cost | ₹1,50,000 |
| Annual infrastructure, maintenance and support cost | ₹60,000 |

## 3. Annual cost before MCP

Formula:

`Analysts × hours per week × hourly cost × weeks per year`

Calculation:

`3 × 4 × ₹800 × 52 = ₹4,99,200`

**Annual manual reporting cost: ₹4,99,200**

## 4. Annual cost after MCP

Remaining analyst effort:

`3 × 1.5 × ₹800 × 52 = ₹1,87,200`

Add annual running cost:

`₹1,87,200 + ₹60,000 = ₹2,47,200`

**Annual operating cost after MCP: ₹2,47,200**

## 5. Savings and payback

| Metric | Amount |
|---|---:|
| Annual cost before MCP | ₹4,99,200 |
| Annual operating cost after MCP | ₹2,47,200 |
| Annual net operating savings | ₹2,52,000 |
| One-time build cost | ₹1,50,000 |
| First-year total cost after MCP, including build | ₹3,97,200 |
| First-year net benefit | ₹1,02,000 |

Payback formula:

`Build cost ÷ (Annual net operating savings ÷ 12)`

Calculation:

`₹1,50,000 ÷ (₹2,52,000 ÷ 12) = 7.14 months`

**Illustrative payback period: approximately 7.1 months.**

First-year ROI formula:

`(Annual net operating savings - Build cost) ÷ Build cost × 100`

Calculation:

`(₹2,52,000 - ₹1,50,000) ÷ ₹1,50,000 × 100 = 68%`

**Illustrative first-year ROI: 68%.**

## 6. Before-and-after comparison

| Measure | Before MCP | After MCP |
|---|---:|---:|
| Analyst reporting effort per week | 12 hours | 4.5 hours |
| Annual analyst reporting cost | ₹4,99,200 | ₹1,87,200 |
| Annual running cost | Not included | ₹60,000 |
| Annual operating cost | ₹4,99,200 | ₹2,47,200 |

The model assumes the reporting workload remains constant throughout the year.

## 7. Business value beyond cost savings

- Approved query templates reduce unrestricted warehouse access.
- Role-based authorization helps enforce data access boundaries.
- User-scoped caching can reduce repeated query execution.
- Audit events improve accountability and traceability.
- A common MCP interface can simplify access to approved warehouse information.

These are expected design benefits, not yet measured production outcomes.

## 8. Risks and validation

Before presenting this model as a client ROI:

1. Confirm actual analyst count and reporting hours.
2. Confirm the client's blended hourly cost.
3. Estimate implementation cost using the agreed project scope.
4. Confirm warehouse, infrastructure, support and maintenance costs.
5. Measure actual time saved during a pilot.
6. Recalculate payback using measured results.

The model excludes taxes, financing costs, discount rates and any additional licensing charges not included in the assumptions.

## 9. Conclusion

Under the illustrative assumptions, governed MCP access reduces annual operating costs by ₹2,52,000. With an estimated one-time build cost of ₹1,50,000, the simple payback period is approximately 7.1 months.

The figures must be replaced with validated client inputs before being used in a consulting proposal.

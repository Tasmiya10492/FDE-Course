# Day 33 - Service Level Indicators (SLIs)

These are proposed operational targets for the HR Policy Assistant.

| SLI | What it measures | Target | Alert threshold |
|---|---|---|---|
| Latency | Time taken to complete an assistant request | P95 below 5 seconds | P95 above 5 seconds for 5 minutes |
| Error rate | Percentage of requests returning errors | Below 1% | Above 2% for 5 minutes |
| Groundedness failures | Percentage of evaluated answers that are unsupported by retrieved policy evidence | Below 5% | Above 5% for 15 minutes |

## Measurement notes

1. Latency is measured from request start to response completion.
2. Error rate is failed requests divided by total requests.
3. Groundedness failures are unsupported answers divided by evaluated answers.
4. These are proposed thresholds, not measured production results.

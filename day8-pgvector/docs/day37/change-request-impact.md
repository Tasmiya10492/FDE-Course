# Day 37 — Late Change Request Impact Assessment

**Exercise type:** Simulated client change request  
**Date:** 31 December 2026

## 1. Client request

"Can you change the system so that it automatically removes customer information from messages instead of blocking the entire message?"

This is a simulated request for the Day 37 exercise, not an actual client instruction.

## 2. Impact assessment

| Area | Assessment |
|---|---|
| Scope | Adds automatic detection, removal and replacement of sensitive information. This is outside the current whole-message-blocking scope. |
| Time | Additional design, implementation, testing and evaluation are required. A reliable estimate needs further technical scoping. |
| Risk | Incorrect redaction could leave sensitive information in a message or remove important context. |
| Cost | Additional effort and testing may increase cost. No cost estimate is available yet. |
| Quality | Redaction needs its own test cases, including multiple sensitive-data formats, partial matches and false positives. |

## 3. Options

### Option A — Defer to the next phase

Keep whole-message blocking for the current pilot scope. Design and evaluate automatic redaction separately in a later phase.

**Benefits:** Protects the current scope and avoids introducing an untested privacy feature into the pilot.

### Option B — Include it this week by moving another item out

Re-scope the current work, identify an existing deliverable to defer or remove, and agree a revised timeline and quality checks before implementation.

**Benefits:** Addresses the request sooner, but requires an explicit trade-off and revised agreement.

## 4. Recommendation

Recommend Option A: defer automatic redaction to the next phase.

The current prototype blocks the entire message when sensitive information is detected. The supplied synthetic evaluation recorded 30 true positives, zero false negatives, 10 true negatives and zero false positives. These results do not prove that automatic redaction would be safe.

Automatic redaction should not be introduced without separate design, implementation, security review and evaluation.

## 5. Client decision

**Selected option:** Pending client decision.

**Decision-maker:** Not yet identified.

**Date confirmed:** Pending.

No change will be implemented until the scope and decision are agreed.

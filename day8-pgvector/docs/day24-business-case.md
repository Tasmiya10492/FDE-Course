# Day 24 — Business Case: Governed Data Intake and PII Protection

## Problem
Manual CSV intake and ungoverned handling of personal information create
risks of invalid records, duplicate data, accidental PII exposure, and
unclear data retention.

## Proposed solution
Implement a governed intake and privacy layer that:
- Validates order IDs, emails, dates, amounts, and statuses.
- Separates valid orders from rejected records.
- Masks email addresses and phone numbers in rejected-row evidence.
- Prevents duplicate inserts through database uniqueness constraints.
- Redacts PII from RAG inputs, model outputs, and application logs.
- Records pseudonymous audit metadata.
- Provides a 30-day conversation-retention cleanup demonstration.

## Illustrative cost assumptions
- Initial implementation effort: ₹1,50,000.
- Three analysts currently spend approximately 4 hours per week each
  on the relevant manual work.
- Target effort after automation: 1.5 hours per analyst per week.
- Assumed analyst cost: ₹800 per hour.

## Expected benefit
Potential time saved:
3 analysts × 2.5 hours/week = 7.5 hours/week.

Illustrative annual value:
7.5 × 52 × ₹800 = ₹3,12,000.

Simple payback:
₹1,50,000 ÷ (₹3,12,000 / 12) = approximately 5.8 months.

These are planning assumptions, not measured production savings.
Actual benefits depend on adoption, exception handling, and operating costs.

## Risks and mitigations
- **Incorrect validation:** Maintain automated tests for each validation rule.
- **PII exposure:** Mask rejected data and redact application logs.
- **Duplicate records:** Normalize IDs and use database uniqueness constraints.
- **Retention gaps:** Current cleanup demonstration targets the dedicated
  conversation_records table; production persistence integration remains
  necessary.
- **Model/provider exposure:** Document configured endpoints and verify
  provider data-handling terms before production use.

## Evidence from the implementation
- 400 synthetic CSV rows processed.
- 303 unique orders loaded.
- 62 rejected rows recorded.
- 35 duplicate rows skipped during the first run.
- Second run inserted zero new records.
- No unmasked email or phone values found in rejected-row records.
- Six loader validation and masking tests passed.

## Ask
Approve a controlled pilot using synthetic data first, followed by a
security and privacy review before any production personal data is processed.

# C2 — Staff Chat Access Decision Memo

## Decision

Build a small staff-chat access-control and message-protection layer using the existing HR Policy Assistant as the technical foundation.

## What we will build

- Eligibility checks for employees, managers and contractors.
- Inclusive contractor expiry-date validation.
- Default-deny behaviour for interns, unknown users and expired contractors.
- Customer-data detection before the AI model is called.
- Whole-message blocking when customer information is detected.
- Automated tests for allowed, denied and message-blocking cases.
- Evaluation using the synthetic C2 pilot data.
- Basic audit outcomes without storing sensitive message content.

## What we will not build

- Automatic redaction of customer information.
- A complete replacement for the existing HR Policy Assistant.
- Real customer-data processing during development or evaluation.
- New role permissions not defined in the C2 access rules.
- An unrestricted company-wide production rollout.
- Model training using staff messages.

## Why this approach

The client requires controlled access to staff chat and protection against customer-data disclosure. Checking identity eligibility and message content before model execution addresses both requirements.

Blocking the entire message is simpler to verify and safer for the initial pilot than automatically modifying sensitive content.

The limited two-week pilot with 10 authorized users allows the client to evaluate the controls before considering a wider rollout.

## Approval

Decision owner: _________________________

Signature: _____________________________

Date: __________________________________

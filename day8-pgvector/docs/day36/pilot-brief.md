# C2 — Staff Chat Access Pilot Brief

**Client:** IT Director, mid-sized company
**Pilot duration:** Two weeks
**Pilot users:** 10 authorized staff members
**Status:** Draft — pending mentor/client sign-off

## Part 1 — Problem and users

The client wants to make staff chat available only to eligible users and prevent customer information from being submitted to the chatbot.

The intended users are employees, managers and eligible contractors. Interns must not access the staff-chat application. Contractors may access it only through their expiry date, inclusive. Unknown users and expired contractors must be denied.

## Part 2 — Proposed scope, controls and risks

The pilot will implement two security checks before any message reaches the AI model:

1. Verify the user's eligibility using the supplied user list and access rules.
2. Inspect the submitted message for customer information.

If the user is not eligible, access is denied. If customer information is detected, the entire message is blocked. The system will not automatically redact the message or send it to the AI model.

The supplied test data indicates that customer information includes email addresses, phone numbers, payment-card numbers, identity values and residential addresses, particularly when associated with customer names.

Key risks include missed sensitive information, false-positive blocking, incorrect contractor expiry handling and exposure of message content through logs. The pilot will use synthetic data, default-deny access decisions and privacy-conscious logging.

## Part 3 — Pilot measures and approval

The pilot will run for two weeks with 10 authorized users.

Success criteria:

- Access-control decision accuracy: 100% on the labeled access test cases.
- Customer-data detection recall: 100% on the labeled sensitive-message test cases.
- Safe-message acceptance rate: at least 95% on the labeled safe-message test cases.

The evaluation will report the numerator and denominator for each measure.

**Approval**

Client/mentor name: ____________________

Signature: _____________________________

Date: __________________________________

Approved scope or comments: _____________

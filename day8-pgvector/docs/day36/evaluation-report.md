# Day 36 — Staff Chat Evaluation Report

## 1. Access-control evaluation

- Dataset: 24 access requests
- Allowed requests: 13
- Denied requests: 11
- Unknown users: denied
- Contractor expiry: expiry date is inclusive
- Missing or invalid expiry: denied

## 2. Sensitive-data detection evaluation

- Dataset: 40 synthetic chat messages
- Labeled sensitive: 30
- Labeled safe: 10
- True positives: 30
- False negatives: 0
- True negatives: 10
- False positives: 0
- Detection recall: 100%
- Safe-message acceptance: 100%

Both message-protection targets were achieved on the supplied synthetic dataset.

## 3. Automated tests

- Staff access tests: 11 passed
- Message guard tests: 13 passed
- Staff Chat service tests: 2 passed
- Combined: 26 passed
- Ruff checks: passed
- Formatting checks: passed

## 4. Important limitations

- Results apply only to the supplied synthetic dataset.
- They do not establish universal detection accuracy.
- Real staff login-account mapping has not been supplied or approved.
- Live Staff Chat endpoint integration remains disabled.
- The prototype service uses a fixed tenant and role and must not be exposed as a production endpoint.
- No real customer data was used for evaluation.

## 5. Recommendation

Proceed with a controlled pilot only after the client approves the mapping between the 10 authorized pilot users and their existing application login accounts, and the authentication and authorization integration is independently tested.

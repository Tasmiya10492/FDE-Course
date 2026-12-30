# Day 36 — Staff Chat Access and Message Protection

## 1. Objective

Build a prototype to control Staff Chat access and prevent messages containing sensitive customer data from reaching AI processing.

## 2. Implementation

- `src/staff_chat_access.py`: checks staff eligibility and contractor expiry.
- `src/staff_chat_guard.py`: detects sensitive customer data and blocks entire messages.
- `src/staff_chat_service.py`: checks message safety before calling the RAG service.
- `scripts/evaluate_day36_access.py`: evaluates access requests.
- `scripts/evaluate_day36_pii.py`: evaluates sensitive-data detection.
- `tests/test_day36_staff_access.py`: access-control tests.
- `tests/test_day36_message_guard.py`: message-protection tests.
- `tests/test_day36_staff_chat_service.py`: verifies blocked messages never reach RAG.

## 3. Evaluation

See `evaluation-report.md`.

Results on the supplied synthetic datasets:
- Access requests: 13 allowed, 11 denied.
- Sensitive-data detection recall: 100%.
- Safe-message acceptance: 100%.
- Automated tests: 26 passed.

These results apply only to the supplied datasets.

## 4. Demo

Run the relevant tests:

    PYTHONPATH="$PWD" uv run pytest -q \
      tests/test_day36_staff_access.py \
      tests/test_day36_message_guard.py \
      tests/test_day36_staff_chat_service.py

Run access evaluation:

    DATA="/mnt/c/Users/tasmiya.ustad/Downloads/c02-staff-chat-access/data"

    PYTHONPATH="$PWD" uv run python scripts/evaluate_day36_access.py \
      "$DATA/access_rules.json" \
      "$DATA/users.csv" \
      "$DATA/access_requests.csv"

Run message evaluation:

    PYTHONPATH="$PWD" uv run python scripts/evaluate_day36_pii.py \
      "$DATA/chat_messages.jsonl"

## 5. Risks and limitations

- Detection results do not guarantee detection of every possible sensitive-data format.
- Evaluation uses synthetic examples, not live customer messages.
- The approved mapping between the 10 pilot users and application login accounts has not been supplied.
- The prototype service uses a fixed tenant and role.
- No live Staff Chat endpoint or production access integration is enabled.
- Do not expose this prototype to real users until authentication, authorization, and account mapping are implemented and tested.

## 6. Rollback

The prototype is isolated from existing HR Policy RAG endpoints.

Remove only the Day 36 prototype files from the branch to roll back. Do not remove or modify the existing HR PII guard or shared RAG service.

## 7. Pilot handover

Before a 10-user, two-week pilot:

1. Obtain client-approved mapping of pilot user IDs to application accounts.
2. Implement server-side authentication and role/expiry authorization.
3. Verify sensitive messages are blocked before retrieval and model calls.
4. Test access denial, contractor expiry, and audit logging.
5. Obtain client approval before enabling the pilot.

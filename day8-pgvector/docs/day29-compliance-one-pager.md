# Day 29 — AI Governance and Compliance Assessment

**System:** HR Policy RAG Assistant  
**Assessment date:** 18 December 2026  
**Assessment type:** Preliminary engineering assessment, not legal advice.

## 1. System purpose and scope

The application retrieves approved HR policy documents and generates
answers with citations. It applies role-based access control, tenant
isolation, input and output guardrails, PII redaction, quotas, a circuit
breaker, an emergency kill switch, and audit logging.

The assistant is intended to provide policy information. It must not
make hiring, promotion, termination, performance-rating, or other
employment decisions.

## 2. EU AI Act

The current policy-question-answering use case does not, by itself,
appear to be an employment decision system listed in Annex III.
However, classification depends on the system's actual intended purpose
and how it is deployed.

If the system is extended to screen candidates, evaluate workers,
influence promotion or termination, allocate tasks based on personal
traits, or monitor worker performance, a high-risk assessment is
required.

The AI Act's Annex III high-risk requirements are scheduled to apply
from 2 December 2027 under the amended timeline. AI literacy and other
provisions have earlier application dates.

**Controls and actions:**
- Keep the assistant limited to policy information.
- Require human review for consequential HR decisions.
- Document intended purpose, system limitations, and changes.
- Reassess classification before adding employment decision features.
- Train users to understand AI limitations.

## 3. GDPR principles

Where GDPR applies, the organisation should establish and document
a lawful basis and follow these principles:

- Purpose limitation: use employee information only for defined,
  legitimate purposes.
- Data minimisation: collect and retrieve only necessary information.
- Accuracy: use approved, current HR documents and correct errors.
- Storage limitation: apply retention periods and secure deletion.
- Integrity and confidentiality: enforce tenant and role permissions,
  PII protection, and secure access.
- Transparency and accountability: explain the assistant's purpose,
  maintain audit evidence, and support applicable data-subject rights.

Assess whether a Data Protection Impact Assessment is required before
higher-risk processing.

## 4. India DPDP Act and Rules

The Digital Personal Data Protection Act, 2023 and Digital Personal
Data Protection Rules, 2025 have phased commencement dates.

As of this assessment date, the notification provides that several
substantive provisions of the Act and Rules 3, 5–16, 22 and 23 are
scheduled to commence 18 months after publication in November 2025.
Rule 4 and certain Act provisions have earlier one-year commencement
dates. Other provisions commenced upon publication.

**Controls and actions:**
- Track the phased commencement dates and applicable obligations.
- Provide appropriate notices and identify the lawful basis for
  processing under the applicable framework.
- Apply reasonable security safeguards and incident-response
  procedures.
- Define retention and erasure processes.
- Establish grievance handling and support applicable individual
  rights.

Obtain legal review of the organisation's role and obligations before
production deployment.

## 5. Copyright, licensing, and data provenance

- Ingest only HR documents the organisation is authorised to use.
- Record document owner, source, version, and licence or permission.
- Respect third-party copyright and contractual restrictions.
- Review model and embedding-model licences before commercial use.
- Do not assume that access to a document grants permission to
  reproduce or use it for model training.

## 6. Bias, fairness, and human oversight

- Do not use generated answers to rank or evaluate employees.
- Test retrieval and answer quality across relevant languages and
  different employee groups.
- Review incorrect, incomplete, or inconsistent answers.
- Provide a route to HR for clarification and escalation.
- Monitor changes in source documents and model behaviour.

## 7. Engineering safeguards and remaining risks

| Area | Current safeguard | Remaining action |
|---|---|---|
| Prompt injection | Input guardrails and untrusted-document instructions | Continue adversarial testing |
| Output safety | Output validation and PII redaction | Confirm frontend safely escapes output |
| Runaway execution | Per-run quotas and circuit breaker | Use shared state for multi-worker deployment |
| Emergency response | In-process kill switch | Use centrally managed control in production |
| Access control | Tenant and role checks; approved warehouse query | Review permissions whenever tools are added |
| Auditability | Audit event writer and append-only migration | Restrict database administrator access |
| Data protection | PII guard and retention migration | Validate notices, lawful basis, and deletion workflows |

## 8. Overall assessment

The current design includes useful engineering safeguards, but these
controls do not establish legal compliance by themselves. Before
production, obtain privacy and legal review, validate operational
controls, test access boundaries, and document accountability,
retention, incident response, and human oversight.

**Conclusion:** Suitable as a controlled HR policy information
prototype, subject to the limitations and actions above.

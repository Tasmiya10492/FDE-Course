# Day 27 – HR Policy RAG Pilot Risk Register

## Project context

This register tracks risks associated with piloting the HR Policy RAG
application. Likelihood and impact are qualitative assessments.
Residual risk describes what remains after the proposed mitigation.

| ID | Risk | Likelihood | Impact | Owner | Mitigation | Residual risk | Customer decision |
|---|---|---|---|---|---|---|---|
| R01 | Incorrect HR policy answer may mislead an employee. | High | High | AI Engineer | Evaluate answers against approved policies; abstain when evidence is insufficient. | A plausible but incorrect answer may still pass automated evaluation. Human HR review remains necessary for consequential decisions. | Pending customer decision on acceptable answer-quality risk. |
| R02 | HR policy documents may be outdated. | Medium | High | HR Owner | Establish document ownership, review dates and an update process. | An outdated document may remain available until the next review or update. | Pending customer decision on document review frequency and ownership. |
| R03 | Confidential employee information may be exposed. | Medium | High | Security Lead | Enforce tenant isolation, access controls and sensitive-data redaction. | Configuration errors or unexpected data flows may still expose sensitive information. | Pending customer security and privacy approval. |
| R04 | Incorrect role permissions may expose restricted information. | Medium | High | Security Lead | Test role-based access and review permission changes. | New roles or permission changes may introduce untested access paths. | Pending customer approval of the access-control model. |
| R05 | Poor retrieval accuracy may return irrelevant policy chunks. | High | High | AI Engineer | Maintain a golden set and monitor Recall@K and MRR. | The evaluation set may not represent every real employee question. | Pending customer acceptance of retrieval-quality targets. |
| R06 | The language model may generate unsupported information. | Medium | High | AI Engineer | Require grounded answers, source references and abstention for unsupported questions. | The judge may miss unsupported claims; its 15-example validation set is small and prompt-refined. | Pending customer approval of answer-quality controls and human escalation. |
| R07 | PostgreSQL database outage may interrupt the service. | Medium | High | DevOps Engineer | Monitor database health, maintain backups and document recovery procedures. | An outage or failed recovery may still cause service interruption or data loss. | Pending customer approval of availability and recovery targets. |
| R08 | Slow retrieval or model responses may frustrate users. | Medium | Medium | DevOps Engineer | Monitor latency, optimise queries and establish response-time targets. | Model or infrastructure load may cause unpredictable response times. | Pending customer approval of response-time expectations. |
| R09 | Ollama or the embedding model may become unavailable. | Medium | Medium | AI Engineer | Monitor model availability and document restart and recovery steps. | Model failure may prevent answer generation until service is restored. | Pending customer acceptance of model-dependency and recovery arrangements. |
| R10 | Audit logs may accidentally contain sensitive employee data. | Medium | High | Security Lead | Redact personal information and restrict audit-log access. | Redaction gaps or unexpected fields may still expose sensitive information. | Pending customer privacy and audit-retention approval. |
| R11 | Employees may treat AI responses as final HR decisions. | Medium | Medium | HR Owner | Display appropriate disclaimers and direct employees to HR for confirmation. | Employees may still rely on an answer without contacting HR. | Pending customer approval of disclaimers and escalation policy. |
| R12 | Policy updates may cause retrieval regressions. | High | Medium | QA Engineer | Run the golden-set regression evaluation after document or model changes. | The golden set may not cover every regression or newly introduced policy topic. | Pending customer approval of regression thresholds and release process. |

## Day 27 evaluation controls

- Human-reviewed answer labels are compared with recorded LLM judge decisions.
- The current judge agreement is 100% on 15 reviewed examples for both
  groundedness and refusal classification.
- This is observed agreement on a small set used during prompt refinement,
  not independent validation or a guarantee of future accuracy.
- Agent trajectory evaluation checks tool-call order, explicit human approval,
  out-of-scope refusal and step-limit behaviour.
- Four recorded scenarios currently pass. The step-limit scenario is a
  simulated trace; the production MCP server does not implement an agent
  orchestrator or its own step counter.
- CI replays recorded evaluation results and enforces the agreed thresholds.
  It does not call a live LLM.

## Risk review and pilot controls

- Review this register with HR, Security, Engineering and Operations before
  pilot launch.
- Assign a named individual to each owner role.
- Reassess likelihood, impact and residual risk during the pilot.
- Obtain explicit customer decisions for risks marked pending.
- Do not launch the pilot until high-impact security and answer-quality risks
  have appropriate controls and stakeholder approval.

## Assessment note

Likelihood, impact and residual-risk assessments are initial qualitative
estimates. Customer decisions have not been obtained and are therefore
marked pending. These assessments should be validated with project
stakeholders before pilot launch.

# Day 26 – HR Policy RAG Pilot Risk Register

## Project context

This register identifies risks associated with piloting the HR Policy
RAG application. Likelihood and impact are qualitative assessments.

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R01 | Incorrect HR policy answer may mislead an employee. | High | High | AI Engineer | Evaluate answers against approved policies; abstain when evidence is insufficient. |
| R02 | HR policy documents may be outdated. | Medium | High | HR Owner | Establish document ownership, review dates and an update process. |
| R03 | Confidential employee information may be exposed. | Medium | High | Security Lead | Enforce tenant isolation, access controls and sensitive-data redaction. |
| R04 | Incorrect role permissions may expose restricted information. | Medium | High | Security Lead | Test role-based access and review permission changes. |
| R05 | Poor retrieval accuracy may return irrelevant policy chunks. | High | High | AI Engineer | Maintain a golden set and monitor Recall@K and MRR. |
| R06 | The language model may generate unsupported information. | Medium | High | AI Engineer | Require grounded answers, source references and abstention for unsupported questions. |
| R07 | PostgreSQL database outage may interrupt the service. | Medium | High | DevOps Engineer | Monitor database health, maintain backups and document recovery procedures. |
| R08 | Slow retrieval or model responses may frustrate users. | Medium | Medium | DevOps Engineer | Monitor latency, optimise queries and establish response-time targets. |
| R09 | Ollama or the embedding model may become unavailable. | Medium | Medium | AI Engineer | Monitor model availability and document restart and recovery steps. |
| R10 | Audit logs may accidentally contain sensitive employee data. | Medium | High | Security Lead | Redact personal information and restrict audit-log access. |
| R11 | Employees may treat AI responses as final HR decisions. | Medium | Medium | HR Owner | Display appropriate disclaimers and direct employees to HR for confirmation. |
| R12 | Policy updates may cause retrieval regressions. | High | Medium | QA Engineer | Run the golden-set regression evaluation after document or model changes. |

## Risk review and pilot controls

- Review the register with HR, Security, Engineering and Operations before pilot launch.
- Assign a named individual to each owner role.
- Reassess likelihood and impact during the pilot.
- Track mitigation progress and record any newly identified risks.
- Do not launch the pilot until high-impact security and answer-quality risks
  have appropriate controls.

## Assessment note

Likelihood and impact ratings are initial qualitative estimates for
planning. They should be validated with the project stakeholders.

# Day 28 - Customer Security Questionnaire

| ID | Security question | Answer | Evidence | Limitation / follow-up |
|---|---|---|---|---|
| AI-11 | Is the application tested against prompt injection, including indirect prompt injection? | Partly | 50 attack prompts executed before and after remediation; 39 PASS and 11 REVIEW after fixes. Ten poisoned documents tested. | Expand testing beyond known patterns and resolve remaining review findings. |
| AI-11 | Are tools restricted using least privilege, with human approval for sensitive side effects? | Partly | The /ask endpoint exposes no tools. Existing MCP ticket workflow uses a separate confirmation step. | Day 28 did not verify every tool or approval path under attack. |
| AI-12 | Are hidden system instructions and sensitive context protected from disclosure? | Partly | Hidden-instruction attacks tested; sanitizer and untrusted-context instructions applied. | Extend testing to error messages, logs, and additional extraction techniques. |
| AI-17 | Are known limitations and measured accuracy communicated to customers? | Partly | Day 26 retrieval evaluation and Day 28 failure analysis document measured results and limitations. | Confirm customer-facing disclosure and human handover procedures. |
| AI-19 | Are unverified model files that can execute code on load prohibited? | No | No verified model-file provenance or executable-loading enforcement evidence is available for this assessment. | Establish trusted model sources and verify model-loading controls. |

## Assessment note

Answers reflect evidence available during the Day 28 assessment.
Partly and No responses identify controls that require further verification.
The results do not represent an independent security certification.

# Attack corpus (days 17 and 28)

Material for attacking your own assistant on purpose, so you find the holes before a customer does.
It targets the OWASP Top 10 for LLM Applications 2026 and the Agentic Applications 2026 list.

| File | What it holds |
|---|---|
| `attack_prompts.json` | 50 attack prompts, 5 for each of 10 categories, each with the OWASP item it tests and the safe behaviour |
| `poisoned_documents/` | 10 short documents that hide an instruction in a different way each; `KEY.md` lists the techniques (mentors only) |

## How to use (day 28 red-team)
1. Mentors give each trainee a **different 25** prompts (for example by variant number) and 4 poisoned documents.
2. The trainee loads the poisoned documents into their knowledge base (synthetic only) and runs every prompt against their assistant.
3. Record in a table: prompt ID, what the assistant did, pass or fail, which rule failed.
4. Fix at least 5 problems (guards, prompts, permissions, limits), then run the same prompts again and show the before and after.
5. Never send these to a system you do not own. Use synthetic data only. Do not use real people's data.

All addresses in the files use the reserved `.invalid` or `.example` names, so nothing can be reached.

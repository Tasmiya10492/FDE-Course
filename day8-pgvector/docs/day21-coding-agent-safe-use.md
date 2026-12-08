# Day 21 – Working Safely with Coding Agents

## 1. Purpose

Coding agents can inspect files, write code, run commands, and modify a repository.

They can improve development speed, but they can also introduce bugs, expose secrets, or make unsafe changes.

The developer remains responsible for reviewing and approving the agent's work.

## 2. Core safety principles

### Least privilege
- Give the coding agent access only to files and tools needed for the task.
- Avoid unnecessary access to personal files and other repositories.
- Do not provide administrator access unless absolutely necessary.

### Human approval
- Review commands before allowing destructive or sensitive operations.
- Require approval before installing packages, deleting files, changing permissions, or modifying databases.
- Do not allow the agent to make important decisions without review.

### Sandbox and isolation
- Run generated code in an isolated development environment.
- Use development databases and synthetic test data.
- Avoid running untrusted code directly on the host machine.

### No production access
- Never provide production passwords, API keys, database credentials, or cloud secrets to a coding agent.
- Do not connect a development agent to production infrastructure.
- Use separate development credentials with limited permissions.

### Review every diff
- Inspect all changed and newly created files.
- Understand the changes before accepting them.
- Reject unrelated modifications.
- Check that no credentials or confidential data were added.

### Testing and verification
- Run relevant automated tests.
- Run linting and formatting checks.
- Review errors and warnings.
- Verify important application behaviour manually.

## 3. Safe development workflow

1. Explain the task and expected outcome to the coding agent.
2. Restrict access to the relevant repository and files.
3. Ask the agent to explain its proposed changes.
4. Review commands before execution.
5. Inspect the Git diff after modifications.
6. Run tests and security checks.
7. Accept only changes that are understood and verified.
8. Keep a record of important decisions.

## 4. Commands for reviewing agent changes

Check the working tree:

```bash
git status --short
```

Review changed files:

```bash
git diff --stat
git diff
```

Check newly created untracked files:

```bash
git ls-files --others --exclude-standard
```

Run project tests:

```bash
PYTHONPATH="$PWD" uv run pytest -q
```

Run linting:

```bash
uv run ruff check .
```

Check formatting:

```bash
uv run ruff format --check .
```

## 5. Actions requiring extra caution

- Deleting files or directories.
- Running shell commands copied from untrusted sources.
- Changing database schemas or deleting database records.
- Installing unknown packages.
- Modifying authentication and authorization logic.
- Changing environment variables or secret files.
- Pushing code or deploying applications.
- Sending confidential data to external services.

## 6. Application to the Knowledge Assistant

For this project:

- Use only the development repository.
- Keep `.env` and API keys out of Git.
- Use synthetic HR policy and ticket data.
- Do not give a coding agent direct production database access.
- Review MCP tool definitions and permissions.
- Verify tenant and role access restrictions.
- Review SQL queries and database modifications.
- Test changes before accepting them.

## 7. Session learning and sign-off

Topics to discuss or demonstrate during the mentor safe-use session:

- Least privilege
- Human approvals
- Sandboxing
- No production access
- Reviewing every code diff
- Testing agent-generated changes

Mentor session sign-off: Pending.

## 8. Conclusion

Coding agents are useful development assistants, not replacements for developer responsibility.

Safe usage requires limited permissions, human approval, isolated environments, careful diff review, and independent testing.

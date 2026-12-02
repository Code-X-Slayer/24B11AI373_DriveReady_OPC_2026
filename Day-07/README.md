# Day 7 - Mail2Track hand-offs and owner approval

## What this builds

`task.py` extracts application details and pauses the LangGraph workflow for an
owner decision. Supabase is not called until the owner approves. Missing company,
role, or status details are requested first; a deadline may be recorded as
`unknown`, matching the Day 5 Mail2Track policy.

The workflow uses a checkpoint and a unique thread ID so a paused approval can
resume at the correct point.

## Run

From the repository root, configure `GROQ_API_KEY`, `SUPABASE_URL`, and
`SUPABASE_KEY` in `.env`, then run:

```bash
uv run python Day-07/task.py
```

Send an application update and answer `yes` to save it or `no` to decline it.

## Sample test

Paste this at the `Student update:` prompt:

```text
I got an email from Acme Analytics: interview for Data Analyst Intern, deadline 2026-12-10. Status is interview. Please save it.
```

The workflow should show an owner-review draft containing Acme Analytics,
Data Analyst Intern, `2026-12-10`, and `interview`. At `Approve this save?`,
type `yes` to upsert the test record to Supabase, or `no` to verify that it is
not saved. With `yes`, expect a reply confirming the Supabase save.

## Output
```
Mail2Track approval workflow. Type 'quit' to exit.

Student update: I got an email from Acme Analytics: interview for Data Analyst Intern, deadline 2026-12-10. Status is interview. Please save it.
Owner review: {'company': 'Acme Analytics', 'role': 'Data Analyst Intern', 'deadline': '2026-12-10', 'status': 'interview'}
Approve this save? yes/no: yes
Mail2Track: Saved to Supabase.

Student update: quit
```

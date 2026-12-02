# Day 8 - Mail2Track's supervisor and agent team

## What this builds

The supervisor routes each message to a sales/extraction role, a support role,
or a friendly fallback. Each role hands control back to the supervisor. Complete
application drafts go through the Day 7 owner-approval interrupt before the
operations role can save them.

The team state has a bounded number of supervisor steps to prevent accidental
routing loops.

## Run

From the repository root, configure the Day 7 environment variables and run:

```bash
uv run python Day-08/task.py
```

Try a status question, an application update, a greeting, and an update missing
one or more required fields.

## Sample tests

Paste each message at the `Student message:` prompt:

```text
What does shortlisted mean?
```

The support role should explain the status; this test does not write to Supabase.

```text
I got an email from Acme Analytics: interview for Data Analyst Intern, deadline 2026-12-10. Status is interview. Please save it.
```

Review the draft and type `yes` to save it or `no` to decline it.

```text
I applied to Acme Analytics for Data Analyst Intern.
```

The sales role should ask for the missing status and must not ask for approval
or save the incomplete record. Type `quit` at the message prompt to exit.


## Output
```
Mail2Track supervisor workflow. Type 'quit' to exit.

Student message: What does shortlisted mean?
Mail2Track: Hello from Mail2Track! I can track applications and answer questions.

Student message: I got an email from Acme Analytics: interview for Data Analyst Intern, deadline 2026-12-10. Status is interview. Please save it.
Owner review: {'company': 'Acme Analytics', 'role': 'Data Analyst Intern', 'deadline': '2026-12-10', 'status': 'interview'}
Approve this save? yes/no: no
Mail2Track: Not saved. You can submit the application again if you change your mind.

Student message: I applied to Acme Analytics for Data Analyst Intern.
Owner review: {'company': 'Acme Analytics', 'role': 'Data Analyst Intern', 'deadline': 'unknown', 'status': 'applied'}
Approve this save? yes/no: no
Mail2Track: Not saved. You can submit the application again if you change your mind.

Student message: quit
```
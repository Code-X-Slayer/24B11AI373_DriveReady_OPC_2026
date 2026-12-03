# Day 9 - Mail2Track inbox and storage adapters

The original one-shot importer remains available as `task.py`. The Streamlit
dashboard uses a sidebar to switch between a calendar, email review/manual
application entry, and saved chat sessions. It opens in isolated synthetic
demo mode; switch off Demo mode before using Gmail or Supabase.

## Gmail inbox intake

The one-shot importer connects to Gmail over IMAP, selects the configured folder
in read-only mode, and fetches only unread messages using `BODY.PEEK[]`. It does
not mark messages read, delete them, move them, or process attachments. The
default limit is 30 messages per run. A local subject/body filter looks for
personal application lifecycle updates and excludes common job digests,
newsletters, courses, and promotions before sending a message to the model.
Email text is treated as untrusted input, and extracted application details
still require owner approval. If a single email contains multiple job listings
or the model cannot return one valid record, that email is skipped and the
remaining batch continues.
Fetched messages remain unread and will be offered again on the next run until
you mark them read yourself.

Add these non-secret settings to `.env`; keep the app password in that ignored
file. Enable IMAP for the account before running:

```dotenv
MAIL_USERNAME=you@gmail.com
MAIL_APP_PASSWORD=your_gmail_app_password
MAIL_FOLDER=INBOX
MAIL_MAX_MESSAGES=30
```

`MAIL_USERNAME` must be the full Gmail address. Enable IMAP and use a Google
App Password, not your normal account password.

Run from the repository root:

```bash
uv run python Day-09/task.py
```

## Sample test email

Send a test email to the configured mailbox and leave it unread:

```text
Subject: Interview update for my application

Acme Analytics received my application for Data Analyst Intern.
My status is interview and the deadline is 2026-12-10.
```

The importer should report that it found an application-related email and show
an owner-review draft with those details. Type `yes` to save it or `no` to
decline it. Since the importer is read-only, the message remains unread and
will be offered again on the next run; mark it read in Gmail after testing if
you do not want it processed again.

## Supabase and Google Sheets

Supabase remains the primary store and uses the existing
`applications(company, role, deadline, status)` table. Approved records are
upserted on `company,role`. Google Sheets is an optional mirror; the adapter
updates a matching company/role row or appends a new row.

Private Google Sheets access requires a Google service-account JSON credential,
not a Google Cloud API key. Create a service account, enable the Google Sheets
API, share the target sheet with its `client_email`, and keep the JSON file out
of source control. Configure:

```dotenv
GOOGLE_SERVICE_ACCOUNT_FILE=.secrets/google-service-account.json
GOOGLE_SHEETS_ID=your_spreadsheet_id
GOOGLE_SHEETS_WORKSHEET=Applications
```

If both Sheets settings are absent, approved records are saved to Supabase only.
If only one setting is present, or a configured mirror fails, the workflow
reports the configuration/mirror error and does not claim that both stores were
updated.

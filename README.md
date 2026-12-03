# 24B11AI373 - DriveReady OPC 2026

This repository contains the Python exercises and projects completed for the
DriveReady OPC 2026 program. It follows the development of **Mail2Track**, a
friendly assistant that helps students track job and internship applications
from email messages.

The exercises progress from direct LLM calls to conversation memory, structured
output, tools, retrieval-augmented generation (RAG), databases and LangGraph
workflows.

## What Mail2Track does

- Tracks a company's application status
- Stores the role or position applied for
- Saves application deadlines
- Explains application statuses
- Calculates the days remaining until a deadline
- Prevents duplicate company-and-role records
- Keeps separate conversation histories
- Answers questions from a small business knowledge base

Supported statuses are:

- `applied`
- `shortlisted`
- `interview`
- `rejected`
- `offer`

## Repository structure

| Directory | Topic | Main concepts |
|---|---|---|
| [Day-01](./Day-01/) | LLM basics | System prompts, API calls and token usage |
| [Day-02](./Day-02/) | Prompts and memory | Conversation history, dictionaries and type hints |
| [Day-03](./Day-03/) | LangChain and agents | Chains, test files, prompt evaluation |
| [Day-04](./Day-04/) | Tools and databases | Pydantic, LangChain tools, Supabase |
| [Day-05](./Day-05/) | Memory and RAG | ChromaDB, embeddings, `thread_id` |
| [Day-06](./Day-06/) | Workflows | LangGraph nodes, routing and state |
| [Day-07](./Day-07/) | Owner approval | Human approval interrupt and checkpoint resume |
| [Day-08](./Day-08/) | Agent supervisor | Supervisor routing, role hand-offs and approval |
| [Day-09](./Day-09/) | Inbox and adapters | Read-only Gmail intake, Supabase and optional Sheets mirror |
| [Mail2Track app](./app.py) | Simple inbox dashboard | Daily email scan, review queue, summaries and calendar |

Each day has its own README and `task.py` implementation.

## Technology stack

- Python 3.14
- [uv](https://docs.astral.sh/uv/) for environment and package management
- LangChain
- Groq / `openai/gpt-oss` models
- Pydantic
- Supabase
- ChromaDB
- LangGraph
- python-dotenv

## Getting started

### 1. Install uv

Follow the [official uv installation guide](https://docs.astral.sh/uv/getting-started/installation/).

### 2. Clone and enter the repository

```bash
git clone https://github.com/Code-X-Slayer/24B11AI373_DriveReady_OPC_2026.git
cd 24B11AI373_DriveReady_OPC_2026
```

### 3. Install dependencies

```bash
uv sync
```

The project requires Python 3.14 or newer within the configured 3.14–3.x
range.

### 4. Configure environment variables

Create a `.env` file in the repository root:

```dotenv
GROQ_API_KEY=your_groq_api_key
SUPABASE_URL=your_supabase_project_url
SUPABASE_KEY=your_supabase_anon_or_public_key
MAIL_USERNAME=you@gmail.com
MAIL_APP_PASSWORD=your_gmail_app_password
MAIL_MAX_MESSAGES=30
```

The Groq key is needed for model calls. The Supabase variables are required by
the Day 4–9 save workflows. The dashboard also reads Gmail using the
`MAIL_USERNAME` and `MAIL_APP_PASSWORD` settings described in the Day 9 README.
Enable IMAP in Gmail and use a Google App Password (not your normal Gmail
password). Its local summaries are stored in the ignored `mail2track_inbox.db`
file.

Keep `.env` private. It is excluded by `.gitignore`.

## Running the exercises

From the repository root:

```bash
uv run python Day-01/task.py
uv run python Day-02/task.py
uv run python Day-03/task.py
uv run python Day-04/task.py
uv run python Day-05/task.py
uv run python Day-06/task.py
uv run python Day-07/task.py
uv run python Day-08/task.py
uv run python Day-09/task.py
```

Launch the Mail2Track dashboard from the repository root with:

```bash
uv run streamlit run app.py
```

The dashboard opens in **Demo mode** by default (no Gmail scan or Supabase
access). It creates five clearly synthetic email examples in the separate
local `mail2track_demo.db`: three
preselected/stored applications (rejected, shortlisted for round two, and
interview scheduled), one job listing, and one digest. Demo data is never
written to your real Supabase table. The dashboard calendar highlights today
and shows dates for selected demo applications. Use the chat at the bottom to
ask Groq to summarize the stored examples.

Turn off **Demo mode** in the sidebar to use Gmail and Supabase. In live mode,
the dashboard checks recent mail on startup and every 24 hours while it stays
running. Only click **Save selected applications to Supabase** after reviewing
the fields. The sidebar separates **Calendar**, **Emails & applications**
(including a manual Add an application form), and **Chats**. Chat sessions and
messages are saved locally, can be revisited from the sidebar, and use stored
email summaries to answer questions or create interview-preparation plans.
In live mode, Gmail scanning runs in the background on startup and every 24
hours while the app stays running. Use **Scan inbox now** for an immediate
scan. It checks up to `MAIL_MAX_MESSAGES` (30 by default) recent messages and
never changes Gmail read/unread flags.

Day 1 to Day 3 can run without database configuration. Day 4 to Day 6 require
a valid Supabase project and `.env` configuration.
Days 7 and 8 require Groq and Supabase configuration. Day 9 additionally
requires Gmail IMAP credentials; Google Sheets is optional and uses a service
account credential file, not a Google Cloud API key. See the day-specific
READMEs for setup details.

## Example learning path

1. **Day 1:** Learn how system and human messages form an LLM request.
2. **Day 2:** Add a small in-memory conversation and application status data.
3. **Day 3:** Build LangChain chains and run prompt tests from a CSV file.
4. **Day 4:** Extract Pydantic models, create tools and save records to Supabase.
5. **Day 5:** Add semantic fact retrieval and isolated conversation memory.
6. **Day 6:** Route messages through a LangGraph workflow.
7. **Day 7:** Pause before saving an application until an owner approves it.
8. **Day 8:** Route Mail2Track requests through a supervisor and focused roles.
9. **Day 9:** Read unread Gmail messages without changing the mailbox, then
   optionally mirror approved Supabase records to Google Sheets.

## Supabase setup

The later exercises save records using a Supabase table. An application record
uses fields similar to:

```text
company
role
deadline
status
```

The application code uses an upsert for the company-and-role combination, so a
new email updates the existing record instead of creating a duplicate. Your
database table should enforce the matching uniqueness constraint before running
the saved-record workflows.

## Development notes

- Use separate terminal sessions or `thread_id` values to test isolated
  conversations.
- Run a prompt test after changing system instructions.
- Do not commit API keys or database credentials.
- Generated SQLite databases and virtual environments are ignored.

## Tests

Run the focused Day 7–9 regression tests from the repository root:

```bash
uv run python -m unittest discover -s tests -v
```

## Repository documentation

For detailed implementation notes, generated output and test results, open:

- [Day 1 README](./Day-01/README.md)
- [Day 2 README](./Day-02/README.md)
- [Day 3 README](./Day-03/README.md)
- [Day 4 README](./Day-04/README.md)
- [Day 5 README](./Day-05/README.md)
- [Day 6 README](./Day-06/README.md)
- [Day 7 README](./Day-07/README.md)
- [Day 8 README](./Day-08/README.md)
- [Day 9 README](./Day-09/README.md)

## Author

Code-X-Slayer
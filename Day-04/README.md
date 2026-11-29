
# Day 4 - Tools, Structured Output and Supabase

## Task
Turn functions into LangChain tools, create a Pydantic class for one application record, test structured output on 5 messy messages, connect Supabase to save applications, and build an agent using the tools.

## What I Did
- Tool 1: `status_meaning` explains application statuses.
- Tool 2: `days_left` calculates the number of days remaining until a deadline.
- Created an `Application` Pydantic model with company, role, deadline and status.
- Restricted status to 5 valid values: `applied`, `shortlisted`, `interview`, `rejected` and `offer`.
- Tested structured extraction on 5 messy job application messages using `PydanticOutputParser`.
- Connected Supabase to store application details.
- Created the `log_application` tool to save or update application records.
- Used `upsert()` with a unique company-role constraint to prevent duplicate applications.
- Built an agent using LangChain's `create_agent` with all 3 tools.
- Added conversation history so the agent can remember previous messages.

## How It Works
The student sends a message about a job or internship application.

The LLM extracts the company, role, deadline and status into a structured Pydantic object. If information is missing, the agent asks the student for clarification.

The agent can use three tools:
- `status_meaning` explains application statuses.
- `days_left` calculates remaining days until a deadline.
- `log_application` validates the application and saves it to Supabase.

The `log_application` tool uses Pydantic validation to reject invalid data before saving. Supabase `upsert()` inserts a new application or updates an existing record with the same company and role.

The agent uses conversation history to handle follow-up messages, such as asking for missing application details.

## What I Learned
- Tools are functions that allow an LLM agent to perform specific tasks instead of guessing results.
- A LangChain tool needs a clear name, type hints and a docstring describing its purpose.
- Function calling: the model requests a tool, the application executes it, and the result is returned to the model.
- Pydantic validates data and rejects invalid values, such as an unsupported application status.
- `PydanticOutputParser` converts LLM responses into structured Pydantic objects.
- `create_agent` creates an agent that can decide when to use available tools.
- Supabase provides a backend database for storing application records.
- `upsert()` inserts new records or updates existing records instead of creating duplicates.
- Conversation history allows the agent to remember previous messages and handle follow-up questions.

## Technologies Used
- Python
- LangChain
- LangChain Groq
- Groq LLM (`openai/gpt-oss-120b`)
- Pydantic
- Supabase
- python-dotenv


## Output
```
Supabase client initialized.
got mail from zomato!! backend intern, deadline 20 dec 2026, they shortlisted me -> company='Zomato' role='backend intern' deadline='2026-12-20' status='shortlisted'
Infosys rejected me for the systems engineer role :( -> company='Infosys' role='systems engineer' deadline='unknown' status='rejected'
tcs digital - offer letter received today, last date to accept 2026-12-15 -> company='tcs digital' role='' deadline='2026-12-15' status='offer'
applied to Google for SWE intern, no idea about the deadline -> company='Google' role='SWE intern' deadline='unknown' status='applied'
acme analytics called me for interview, data analyst, on 2026-12-10 -> company='acme analytics' role='data analyst' deadline='2026-12-10' status='interview'

--- Agent Test 1 ---
“Shortlisted” means you’ve been selected for the next stage (e.g., a test or assessment) but haven’t had an interview yet.  

There are **21 days** left until 2026‑12‑20.

--- Agent Test 2 ---
Got it! I have the company, role, and deadline, but could you tell me the current status of this application (e.g., applied, shortlisted, interview scheduled, etc.)?

--- Agent Test 3 ---
Your application for **Data Analyst Intern** at **Acme Analytics** (deadline 2026‑12‑10) has been saved with status **applied**. Let me know if you need anything else!
vijay@VIJAY-KARTHIK:~/git/24B11AI373_DriveReady_OPC_2026$
```

---

## Test Results
- Successfully extracted application details from 5 messy messages.
- Verified status explanation using `status_meaning`.
- Verified deadline calculation using `days_left`.
- Tested the agent's ability to ask for missing application information.
- Tested the application-saving conversation flow.
- Supabase database persistence and duplicate prevention can be verified through database queries.
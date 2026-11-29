# Day 6 - Workflows, Planning and LangGraph

## Task
Draw my workflow, write a state, build a classifier with intents and a graph with at least 3 nodes and 1 conditional edge, and test every path.

## Workflow

    START -> classify -> email?    -> save_email      -> END
                      -> question? -> answer_question -> END
                      -> other?    -> other           -> END

## What I did
- Created a `State` using `TypedDict` with three fields: `message`, `intent` and `reply`.
- Created an `Intent` Pydantic model with three possible intents: `email`, `question` and `other`.
- Used `PydanticOutputParser` and `ChatPromptTemplate` to build the intent classifier instead of `with_structured_output`.
- Created four graph nodes: `classify`, `email`, `question` and `other`.
- Added a conditional edge after `classify` to route messages according to their detected intent.
- Created two focused agents:
  - `save_agent` uses `log_application` to save applications into Supabase.
  - `question_agent` uses `search_facts`, `status_meaning` and `days_left` to answer questions.
- Generated the LangGraph workflow diagram as a PNG image using `draw_mermaid_png()`.
- Saved the generated image as `task6_graph.png` in the project root using `pathlib.Path`.
- Tested four messages covering application emails, feature questions, deadline calculations and greetings.

## How it works

The student's message first enters the `classify` node. The classifier uses `ChatPromptTemplate`, `PydanticOutputParser` and the Groq LLM to identify the intent.

The `route` function reads the detected intent and the conditional edge sends the message to the appropriate node.

- `email` calls the save agent to collect application details and save them in Supabase.
- `question` calls the question agent to retrieve facts, explain statuses or calculate remaining days.
- `other` returns a friendly greeting.

Each node returns its reply to the graph state, and every path ends at `END`.

The workflow diagram is generated as a PNG file and saved in the project root.

## Output
```
Supabase client initialized.
Graph image saved at: /home/vijay/git/24B11AI373_DriveReady_OPC_2026/Day-06/task6_graph.png

Student: I got an email: interview for Data Analyst Intern at Acme Analytics, deadline 2026-12-10. Status is interview. Please save it.
Detected intent: email
   {'classify': {'intent': 'email'}}
   {'email': {'reply': 'The application for “Data Analyst Intern” at Acme Analytics is already saved in the system. No new entry was added.'}}

Student: Do you set reminders for deadlines?
Detected intent: question
   {'classify': {'intent': 'question'}}
   {'question': {'reply': 'Mail2Track sets a reminder\u202f1\u202fday before each deadline. If an email has no deadline, no reminder is created.'}}

Student: How many days are left for 2026-12-20?
Detected intent: other
   {'classify': {'intent': 'other'}}
   {'other': {'reply': 'Hello from Mail2Track! I can save your applications and answer questions about them.'}}

Student: Good morning!
Detected intent: other
   {'classify': {'intent': 'other'}}
   {'other': {'reply': 'Hello from Mail2Track! I can save your applications and answer questions about them.'}}
```

## Test Results

| Test message | Detected intent | Result |
|---|---|---|
| Application email for Acme Analytics | email | Application already existed in the database |
| Do you set reminders for deadlines? | question | Correctly explained the reminder policy |
| How many days are left for 2026-12-20? | other | Incorrectly classified |
| Good morning! | other | Correctly returned a greeting |

**Note:** The deadline calculation test was incorrectly classified as `other`. The intent prompt needs improvement so deadline-related questions are consistently classified as `question`.

## What I learned
- A workflow defines the execution path, while an agent can decide which tools to use.
- State is a shared dictionary that passes information between graph nodes.
- Nodes represent individual steps, and edges define connections between them.
- Conditional edges allow the graph to choose the next node based on the current state.
- `PydanticOutputParser` converts LLM output into a validated Pydantic model.
- `ChatPromptTemplate` separates system instructions from user messages.
- `graph.stream(stream_mode="updates")` displays the execution of individual nodes.
- `draw_mermaid_png()` generates a visual representation of the graph.
- `pathlib.Path` makes it easy to save the generated image in the project root.
- Testing every path helps identify classification errors and improve the workflow.

## Output Files

- `Day-06/task.py` - Complete LangGraph workflow implementation.
- `task6_graph.png` - Generated workflow diagram saved in the project root.
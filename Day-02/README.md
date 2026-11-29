# Day 2 - Prompts, memory and the Python agents need

## Task
Rebuild the chatbot for my own business: a catalogue as a dict, one function with a docstring, and my own system prompt.

## What I did
- `STATUS` dict: the 5 application statuses and what each one means.
- `status_meaning()` function with type hints and a docstring.
- A system prompt (ROLE, FACTS, RULES, FORMAT) for Mail2Track.
- A chatbot that remembers the conversation and does not crash on errors.

## How it works
Each message is added to a `history` list. On every call I send the system prompt plus the last `MAX_TURNS` turns, so the model "remembers" the chat. `try/except` catches API errors and returns a polite message instead of crashing. The loop stops on "bye".

## What I learned
- Messages have roles: system (instructions), human (the person), ai (earlier replies).
- A good system prompt has Role, Facts, Rules and Format.
- The model has no memory, so my code resends the history. Old turns are trimmed to save tokens.
- `dict.get()` returns `None` instead of crashing when a key is missing.
- Type hints and a docstring tell people (and later the agent) what a function does.
- `try/except` lets the program fail politely.

## Output
```
You: Hello how email's are classified
Bot: Mail2Track looks for job and internship emails and updates the tracker with the company, role, deadline and status. It only handles those two types of emails.
You: If i got an email saying "u r qualified for next round of interview" how will u decide and store it
Bot: Mail2Track will set the application’s status to “interview” and update the tracker for that company and role.
You: what r diff status of email u store
Bot: The tracker can hold five statuses: applied, shortlisted, interview, rejected, and offer.
You: exit
Bot: Good luck with your applications!
```
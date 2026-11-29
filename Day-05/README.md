# Day 5 - Memory and RAG

## Task
Load 15-20 facts about my business into ChromaDB, write a search tool, and add it to my Day 4 agent with a checkpointer. Test with two different `thread_id`s.

## What I did
- Created 17 facts about Mail2Track, covering application statuses, reminders, duplicate handling, privacy, security and database storage.
- Stored the facts in a ChromaDB collection named `mail2track_facts`.
- Used `upsert()` to insert or update the facts in ChromaDB.
- Created a `search_facts` tool to retrieve the 3 most relevant facts based on a user's question.
- Added `search_facts` to my existing Day 4 agent.
- Integrated `InMemorySaver` as a checkpointer to maintain conversation history.
- Used `thread_id` to maintain separate conversations for different users.
- Tested the agent with two threads: `rahul` and `priya`.

## How it works
When a student asks a question about Mail2Track, the agent uses the `search_facts` tool to retrieve relevant information from ChromaDB.

ChromaDB uses embeddings to understand the meaning of the question and find the 3 most relevant facts.

The agent uses these retrieved facts to generate an answer.

For conversation memory, `InMemorySaver` stores messages separately using `thread_id`.

For example:
- Rahul introduces himself as Rahul. When he later asks his name, the agent remembers it.
- Priya uses a different `thread_id`, so she cannot access Rahul's conversation history.

This keeps each conversation separate.

## What I learned
- **Conversation Memory:** `InMemorySaver` maintains conversation history using `thread_id`.
- **Knowledge Base:** ChromaDB stores business-related information for semantic search.
- **Database:** Supabase stores actual job application records.
- **RAG:** Retrieval-Augmented Generation retrieves relevant information before generating an answer.
- **Embeddings:** Convert text into numerical vectors to find semantically similar information.
- **Chunking:** Storing one fact per chunk makes information retrieval more effective.
- **Semantic Search:** Finds relevant information even when the question uses different words.
- **Thread Isolation:** Different `thread_id`s maintain separate conversation histories.
- **Reliable Answers:** The agent should say it doesn't know when the required information is unavailable instead of making up answers.

## Output
```
Supabase client initialized.
Yes! Mail2Track automatically creates a reminder — one day before each deadline you’ve entered. If an application has no deadline, it’s saved as “unknown” and no reminder is set. Let me know if you’d like to log a deadline so the reminder can be scheduled!
If you get another email about the same company + role, Mail2Track just updates the existing entry—no duplicate row is created. If it’s unsure, it will ask you to confirm before saving.
Your name is Rahul.
I’m not sure what name you’d like me to use—could you let me know?
```

## Test Results

| Test | Expected Result | Actual Result |
|---|---|---|
| Rahul asks about reminders | Explain the one-day reminder policy | Passed |
| Rahul asks about duplicate emails | Explain that existing records are updated | Passed |
| Rahul asks his name | Remember Rahul | Passed |
| Priya asks her name | Should not remember Rahul's name | Passed |

## Outcome
Successfully integrated RAG-based knowledge retrieval and conversation memory into my Mail2Track agent. The agent can answer business-related questions using ChromaDB and maintain separate conversation histories for different users using `thread_id`.
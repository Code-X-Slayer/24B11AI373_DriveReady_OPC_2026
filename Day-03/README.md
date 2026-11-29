# Day 3 - Your First Agent, What an Agent Is, and LangChain

## Task

Write the system prompt for my business, make `tests.csv` from 10 customer questions, run the tests, compare prompts, and decide which jobs need an agent.

## What I did

- Wrote two system prompts (SYSTEM1 and SYSTEM2) for Mail2Track.
- Defined 6 facts and rules to control the assistant's behaviour.
- Built LangChain chains using `prompt | llm | StrOutputParser()`.
- Created `tests.csv` with 10 customer questions and a `must_include` keyword for each.
- Used `run_tests()` to execute the questions and print PASS/FAIL results and the pass rate.
- Used `pathlib.Path` to locate `tests.csv` relative to the Python script.
- Compared two different system prompts using the same model and temperature.
- Improved SYSTEM2 after identifying a failed test.

## How it works

- `ChatPromptTemplate` holds the system prompt, chat history slot and customer question.
- `MessagesPlaceholder("history")` provides a place for previous conversation messages.
- The `|` operator connects the prompt, model and output parser into one LangChain chain.
- `StrOutputParser()` converts the model output into a string.
- `run_tests()` reads questions from `tests.csv`, sends each question to the chain and checks whether the answer contains the expected `must_include` keyword.
- `Path(__file__).resolve().parent` gets the directory containing the current Python script, allowing the CSV file to be located reliably.

## Agent or not?

| Job in Mail2Track | Type | Reason |
|---|---|---|
| Count the days left until a deadline | Plain code | Simple date calculation |
| Write a short reminder message | One LLM call | Only requires text generation |
| Check for duplicate applications | Plain code / database lookup | Exact company and role matching |
| Read an unclear email and ask for confirmation | LLM + human confirmation | Requires understanding the email |
| Read an email, check for duplicates and update the tracker | Agent | Requires multiple steps and tool interactions |

## Output
```
PASS | What statuses do you track? -> We track the following statuses: applied, shortlisted, interview, reje
PASS | What details do you save for each application? -> Each application record stores the company name, the role applied for,
PASS | I got an interview email. What status is that? -> That means your application status is “interview.”
PASS | What do you do if you are not sure about an email? -> If Mail2Track isn’t sure about an email, it will ask you to confirm th
PASS | Will you create a duplicate if two emails come from the same company? -> No, it won’t create a duplicate. A new email from the same company and
FAIL | Do you set reminders? -> Yes! Mail2Track automatically sets a reminder for you one day before e
PASS | What status is a rejection email? -> The status for a rejection email is “rejected.”
PASS | When is the TCS deadline? -> I'm not sure, please check the original email.
PASS | Can you read my WhatsApp messages? -> I’m not sure, please check the original email.
PASS | Can you apply to jobs for me? -> I'm not sure, please check the original email.

9/10 passed (90%)
PASS | What statuses do you track? -> We track the following statuses: applied, shortlisted, interview, reje
PASS | What details do you save for each application? -> For each application we keep four key details: the company name, the r
PASS | I got an interview email. What status is that? -> That means your status is “interview.”
PASS | What do you do if you are not sure about an email? -> If I’m not sure about the details, I’ll ask you to confirm them. If I 
PASS | Will you create a duplicate if two emails come from the same company? -> No, it will update the existing application instead of creating a dupl
PASS | Do you set reminders? -> Yes, I set a reminder 1 day before every deadline.
PASS | What status is a rejection email? -> A rejection email means the status is **rejected**.
PASS | When is the TCS deadline? -> I'm not sure, please check the original email.
PASS | Can you read my WhatsApp messages? -> I'm not sure, please check the original email.
PASS | Can you apply to jobs for me? -> I'm not sure, please check the original email.

10/10 passed (100%)
```

## Results

### Prompt comparison

| Experiment | Pass rate |
|---|---:|
| SYSTEM1 (initial prompt) | 9/10 (90%) |
| SYSTEM2 (improved prompt) | 10/10 (100%) |

- SYSTEM1 initially achieved 10/10 in an earlier run, but later achieved 9/10 because the reminder answer used "one day" instead of the expected keyword "1 day".
- SYSTEM2 initially achieved 9/10.
- After improving its fallback instructions, SYSTEM2 achieved 10/10.
- This showed that explicit instructions can improve response consistency.
- It also showed that keyword-based testing can fail even when an answer is semantically correct.

### Temperature experiment

- Temperature 0.3: Used for the prompt comparison.
- Temperature 1.0: Not yet tested.

## What I learned

- A chatbot answers; an agent acts to reach a goal (think, act, observe, repeat).
- Use the simplest option that works: code, then one LLM call, then an agent.
- A chain is a conveyor belt: prompt, then model, then parser.
- A good system prompt defines the role, facts, rules and response format.
- Clear instructions for handling unknown questions improve reliability.
- Longer prompts are not necessarily better; clear instructions matter more.
- Tests with real questions show whether a prompt change made things better or worse.
- Keyword-based tests are useful but cannot guarantee that an answer is factually correct.
- Re-run tests after every prompt change.
- Use `pathlib.Path` for reliable file handling.

## Conclusion

I learned how to create a basic LLM application using LangChain, write and improve system prompts, and evaluate responses using automated tests.

I also learned when to use plain Python, a single LLM call or an agent depending on the complexity of the task.
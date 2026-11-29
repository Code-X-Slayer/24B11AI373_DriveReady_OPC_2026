import os
from dotenv import load_dotenv
load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in .env")

from langchain_groq import ChatGroq
llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0.3
)

from supabase import create_client, Client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
print("Supabase client initialized.")

STATUS = {
    "applied": "the company confirmed it received the application",
    "shortlisted": "selected for the next step, like a test, but no interview yet",
    "interview": "an interview is scheduled",
    "rejected": "the student was not selected",
    "offer": "the company offered the job or internship",
}

from typing import Literal
from datetime import date
from pydantic import BaseModel, Field
from langchain.tools import tool

class Application(BaseModel):
    """One job application taken from a student's message."""

    company: str = Field(description="Company name")
    role: str = Field(description="Job or internship title")
    deadline: str = Field(description="Deadline as YYYY-MM-DD, or unknown")
    status: Literal[
        "applied",
        "shortlisted",
        "interview",
        "rejected",
        "offer"
    ] = Field(description="Current application status")


# TOOL 1: Explain application status

@tool
def status_meaning(status: str) -> str:
    """Explain what an application status means."""

    meaning = STATUS.get(status.lower().strip())

    if meaning is None:
        return f"Invalid status. Available: {', '.join(STATUS)}."

    return f"{status}: {meaning}"


# TOOL 2: Calculate days remaining

@tool
def days_left(deadline: str) -> str:
    """Calculate days remaining until a deadline."""

    try:
        days = (date.fromisoformat(deadline) - date.today()).days
    except ValueError:
        return "Invalid or unknown deadline. Please provide YYYY-MM-DD."

    if days < 0:
        return f"The deadline {deadline} has already passed."

    return f"{days} days left until {deadline}."


# TOOL 3: Save or update application

@tool
def log_application(
    company: str,
    role: str,
    deadline: str,
    status: str
) -> str:
    """Save a new application or update an existing application.
    Requires company, role, deadline and status."""

    try:
        app = Application(
            company=company.strip(),
            role=role.strip(),
            deadline=deadline.strip(),
            status=status.lower().strip()
        )

        if not app.company or not app.role:
            return "Company and role are required. Ask the student for missing information."

        if app.deadline.lower() == "unknown":
            return "Deadline is missing. Ask the student for the deadline before saving."

    except Exception as e:
        return f"Could not save: {e}"

    try:
        # Convert deadline into a database-compatible value
        date.fromisoformat(app.deadline)

        # Insert new application or update existing company-role row
        response = supabase.table("applications").upsert(
            {
                "company": app.company,
                "role": app.role,
                "deadline": app.deadline,
                "status": app.status,
            },
            on_conflict="company,role"
        ).execute()

        # Read the saved application back
        saved = supabase.table("applications").select("*").eq(
            "company", app.company
        ).eq(
            "role", app.role
        ).execute()

        if not saved.data:
            return "Application operation completed, but read-back returned no record."

        record = saved.data[0]

        return (
            f"Application saved successfully!\n"
            f"Company: {record['company']}\n"
            f"Role: {record['role']}\n"
            f"Deadline: {record['deadline']}\n"
            f"Status: {record['status']}"
        )

    except Exception as e:
        return f"Database error: {e}"


# STRUCTURED OUTPUT: Messy message -> Application

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

parser = PydanticOutputParser(
    pydantic_object=Application
)

extract_prompt = ChatPromptTemplate.from_messages([
    ("system", """
    Extract job application details from the student's message.

    Extract:
    company, role, deadline and status.

    Valid statuses:
    applied, shortlisted, interview, rejected, offer.

    If deadline is missing, use "unknown".
    If role is missing, use an empty string.
    Never invent missing information.

    {format_instructions}
    """),
    ("human", "{message}")
])

extractor = extract_prompt | llm | parser


messy = [
    "got mail from zomato!! backend intern, deadline 20 dec 2026, they shortlisted me",
    "Infosys rejected me for the systems engineer role :(",
    "tcs digital - offer letter received today, last date to accept 2026-12-15",
    "applied to Google for SWE intern, no idea about the deadline",
    "acme analytics called me for interview, data analyst, on 2026-12-10",
]

for m in messy:
    try:
        result = extractor.invoke({
            "message": m,
            "format_instructions": parser.get_format_instructions()
        })

        print(m, "->", result)

    except Exception as e:
        print("Extraction error:", e)


# AGENT WITH TOOLS

from langchain.agents import create_agent

SYSTEM = """
ROLE:
You are the friendly assistant for Mail2Track.

PURPOSE:
Help students track their job and internship applications.

RULES:
1. Use status_meaning to explain application statuses.
2. Use days_left to calculate remaining days.
3. Never guess deadlines or application details.
4. Before calling log_application, ensure company, role,
   deadline and status are all provided.
5. If any information is missing, ask the student.
6. Never save an application with an unknown deadline.
7. Use log_application to save or update applications.
8. After saving, report the database result.
9. Never claim an application was saved unless the tool confirms it.

FORMAT:
Friendly, simple English.
Keep answers under 60 words.
"""


agent = create_agent(
    model=llm,
    tools=[
        status_meaning,
        days_left,
        log_application
    ],
    system_prompt=SYSTEM
)


history = []


def chat(text: str) -> str:
    global history

    try:
        result = agent.invoke({
            "messages": history + [
                {"role": "user", "content": text}
            ]
        })

        history = result["messages"]

        # Return the latest assistant response
        for message in reversed(history):
            if getattr(message, "type", "") == "ai" and message.content:
                if isinstance(message.content, str):
                    return message.content

        return "Sorry, I couldn't generate a response."

    except Exception as e:
        print("Agent error:", e)
        return "Sorry, I'm a little busy. Please try again."


# TESTS

print("\n--- Agent Test 1 ---")
print(chat(
    "What does shortlisted mean? "
    "How many days are left for 2026-12-20?"
))

print("\n--- Agent Test 2 ---")
print(chat(
    "Save this: I applied to Acme Analytics for "
    "Data Analyst Intern, deadline 2026-12-10."
))

print("\n--- Agent Test 3 ---")
print(chat(
    "The status is applied. Please save it."
))

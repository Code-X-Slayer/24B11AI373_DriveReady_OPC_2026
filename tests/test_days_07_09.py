import contextlib
import importlib.util
import io
import os
import unittest
from email.message import EmailMessage
from pathlib import Path
from unittest.mock import patch

import httpx
from groq import BadRequestError
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from _24b11ai373_driveready_opc_2026.mail2track.inbox import (
    InboxMessage,
    fetch_unread_messages,
    is_application_related,
)
from _24b11ai373_driveready_opc_2026.mail2track.models import ApplicationDraft
from _24b11ai373_driveready_opc_2026.mail2track.workflows import (
    MessageIntent,
    build_approval_graph,
    build_team_graph,
)

DAY_09_SPEC = importlib.util.spec_from_file_location(
    "day09_task",
    Path(__file__).parents[1] / "Day-09" / "task.py",
)
DAY_09_TASK = importlib.util.module_from_spec(DAY_09_SPEC)
DAY_09_SPEC.loader.exec_module(DAY_09_TASK)


class FakeExtractor:
    def __init__(self, draft: ApplicationDraft) -> None:
        self.draft = draft

    def invoke(self, _: dict[str, str]) -> ApplicationDraft:
        return self.draft


class FakeClassifier:
    def __init__(self, intent: str) -> None:
        self.intent = intent

    def invoke(self, _: dict[str, str]) -> MessageIntent:
        return MessageIntent(intent=self.intent)


class FakeSupabaseTable:
    def __init__(self) -> None:
        self.saved = []

    def upsert(self, values: dict, *, on_conflict: str) -> "FakeSupabaseTable":
        self.saved.append((values, on_conflict))
        return self

    def execute(self) -> None:
        return None


class FakeSupabase:
    def __init__(self) -> None:
        self.applications = FakeSupabaseTable()

    def table(self, name: str) -> FakeSupabaseTable:
        if name != "applications":
            raise AssertionError(f"Unexpected table: {name}")
        return self.applications


class DaysSevenToNineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.draft = ApplicationDraft(
            company="Acme",
            role="Analyst Intern",
            deadline="2026-12-10",
            status="interview",
        )

    def test_day_seven_only_saves_after_explicit_approval(self) -> None:
        saved = []
        graph = build_approval_graph(
            extractor=FakeExtractor(self.draft),
            save_application=lambda application: saved.append(application) or "Saved.",
            checkpointer=InMemorySaver(),
        )
        config = {"configurable": {"thread_id": "approval-yes"}}

        paused = graph.invoke({"message": "Interview update"}, config)
        self.assertIn("__interrupt__", paused)
        self.assertEqual(saved, [])

        result = graph.invoke(Command(resume="yes"), config)
        self.assertEqual(result["reply"], "Saved.")
        self.assertEqual(saved, [self.draft])

    def test_day_seven_decline_does_not_save(self) -> None:
        saved = []
        graph = build_approval_graph(
            extractor=FakeExtractor(self.draft),
            save_application=lambda application: saved.append(application) or "Saved.",
        )
        config = {"configurable": {"thread_id": "approval-no"}}

        graph.invoke({"message": "Interview update"}, config)
        result = graph.invoke(Command(resume="no"), config)

        self.assertEqual(saved, [])
        self.assertIn("Not saved", result["reply"])

    def test_day_eight_supervisor_routes_questions_without_saving(self) -> None:
        saved = []
        graph = build_team_graph(
            classifier=FakeClassifier("question"),
            extractor=FakeExtractor(self.draft),
            answer_question=lambda _: "Shortlisted means selected for the next step.",
            save_application=lambda application: saved.append(application) or "Saved.",
        )

        result = graph.invoke(
            {"message": "What does shortlisted mean?"},
            {"configurable": {"thread_id": "question"}},
        )

        self.assertIn("Shortlisted means", result["reply"])
        self.assertEqual(saved, [])

    def test_day_nine_does_not_answer_questions_found_in_emails(self) -> None:
        graph = build_team_graph(
            classifier=FakeClassifier("question"),
            extractor=FakeExtractor(self.draft),
            answer_question=lambda _: self.fail("Email was routed to support"),
            save_application=lambda _: self.fail("Email was unexpectedly saved"),
        )

        result = graph.invoke(
            {"message": "Question-like email content", "source": "inbox"},
            {"configurable": {"thread_id": "inbox-question"}},
        )

        self.assertIn("Skipped", result["reply"])

    def test_day_eight_asks_for_missing_fields_before_approval(self) -> None:
        incomplete = ApplicationDraft(company="Acme", role="Analyst Intern")
        graph = build_team_graph(
            classifier=FakeClassifier("application"),
            extractor=FakeExtractor(incomplete),
            answer_question=lambda _: "Answer",
            save_application=lambda _: self.fail("Incomplete application was saved"),
        )

        result = graph.invoke(
            {"message": "I applied to Acme"},
            {"configurable": {"thread_id": "missing-fields"}},
        )

        self.assertNotIn("__interrupt__", result)
        self.assertIn("status", result["reply"])

    def test_day_eight_application_handoff_resumes_after_approval(self) -> None:
        saved = []
        graph = build_team_graph(
            classifier=FakeClassifier("application"),
            extractor=FakeExtractor(self.draft),
            answer_question=lambda _: "Answer",
            save_application=lambda application: saved.append(application) or "Saved.",
            checkpointer=InMemorySaver(),
        )
        config = {"configurable": {"thread_id": "team-approval"}}

        paused = graph.invoke({"message": "Interview update"}, config)
        self.assertIn("__interrupt__", paused)
        self.assertEqual(saved, [])

        result = graph.invoke(Command(resume="yes"), config)
        self.assertEqual(result["reply"], "Saved.")
        self.assertEqual(saved, [self.draft])

    def test_day_nine_fetches_unread_messages_read_only(self) -> None:
        email = EmailMessage()
        email["Subject"] = "Interview update"
        email["From"] = "recruiter@example.com"
        email.set_content("Interview scheduled for 2026-12-10.")
        raw_message = email.as_bytes()

        class FakeIMAP:
            selected_readonly = False
            fetched_peek = False
            logged_out = False

            def __init__(self, host: str, port: int) -> None:
                self.host = host
                self.port = port

            def login(self, username: str, password: str) -> tuple[str, list[bytes]]:
                self.login_details = username, password
                return "OK", []

            def select(self, folder: str, *, readonly: bool) -> tuple[str, list[bytes]]:
                self.selected_readonly = readonly
                return "OK", []

            def search(
                self, charset: object, *criteria: str
            ) -> tuple[str, list[bytes]]:
                self.search_criteria = criteria
                return "OK", [b"1"]

            def fetch(self, message_id: bytes, query: str) -> tuple[str, list[object]]:
                self.fetched_peek = query == "(BODY.PEEK[])"
                return "OK", [(b"1 (BODY[])", raw_message), b")"]

            def logout(self) -> tuple[str, list[bytes]]:
                self.logged_out = True
                return "BYE", []

        connection = FakeIMAP("imap.gmail.com", 993)
        with patch.dict(
            os.environ,
            {"MAIL_USERNAME": "student@example.com", "MAIL_APP_PASSWORD": "test"},
        ):
            messages = fetch_unread_messages(imap_factory=lambda *_: connection)

        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].subject, "Interview update")
        self.assertTrue(connection.selected_readonly)
        self.assertTrue(connection.fetched_peek)
        self.assertTrue(connection.logged_out)

    def test_day_nine_keyword_filter_skips_unrelated_email(self) -> None:
        unrelated = InboxMessage(
            subject="Weekend plans",
            sender="friend@example.com",
            body="Want to meet for lunch?",
        )
        application_update = InboxMessage(
            subject="Interview update",
            sender="recruiter@example.com",
            body="Your interview is scheduled.",
        )

        self.assertFalse(is_application_related(unrelated))
        self.assertTrue(is_application_related(application_update))

    def test_day_nine_filter_excludes_newsletters_and_job_digests(self) -> None:
        subjects = (
            "Become a pro at your aptitude skills",
            "Confirm your application to prepare for interview questions",
            "Build & Learn AI with AWS for FREE",
            "Last chance! Save on Premium",
            "New jobs: Developer Intern and 7 more jobs",
        )

        for subject in subjects:
            with self.subTest(subject=subject):
                self.assertFalse(
                    is_application_related(
                        InboxMessage(subject, "sender@example.com", subject)
                    )
                )

    def test_day_nine_skips_malformed_model_response(self) -> None:
        response = httpx.Response(
            400,
            request=httpx.Request("POST", "https://api.groq.com"),
        )
        error = BadRequestError(
            "Invalid structured response",
            response=response,
            body={},
        )

        class FailingGraph:
            def invoke(self, *_: object) -> None:
                raise error

        message = InboxMessage(
            "Interview update",
            "recruiter@example.com",
            "Interview scheduled.",
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = DAY_09_TASK._process_email(
                FailingGraph(),
                message,
                {"configurable": {"thread_id": "bad-response"}},
            )

        self.assertIsNone(result)
        self.assertIn("remains unread", output.getvalue())

    def test_sheets_credentials_are_not_needed_for_supabase_save(self) -> None:
        supabase = FakeSupabase()
        from _24b11ai373_driveready_opc_2026.mail2track import integrations

        with patch.dict(
            os.environ,
            {
                "SUPABASE_URL": "https://example.invalid",
                "SUPABASE_KEY": "test",
            },
            clear=True,
        ), patch.object(integrations, "load_dotenv"):
            save_application = integrations.save_application
            result = save_application(self.draft, supabase_client=supabase)

        self.assertEqual(result, "Saved to Supabase.")
        self.assertEqual(
            supabase.applications.saved[0][1],
            "company,role",
        )


if __name__ == "__main__":
    unittest.main()

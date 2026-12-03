import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from _24b11ai373_driveready_opc_2026.mail2track.inbox import (
    InboxMessage,
    is_job_related,
)
from _24b11ai373_driveready_opc_2026.mail2track.models import (
    ApplicationDraft,
    EmailAnalysis,
)
from _24b11ai373_driveready_opc_2026.mail2track.scanner import scan_inbox
from _24b11ai373_driveready_opc_2026.mail2track import scanner
from _24b11ai373_driveready_opc_2026.mail2track.store import InboxStore
from app import _calendar_events, _save_reviewed_application


class Mail2TrackAppTests(unittest.TestCase):
    def test_streamlit_manual_application_form_persists_demo_record(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_path = Path(temporary_directory) / "demo.db"
            with patch.dict(
                os.environ,
                {"MAIL2TRACK_DEMO_DB": str(database_path)},
            ):
                app = AppTest.from_file(
                    Path(__file__).parents[1] / "app.py",
                    default_timeout=20,
                ).run()
                app.sidebar.radio[0].set_value("Emails & applications").run()
                values = {
                    "Company": "Form Test Company",
                    "Role": "Form Test Intern",
                    "Deadline (YYYY-MM-DD or unknown)": "2026-12-20",
                    "Interview date (optional, YYYY-MM-DD)": "2026-12-15",
                }
                for widget in app.text_input:
                    widget.set_value(values[widget.label])
                app.selectbox[0].set_value("shortlisted")
                submit = next(
                    button
                    for button in app.button
                    if button.label == "Add application"
                )
                submit.click().run()
                items = InboxStore(database_path).list_emails()

        self.assertFalse(app.exception)
        record = next(item for item in items if item["company"] == "Form Test Company")
        self.assertEqual(record["status"], "shortlisted")
        self.assertEqual(record["deadline"], "2026-12-20")
        self.assertEqual(record["interview_date"], "2026-12-15")
        self.assertTrue(record["saved"])
        self.assertTrue(
            any("local demo database" in item.value for item in app.success)
        )
        self.assertEqual(
            next(item for item in app.text_input if item.label == "Company").value,
            "",
        )

    def test_sidebar_can_start_and_reopen_separate_chat_sessions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_path = Path(temporary_directory) / "demo.db"
            with patch.dict(
                os.environ,
                {"MAIL2TRACK_DEMO_DB": str(database_path)},
            ):
                app = AppTest.from_file(
                    Path(__file__).parents[1] / "app.py",
                    default_timeout=20,
                ).run()
                app.sidebar.radio[0].set_value("Chats").run()
                first_id = app.session_state["active_chat_id"]
                new_chat = next(
                    button for button in app.button if button.label == "＋ New chat"
                )
                new_chat.click().run()
                second_id = app.session_state["active_chat_id"]
                chat_count = len(InboxStore(database_path).list_chats())

        self.assertFalse(app.exception)
        self.assertNotEqual(first_id, second_id)
        self.assertEqual(chat_count, 2)

    def test_demo_database_seeds_five_emails_and_three_saved_applications(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            store = InboxStore(Path(temporary_directory) / "demo.db")

            self.assertEqual(store.seed_demo_data(date(2026, 12, 3)), 5)
            self.assertEqual(store.seed_demo_data(date(2026, 12, 3)), 0)
            items = store.list_emails()

        self.assertEqual(len(items), 5)
        self.assertEqual(sum(bool(item["selected"]) for item in items), 3)
        self.assertEqual(sum(bool(item["saved"]) for item in items), 3)
        self.assertEqual(
            {item["status"] for item in items if item["saved"]},
            {"rejected", "shortlisted", "interview"},
        )

    def test_demo_save_never_calls_supabase(self) -> None:
        application = ApplicationDraft(
            company="Demo Co",
            role="Software Intern",
            status="applied",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            store = InboxStore(Path(temporary_directory) / "demo.db")
            with patch("app.save_application") as save_to_supabase:
                result = _save_reviewed_application(
                    application,
                    store,
                    "demo:application",
                    demo_mode=True,
                )

        save_to_supabase.assert_not_called()
        self.assertIn("local demo", result)

    def test_manual_application_is_kept_in_the_local_store(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            store = InboxStore(Path(temporary_directory) / "manual.db")
            message_id = store.add_manual_application(
                company="BrightPath",
                role="Software Engineering Intern",
                deadline="2026-12-11",
                status="shortlisted",
                interview_date=None,
                saved=True,
            )
            item = store.list_emails()[0]

        self.assertTrue(message_id.startswith("manual:"))
        self.assertEqual(item["company"], "BrightPath")
        self.assertEqual(item["status"], "shortlisted")
        self.assertTrue(item["selected"])
        self.assertTrue(item["saved"])

    def test_chat_sessions_and_messages_are_saved_separately(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            store = InboxStore(Path(temporary_directory) / "chats.db")
            first = store.create_chat()
            second = store.create_chat()
            store.add_chat_message(first, "user", "Make an interview plan.")
            store.add_chat_message(first, "assistant", "Start with role research.")
            first_messages = store.get_chat_messages(first)
            second_messages = store.get_chat_messages(second)
            first_chat = next(
                chat for chat in store.list_chats() if chat["session_id"] == first
            )

        self.assertEqual(first_chat["title"], "Make an interview plan.")
        self.assertEqual(len(first_messages), 2)
        self.assertEqual(second_messages, [])

    def test_calendar_has_selected_deadline_and_interview(self) -> None:
        events = _calendar_events(
            [
                {
                    "selected": 1,
                    "company": "Acme",
                    "role": "Data Analyst Intern",
                    "subject": "Interview update",
                    "deadline": "2026-12-10",
                    "interview_date": "2026-12-08",
                },
                {
                    "selected": 0,
                    "company": "Ignored",
                    "role": "Role",
                    "subject": "unselected",
                    "deadline": "2026-12-10",
                    "interview_date": None,
                },
            ]
        )

        self.assertIn("Deadline: Acme Data Analyst Intern", events[date(2026, 12, 10)])
        self.assertIn(
            "Interview: Acme Data Analyst Intern",
            events[date(2026, 12, 8)],
        )
        self.assertEqual(len(events), 2)

    def test_store_deduplicates_and_does_not_store_email_body(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            store = InboxStore(Path(temporary_directory) / "inbox.db")
            message = InboxMessage(
                subject="Interview update",
                sender="recruiter@example.com",
                body="PRIVATE BODY THAT MUST NOT BE SAVED",
                message_id="<test-1>",
                received_at="2026-12-02",
            )
            analysis = EmailAnalysis(
                category="application_update",
                likely_application=True,
                summary="Interview invitation received.",
                application={
                    "company": "Acme",
                    "role": "Analyst Intern",
                    "deadline": "2026-12-10",
                    "status": "interview",
                },
                interview_date="2026-12-08",
            )

            self.assertTrue(store.add_analysis("<test-1>", message, analysis))
            self.assertFalse(store.add_analysis("<test-1>", message, analysis))
            self.assertTrue(store.contains("<test-1>"))
            stored = store.list_emails()
            self.assertEqual(len(stored), 1)
            self.assertNotIn("body", stored[0])
            self.assertNotIn(
                "PRIVATE BODY THAT MUST NOT BE SAVED",
                str(stored[0]),
            )

    def test_job_filter_includes_leads_but_excludes_promotions(self) -> None:
        self.assertTrue(
            is_job_related(
                InboxMessage(
                    subject="Software Engineer Intern opening",
                    sender="careers@example.com",
                    body="Apply to our open position.",
                )
            )
        )
        self.assertFalse(
            is_job_related(
                InboxMessage(
                    subject="Last chance: free aptitude course",
                    sender="newsletter@example.com",
                    body="A new job opening.",
                )
            )
        )

    def test_scanner_reports_email_configuration_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            store = InboxStore(Path(temporary_directory) / "inbox.db")
            with patch.object(
                scanner,
                "fetch_recent_messages",
                side_effect=ValueError("Set MAIL_USERNAME and MAIL_APP_PASSWORD."),
            ):
                result = scan_inbox(store)
            latest = store.latest_scan()

        self.assertIn("MAIL_USERNAME", result.error)
        self.assertEqual(latest["found"], 0)
        self.assertTrue(latest["error"])


if __name__ == "__main__":
    unittest.main()

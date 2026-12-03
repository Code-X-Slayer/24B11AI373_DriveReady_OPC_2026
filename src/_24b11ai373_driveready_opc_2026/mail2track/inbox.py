import imaplib
import os
from dataclasses import dataclass
from email import policy
from email.message import Message
from email.parser import BytesParser
from html.parser import HTMLParser
from typing import Callable

from dotenv import load_dotenv


@dataclass(frozen=True)
class InboxMessage:
    subject: str
    sender: str
    body: str
    message_id: str = ""
    received_at: str = ""


APPLICATION_SUBJECT_EXCLUSIONS = (
    "new jobs",
    "job alert",
    "jobs for you",
    "last chance",
    "free ",
    "free!",
    "premium",
    "newsletter",
    "aptitude",
    "course",
    "prepare for",
    "more jobs",
)

APPLICATION_UPDATE_SIGNALS = (
    "your application",
    "application received",
    "application update",
    "application status",
    "thank you for applying",
    "thank you for your application",
    "interview update",
    "interview invitation",
    "interview scheduled",
    "interview is scheduled",
    "shortlisted",
    "offer letter",
    "job offer",
    "we regret to inform",
    "application was rejected",
    "rejected your application",
)

JOB_EMAIL_SUBJECT_EXCLUSIONS = (
    "last chance",
    "free ",
    "free!",
    "premium",
    "aptitude",
    "course",
    "prepare for",
    "discount",
    "webinar",
)

JOB_EMAIL_SUBJECT_SIGNALS = (
    "application",
    "applied",
    "interview",
    "shortlisted",
    "job",
    "intern",
    "recruit",
    "offer",
    "hiring",
    "deadline",
    "opening",
    "vacancy",
    "position",
    "career",
)


class _HTMLText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _decode_part(part: Message) -> str:
    payload = part.get_payload(decode=True)
    if payload is None:
        return ""
    charset = part.get_content_charset() or "utf-8"
    return payload.decode(charset, errors="replace")


def parse_message(raw_message: bytes) -> InboxMessage:
    message = BytesParser(policy=policy.default).parsebytes(raw_message)
    plain_text: list[str] = []
    html_text: list[str] = []
    parts = message.walk() if message.is_multipart() else [message]

    for part in parts:
        if part.get_content_disposition() == "attachment":
            continue
        content_type = part.get_content_type()
        if content_type not in {"text/plain", "text/html"}:
            continue
        decoded = _decode_part(part)
        if content_type == "text/plain":
            plain_text.append(decoded)
        else:
            parser = _HTMLText()
            parser.feed(decoded)
            html_text.append(" ".join(parser.parts))

    body = "\n".join(plain_text or html_text).strip()
    if len(body) > 20_000:
        body = f"{body[:20_000]}\n[Email body truncated.]"
    return InboxMessage(
        subject=str(message.get("subject", "")),
        sender=str(message.get("from", "")),
        body=body,
        message_id=str(message.get("message-id", "")).strip(),
        received_at=str(message.get("date", "")).strip(),
    )


def is_application_related(message: InboxMessage) -> bool:
    subject = message.subject.casefold()
    if any(signal in subject for signal in APPLICATION_SUBJECT_EXCLUSIONS):
        return False

    searchable_text = f"{subject}\n{message.body}".casefold()
    return any(signal in searchable_text for signal in APPLICATION_UPDATE_SIGNALS)


def is_job_related(message: InboxMessage) -> bool:
    subject = message.subject.casefold()
    if any(signal in subject for signal in JOB_EMAIL_SUBJECT_EXCLUSIONS):
        return False
    if any(signal in subject for signal in JOB_EMAIL_SUBJECT_SIGNALS):
        return True

    searchable_text = message.body.casefold()
    return any(signal in searchable_text for signal in APPLICATION_UPDATE_SIGNALS)


def _fetch_messages(
    *,
    limit: int | None = None,
    search_criterion: str,
    imap_factory: Callable[..., imaplib.IMAP4_SSL] = imaplib.IMAP4_SSL,
) -> list[InboxMessage]:
    """Fetch a bounded set of Gmail messages without changing mailbox state."""
    load_dotenv()
    username = os.getenv("MAIL_USERNAME")
    password = os.getenv("MAIL_APP_PASSWORD")
    if not username or not password:
        raise ValueError(
            "Set MAIL_USERNAME and MAIL_APP_PASSWORD in the environment or .env file."
        )
    password = password.strip().replace(" ", "")

    try:
        message_limit = (
            int(os.getenv("MAIL_MAX_MESSAGES", "30")) if limit is None else limit
        )
    except ValueError as error:
        raise ValueError("MAIL_MAX_MESSAGES must be a positive integer.") from error
    if message_limit < 1:
        raise ValueError("The unread email limit must be a positive integer.")

    host = os.getenv("MAIL_IMAP_HOST", "imap.gmail.com")
    try:
        port = int(os.getenv("MAIL_IMAP_PORT", "993"))
    except ValueError as error:
        raise ValueError("MAIL_IMAP_PORT must be an integer.") from error

    connection = imap_factory(host, port)
    try:
        connection.login(username, password)
        status, _ = connection.select(
            os.getenv("MAIL_FOLDER", "INBOX"),
            readonly=True,
        )
        if status != "OK":
            raise RuntimeError(
                "Could not open the configured mailbox in read-only mode."
            )
        status, data = connection.search(None, search_criterion)
        if status != "OK":
            raise RuntimeError("Could not search the configured mailbox.")

        message_ids = (data[0] or b"").split()[-message_limit:]
        messages = []
        for message_id in message_ids:
            status, fetched = connection.fetch(message_id, "(BODY.PEEK[])")
            if status != "OK":
                raise RuntimeError(
                    f"Could not fetch unread email UID {message_id.decode()}."
                )
            raw_message = next(
                (
                    item[1]
                    for item in fetched
                    if isinstance(item, tuple) and isinstance(item[1], bytes)
                ),
                None,
            )
            if raw_message is not None:
                messages.append(parse_message(raw_message))
        return messages
    finally:
        try:
            connection.logout()
        except imaplib.IMAP4.error:
            pass


def fetch_unread_messages(
    *,
    limit: int | None = None,
    imap_factory: Callable[..., imaplib.IMAP4_SSL] = imaplib.IMAP4_SSL,
) -> list[InboxMessage]:
    """Fetch unread email without changing mailbox flags or contents."""
    return _fetch_messages(
        limit=limit,
        search_criterion="UNSEEN",
        imap_factory=imap_factory,
    )


def fetch_recent_messages(
    *,
    limit: int | None = None,
    imap_factory: Callable[..., imaplib.IMAP4_SSL] = imaplib.IMAP4_SSL,
) -> list[InboxMessage]:
    """Fetch recent read or unread email without changing mailbox state."""
    return _fetch_messages(
        limit=limit,
        search_criterion="ALL",
        imap_factory=imap_factory,
    )

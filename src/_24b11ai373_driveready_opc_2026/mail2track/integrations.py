import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from _24b11ai373_driveready_opc_2026.mail2track.models import ApplicationDraft

SHEET_HEADERS = ["company", "role", "deadline", "status"]


def create_llm() -> Any:
    load_dotenv()
    if not os.getenv("GROQ_API_KEY"):
        raise ValueError("Set GROQ_API_KEY in the environment or .env file.")

    from langchain_groq import ChatGroq

    return ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        temperature=0.2,
        max_retries=3,
    )


def create_supabase_client() -> Any:
    load_dotenv()
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        raise ValueError(
            "Set SUPABASE_URL and SUPABASE_KEY in the environment or .env file."
        )

    from supabase import create_client

    return create_client(url, key)


def _write_google_sheet(application: ApplicationDraft) -> None:
    credential_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
    spreadsheet_id = os.getenv("GOOGLE_SHEETS_ID")
    if not credential_file or not spreadsheet_id:
        raise ValueError(
            "Set both GOOGLE_SERVICE_ACCOUNT_FILE and GOOGLE_SHEETS_ID to enable "
            "the Google Sheets mirror."
        )
    if not Path(credential_file).is_file():
        raise FileNotFoundError(
            f"Google service-account credentials file was not found: {credential_file}"
        )

    import gspread

    sheet = gspread.service_account(filename=credential_file).open_by_key(
        spreadsheet_id
    )
    worksheet = sheet.worksheet(os.getenv("GOOGLE_SHEETS_WORKSHEET", "Applications"))
    if worksheet.row_values(1) != SHEET_HEADERS:
        worksheet.update("A1:D1", [SHEET_HEADERS], value_input_option="RAW")

    values = [
        application.company,
        application.role,
        application.deadline,
        application.status,
    ]
    for row_number, row in enumerate(worksheet.get_all_records(), start=2):
        if (
            str(row.get("company", "")).strip().casefold()
            == application.company.casefold()
            and str(row.get("role", "")).strip().casefold()
            == application.role.casefold()
        ):
            worksheet.update(
                f"A{row_number}:D{row_number}",
                [values],
                value_input_option="RAW",
            )
            return

    worksheet.append_row(values, value_input_option="RAW")


def save_application(
    application: ApplicationDraft,
    *,
    supabase_client: Any | None = None,
    sheet_writer: Any | None = None,
) -> str:
    """Upsert in Supabase and optionally mirror the record to Google Sheets."""
    missing = application.missing_fields()
    if missing:
        raise ValueError(f"Cannot save an application missing: {', '.join(missing)}.")

    client = (
        supabase_client if supabase_client is not None else create_supabase_client()
    )
    client.table("applications").upsert(
        {
            "company": application.company,
            "role": application.role,
            "deadline": application.deadline,
            "status": application.status,
        },
        on_conflict="company,role",
    ).execute()

    load_dotenv()
    sheets_configured = bool(
        os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE") or os.getenv("GOOGLE_SHEETS_ID")
    )
    if not sheets_configured and sheet_writer is None:
        return "Saved to Supabase."

    try:
        (sheet_writer or _write_google_sheet)(application)
    except Exception as error:
        raise RuntimeError(
            f"Saved to Supabase, but the Google Sheets mirror failed: {error}"
        ) from error

    return "Saved to Supabase and mirrored to Google Sheets."

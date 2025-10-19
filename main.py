"""Streamlit entrypoint for multi-agent email drafting pipeline."""
from __future__ import annotations

import json
import logging
import os
from functools import lru_cache
from pathlib import Path
from datetime import datetime, timezone, timedelta
import html
import pickle
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional, TypedDict

import faiss
import numpy as np
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph
from pypdf import PdfReader
import textwrap

from company import CompanyScraper
from bedrock_client import get_llm_client, get_bedrock_client


load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
LOGGER = logging.getLogger("pipeline")


class PipelineState(TypedDict, total=False):
    csv_path: str
    rows: List[Dict[str, Any]]
    company_info: Dict[str, Dict[str, Any]]
    email_drafts: List[Dict[str, Any]]
    supervisor_decision: str
    current_company_url: Optional[str]
    errors: List[str]
    metadata: Dict[str, Any]


def ensure_required_env() -> None:
    mandatory = ["SMTP_USER", "SMTP_PASS", "APIFY_API_KEY"]
    missing = [key for key in mandatory if not os.getenv(key)]
    if missing:
        LOGGER.warning("Missing environment keys: %s", ", ".join(missing))

    # Check for AWS Bedrock credentials
    if not os.getenv("AWS_ACCESS_KEY_ID") and not os.getenv("AWS_PROFILE"):
        LOGGER.warning("Set AWS_ACCESS_KEY_ID or AWS_PROFILE for Bedrock")


@lru_cache(maxsize=1)
def get_company_scraper() -> CompanyScraper:
    return CompanyScraper()


DATA_DIR = Path("data")
SENT_EMAILS_PATH = DATA_DIR / "sent_emails.json"
SYNCED_EMAILS_PATH = DATA_DIR / "simple_email_sync.json"
INBOX_CACHE_PATH = DATA_DIR / "gmail_inbox.json"
FAISS_INDEX_PATH = DATA_DIR / "apple_faiss.index"
FAISS_METADATA_PATH = DATA_DIR / "apple_faiss_meta.pkl"
APPLE_PDF_PATH = Path("apple_full_product_details.pdf")
HANDLED_MESSAGES_PATH = DATA_DIR / "handled_messages.json"
FOLLOWUPS_PATH = DATA_DIR / "followups.json"
CHAT_LEAD_CSV = DATA_DIR / "chat_leads.csv"

CHAT_REQUIRED_FIELDS = [
    "Name",
    "Email",
    "Company",
    "Job Title",
    "Website",
]

FOLLOWUP_SCHEDULE = [
    {"name": "followup1", "delay": 240},
    {"name": "followup2", "delay": 350},
    {"name": "followup3", "delay": 600},
]
DEAD_LEAD_GRACE_SECONDS = 600


def load_inbox_from_csv(csv_path: Path) -> List[Dict[str, Any]]:
    if not csv_path or not csv_path.exists():
        return []

    try:
        df = pd.read_csv(csv_path)
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("Failed to load inbox CSV %s: %s", csv_path, exc)
        return []

    messages: List[Dict[str, Any]] = []
    for row in df.fillna("").to_dict(orient="records"):
        sender = row.get("From") or row.get("Email") or row.get("Sender") or "Unknown"
        subject = row.get("Subject") or f"Message from {row.get('Name', sender)}"
        date = row.get("Date") or row.get("Timestamp") or ""
        body = row.get("Body") or row.get("Message") or json.dumps(row, indent=2)
        snippet = row.get("Snippet") or textwrap.shorten(body, width=140, placeholder="…")
        recipients_raw = row.get("To") or row.get("Recipient") or row.get("Email") or ""
        recipients = [recipient.strip() for recipient in recipients_raw.split(",") if recipient.strip()]
        dt = parse_message_datetime(date)
        messages.append(
            {
                "sender": sender,
                "subject": subject,
                "date": date,
                "body": body,
                "snippet": snippet,
                "recipients": recipients,
                "timestamp": dt.isoformat() if dt else None,
                "raw": row,
            }
        )

    return messages


def load_sent_emails() -> List[Dict[str, Any]]:
    if not SENT_EMAILS_PATH.exists():
        return []
    try:
        with SENT_EMAILS_PATH.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("Failed to load sent emails log: %s", exc)
        return []


def save_sent_emails(entries: List[Dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with SENT_EMAILS_PATH.open("w", encoding="utf-8") as handle:
        json.dump(entries, handle, indent=2)


def load_drafts() -> List[Dict[str, Any]]:
    if "edited_drafts" in st.session_state:
        return st.session_state.get("edited_drafts", [])
    pipeline_state = st.session_state.get("pipeline_state")
    return (pipeline_state or {}).get("email_drafts", [])


def load_synced_emails() -> List[Dict[str, Any]]:
    if not SYNCED_EMAILS_PATH.exists():
        return []
    try:
        with SYNCED_EMAILS_PATH.open("r", encoding="utf-8") as handle:
            records = json.load(handle)
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("Failed to load synced emails: %s", exc)
        return []

    return transform_gmail_messages(records)


def parse_message_datetime(value: str) -> Optional[datetime]:
    if not value:
        return None
    try:
        dt = parsedate_to_datetime(value)
        if dt is None:
            return None
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone()
    except (TypeError, ValueError, IndexError):
        return None


def format_message_date(value: str) -> str:
    dt = parse_message_datetime(value)
    if not dt:
        return value or ""
    return dt.strftime("%b %d %H:%M")


def format_iso_timestamp(value: str) -> str:
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone()
        return dt.strftime("%b %d %H:%M")
    except ValueError:
        return value


def parse_iso_datetime(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def schedule_auto_reload(seconds: int) -> None:
    st.components.v1.html(
        f"<script>setTimeout(function() {{ window.location.reload(); }}, {seconds * 1000});</script>",
        height=0,
    )


def clean_email_body(body: str) -> str:
    if not body:
        return ""

    cleaned_lines: List[str] = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped:
            cleaned_lines.append("")
            continue

        if stripped.startswith(">"):  # quoted previous message
            continue

        lower = stripped.lower()
        if lower.startswith("on ") and "wrote:" in lower:
            break

        cleaned_lines.append(line)

    cleaned = "\n".join(cleaned_lines).strip()
    return cleaned or body


def build_thread_key(recipient: str, subject: str) -> str:
    return f"{recipient.lower()}::{normalize_subject(subject)}"


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 200) -> List[str]:
    tokens = text.split()
    chunks: List[str] = []
    start = 0
    while start < len(tokens):
        end = min(len(tokens), start + chunk_size)
        chunk = " ".join(tokens[start:end]).strip()
        if chunk:
            chunks.append(chunk)
        if end == len(tokens):
            break
        start = max(0, end - overlap)
    return chunks


def get_pdf_chunks() -> List[str]:
    if not APPLE_PDF_PATH.exists():
        raise FileNotFoundError("apple_full_product_details.pdf not found")
    reader = PdfReader(str(APPLE_PDF_PATH))
    text = "\n".join((page.extract_text() or "") for page in reader.pages)
    return chunk_text(text)


def embed_texts(texts: List[str]) -> np.ndarray:
    if not texts:
        return np.zeros((0, 1536), dtype="float32")
    
    # Use Bedrock Titan Embeddings
    bedrock_client = get_bedrock_client()
    embeddings = bedrock_client.generate_embeddings(texts)
    return np.array(embeddings, dtype="float32")


@lru_cache(maxsize=1)
def load_faiss_index() -> tuple[faiss.IndexFlatL2, List[Dict[str, Any]]]:
    if FAISS_INDEX_PATH.exists() and FAISS_METADATA_PATH.exists():
        index = faiss.read_index(str(FAISS_INDEX_PATH))
        with FAISS_METADATA_PATH.open("rb") as handle:
            metadata = pickle.load(handle)
        return index, metadata

    chunks = get_pdf_chunks()
    embeddings = embed_texts(chunks)
    if embeddings.size == 0:
        raise RuntimeError("No embeddings generated for PDF")

    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)

    metadata = [{"text": chunk} for chunk in chunks]

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(FAISS_INDEX_PATH))
    with FAISS_METADATA_PATH.open("wb") as handle:
        pickle.dump(metadata, handle)

    return index, metadata


def query_product_knowledge(question: str, top_k: int = 5) -> str:
    index, metadata = load_faiss_index()
    query_vector = embed_texts([question])
    if query_vector.size == 0:
        return ""
    top_k = min(top_k, index.ntotal)
    if top_k == 0:
        return ""
    distances, indices = index.search(query_vector, top_k)
    context_parts: List[str] = []
    for idx in indices[0]:
        if idx == -1:
            continue
        if 0 <= idx < len(metadata):
            context_parts.append(metadata[idx]["text"])
    return "\n\n".join(context_parts)


def generate_product_reply(subject: str, question: str, recipient: str) -> Dict[str, Any]:
    context = query_product_knowledge(question)
    context_available = bool(context.strip())
    if not context_available:
        context = "Knowledge base did not contain a direct answer."

    client = get_llm_client()
    response = client.chat.completions.create(
        model=os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0"),
        temperature=0.2,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an Apple product specialist drafting a helpful email reply. "
                    "Use the provided context when it contains relevant product data. "
                    "If the context is empty or states that no answer exists, rely on your "
                    "general Apple product knowledge to craft a helpful, truthful reply."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Question: {question}\n\n"
                    f"Context from knowledge base:\n{context}\n\n"
                    "Draft a concise, friendly reply email that addresses the user's request."
                ),
            },
        ],
    )
    body = (response.choices[0].message.content or "").strip()
    subject_line = subject if subject.lower().startswith("re:") else f"Re: {subject}"
    return {
        "recipient_email": recipient,
        "subject": subject_line,
        "body": body,
        "metadata": {
            "source": "knowledge_base",
            "context_used": context,
            "context_available": context_available,
        },
    }


def transform_gmail_messages(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    messages: List[Dict[str, Any]] = []
    for item in records:
        body = item.get("body") or item.get("snippet", "")
        recipients_raw = item.get("to") or item.get("to_", "")
        recipients = [recipient.strip() for recipient in recipients_raw.split(",") if recipient.strip()]
        date_value = item.get("date", "")
        dt = parse_message_datetime(date_value)
        messages.append(
            {
                "sender": item.get("from") or item.get("from_", "Unknown"),
                "subject": item.get("subject", "No subject"),
                "date": date_value,
                "body": body,
                "snippet": textwrap.shorten(body, width=140, placeholder="…"),
                "recipients": recipients,
                "timestamp": dt.isoformat() if dt else None,
                "message_id": item.get("id") or item.get("message_id"),
                "in_reply_to": item.get("in_reply_to") or item.get("in-reply-to"),
                "references": item.get("references"),
                "thread_id": item.get("thread_id"),
                "gmail_message_id": item.get("gmail_message_id"),
                "raw": item,
            }
        )
    return messages


def load_cached_gmail_inbox() -> List[Dict[str, Any]]:
    if not INBOX_CACHE_PATH.exists():
        return []
    try:
        with INBOX_CACHE_PATH.open("r", encoding="utf-8") as handle:
            records = json.load(handle)
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("Failed to load cached Gmail inbox: %s", exc)
        return []
    return transform_gmail_messages(records)


def sync_gmail_inbox(limit: int = 50) -> List[Dict[str, Any]]:
    try:
        from mail_sync import fetch_folders_messages
    except ImportError as exc:
        raise RuntimeError("mail_sync module unavailable for Gmail sync") from exc

    try:
        folders = ["INBOX", "[Gmail]/Sent Mail", "[Gmail]/All Mail"]
        records = fetch_folders_messages(folders=folders, limit=limit)
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"Failed to fetch Gmail inbox: {exc}") from exc

    deduped: Dict[str, Dict[str, Any]] = {}
    for record in records:
        key = (
            record.get("gmail_message_id")
            or record.get("id")
            or f"{record.get('folder','')}::{record.get('date','')}::{record.get('subject','')}"
        )
        existing = deduped.get(key)
        if existing:
            existing_dt = parse_message_datetime(existing.get("date", "")) or datetime.min.replace(tzinfo=timezone.utc)
            current_dt = parse_message_datetime(record.get("date", "")) or existing_dt
            if current_dt >= existing_dt:
                deduped[key] = record
        else:
            deduped[key] = record

    records = list(deduped.values())

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with INBOX_CACHE_PATH.open("w", encoding="utf-8") as handle:
        json.dump(records, handle, indent=2)

    return transform_gmail_messages(records)


def normalize_subject(subject: str) -> str:
    if not subject:
        return ""
    lowered = subject.lower().strip()
    prefixes = ("re:", "fw:", "fwd:")
    while any(lowered.startswith(prefix) for prefix in prefixes):
        for prefix in prefixes:
            if lowered.startswith(prefix):
                subject = subject[len(prefix) :].lstrip()
                lowered = subject.lower().strip()
                break
    return subject.strip()


def collect_participants(message: Dict[str, Any]) -> List[str]:
    participants = set()
    sender = message.get("sender")
    if sender:
        participants.add(sender)
    for recipient in message.get("recipients", []) or []:
        participants.add(recipient)
    return sorted(participants)


def build_threads(messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    threads: Dict[str, Dict[str, Any]] = {}
    for message in messages:
        subject = message.get("subject", "(No subject)")
        normalized_subject = normalize_subject(subject)
        participants = collect_participants(message)
        thread_identifier = (
            message.get("thread_id")
            or message.get("raw", {}).get("thread_id")
            or message.get("message_id")
        )

        if not thread_identifier:
            thread_identifier = f"{normalized_subject.lower()}::{','.join(participants)}"

        thread = threads.setdefault(
            thread_identifier,
            {
                "thread_id": thread_identifier,
                "subject": subject,
                "normalized_subject": normalized_subject or subject,
                "participants": set(participants),
                "messages": [],
            },
        )

        thread["participants"].update(participants)

        dt = parse_message_datetime(message.get("date", ""))
        message_copy = dict(message)
        message_copy["parsed_date"] = dt or datetime.now(timezone.utc)
        thread["messages"].append(message_copy)

    assembled_threads: List[Dict[str, Any]] = []
    for thread in threads.values():
        thread["messages"].sort(key=lambda msg: msg.get("parsed_date"))
        last_message = thread["messages"][-1]
        participants = sorted(thread["participants"])
        assembled_threads.append(
            {
                "thread_id": thread["thread_id"],
                "subject": last_message.get("subject", thread["subject"]),
                "participants": participants,
                "messages": thread["messages"],
                "last_message": last_message,
                "snippet": last_message.get("snippet")
                or textwrap.shorten(last_message.get("body", ""), width=140, placeholder="…"),
            }
        )

    assembled_threads.sort(
        key=lambda thread: thread["last_message"].get("parsed_date"),
        reverse=True,
    )
    return assembled_threads


def extract_company_url(row: Dict[str, Any]) -> Optional[str]:
    for key in ("website", "Website", "company_website", "Company Website", "URL", "url"):
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def supervisor_node(state: PipelineState) -> PipelineState:
    updated: PipelineState = dict(state)
    errors = updated.setdefault("errors", [])
    metadata = updated.setdefault("metadata", {})
    try:
        if "rows" not in updated:
            csv_path = updated.get("csv_path")
            if not csv_path:
                raise ValueError("CSV path not provided to supervisor")
            df = pd.read_csv(csv_path)
            updated["rows"] = df.fillna("").to_dict(orient="records")
            updated.setdefault("company_info", {})
            updated.setdefault("email_drafts", [])

        # Skip company scraping - create basic company info from CSV data
        for row in updated["rows"]:
            url = extract_company_url(row)
            if url and url not in updated["company_info"]:
                # Create basic company info without scraping
                company_name = row.get("Company") or row.get("company") or "Company"
                updated["company_info"][url] = {
                    "company_url": url,
                    "company_name": company_name,
                    "description": f"Information from CSV for {company_name}",
                    "full_content": f"Company: {company_name}, Website: {url}",
                    "scraping_status": "skipped"
                }

        if not updated.get("email_drafts"):
            if metadata.get("email_generation_failed"):
                updated["supervisor_decision"] = "ui_dispatch"
                return updated
            updated["supervisor_decision"] = "write_emails"
            return updated

        updated["supervisor_decision"] = "ui_dispatch"
        return updated
    except Exception as exc:
        msg = f"Supervisor error: {exc}"
        LOGGER.exception(msg)
        errors.append(msg)
        updated["supervisor_decision"] = "ui_dispatch"
        return updated


def scrape_company_node(state: PipelineState) -> PipelineState:
    updated: PipelineState = dict(state)
    errors = updated.setdefault("errors", [])
    url = updated.get("current_company_url")
    if not url:
        errors.append("Scraper invoked without target URL")
        return updated

    try:
        scraper = get_company_scraper()
        info = scraper.scrape_company_website(url)
        updated.setdefault("company_info", {})[url] = info
    except Exception as exc:  # noqa: BLE001
        msg = f"Company scrape failed for {url}: {exc}"
        LOGGER.exception(msg)
        errors.append(msg)
        updated.setdefault("company_info", {})[url] = {
            "company_url": url,
            "error": str(exc),
        }
    finally:
        updated.pop("current_company_url", None)

    return updated


def parse_json_content(raw_content: str) -> List[Dict[str, Any]]:
    try:
        return json.loads(raw_content)
    except json.JSONDecodeError:
        start = raw_content.find("[")
        end = raw_content.rfind("]")
        if start != -1 and end != -1 and end > start:
            snippet = raw_content[start : end + 1]
            try:
                return json.loads(snippet)
            except json.JSONDecodeError as exc:  # noqa: BLE001
                raise ValueError("Unable to parse JSON from model output") from exc
        raise ValueError("Model output missing JSON content")


def build_email_prompt(rows: List[Dict[str, Any]], company_info: Dict[str, Dict[str, Any]]) -> str:
    payload = {
        "task": "Generate personalized outreach emails for each row in `rows`.",
        "rows": rows,
        "company_info": company_info,
        "output_schema": {
            "drafts": [
                {
                    "recipient_name": "string",
                    "recipient_email": "string",
                    "subject": "string",
                    "body": "string",
                    "metadata": {
                        "company_url": "string",
                        "company_name": "string",
                        "notes": "string",
                    },
                }
            ]
        },
        "guidelines": [
            "Use the company insights when relevant",
            "Keep the tone friendly, concise, and value-driven",
            "Always include a clear next-step call to action",
        ],
    }
    return payload


def write_emails_node(state: PipelineState) -> PipelineState:
    updated: PipelineState = dict(state)
    errors = updated.setdefault("errors", [])
    metadata = updated.setdefault("metadata", {})
    rows = updated.get("rows", [])
    company_info = updated.get("company_info", {})
    if not rows:
        errors.append("Email writer invoked without rows")
        return updated

    # Clear previous generation flags
    metadata.pop("email_generation_failed", None)
    metadata.pop("email_error", None)
    metadata.pop("llm_provider", None)

    prompt = build_email_prompt(rows, company_info)

    try:
        client = get_llm_client()
        response = client.chat.completions.create(
            model=os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0"),
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert SDR writing personalized cold emails. "
                        "Output must be valid JSON matching the provided schema."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(prompt, ensure_ascii=False),
                },
            ],
        )
        content = response.choices[0].message.content or "{}"
        payload = json.loads(content)

        drafts = normalize_draft_payload(payload)
        updated["email_drafts"] = drafts
        metadata["llm_provider"] = "bedrock"
    except Exception as exc:  # noqa: BLE001
        msg = f"Bedrock email drafting failed: {exc}"
        LOGGER.exception(msg)
        errors.append(msg)
        metadata["email_generation_failed"] = True
        metadata["email_error"] = str(exc)
        updated["email_drafts"] = []

    return updated


def ui_dispatch_node(state: PipelineState) -> PipelineState:
    updated: PipelineState = dict(state)
    updated.setdefault("metadata", {})["ui_status"] = "ready"
    return updated


def build_graph() -> Any:
    workflow: StateGraph = StateGraph(PipelineState)
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("scrape_company", scrape_company_node)
    workflow.add_node("write_emails", write_emails_node)
    workflow.add_node("ui_dispatch", ui_dispatch_node)

    workflow.add_edge(START, "supervisor")
    workflow.add_edge("scrape_company", "supervisor")
    workflow.add_edge("write_emails", "supervisor")
    workflow.add_edge("ui_dispatch", END)

    def route(state: PipelineState) -> str:
        decision = state.get("supervisor_decision", "ui_dispatch")
        return decision

    workflow.add_conditional_edges(
        "supervisor",
        route,
        {
            "scrape_company": "scrape_company",
            "write_emails": "write_emails",
            "ui_dispatch": "ui_dispatch",
        },
    )

    return workflow.compile()


@lru_cache(maxsize=1)
def get_compiled_graph() -> Any:
    return build_graph()


def run_pipeline(csv_path: Path) -> PipelineState:
    graph = get_compiled_graph()
    initial_state: PipelineState = {
        "csv_path": str(csv_path),
        "company_info": {},
        "email_drafts": [],
        "errors": [],
    }
    return graph.invoke(initial_state)


def send_email_via_smtp(subject: str, body: str, recipient: str) -> None:
    import smtplib
    from email.mime.text import MIMEText

    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")

    if not smtp_user or not smtp_pass:
        raise RuntimeError("SMTP credentials missing")

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = recipient

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)


def record_sent_email(subject: str, body: str, recipient: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    # Use isoformat() which includes timezone, or replace +00:00 with Z for consistency
    timestamp = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    
    sent_entry = {
        "recipient": recipient,
        "subject": subject,
        "body": body,
        "timestamp": timestamp,
        "metadata": metadata,
    }

    existing = load_sent_emails()
    existing.append(sent_entry)
    save_sent_emails(existing)
    return sent_entry


def schedule_followups_for_draft(draft: Dict[str, Any], sent_entry: Dict[str, Any]) -> None:
    recipient = draft.get("recipient_email") or draft.get("recipient") or draft.get("to")
    subject = draft.get("subject", "")
    if not recipient or not subject:
        return

    followups = load_followups()
    recipient_lower = recipient.lower()
    thread_key = build_thread_key(recipient, subject)

    if any(entry.get("thread_key") == thread_key and not entry.get("completed") for entry in followups):
        return

    followups.append(
        {
            "recipient": recipient,
            "recipient_lower": recipient_lower,
            "subject": subject,
            "thread_key": thread_key,
            "initial_body": draft.get("body", ""),
            "initial_sent_at": sent_entry["timestamp"],
            "followups": [
                {
                    "name": item["name"],
                    "delay": item["delay"],
                    "sent_at": None,
                    "body": None,
                }
                for item in FOLLOWUP_SCHEDULE
            ],
            "completed": False,
            "dead_lead": False,
        }
    )

    save_followups(followups)


def send_email(draft: Dict[str, Any]) -> Dict[str, Any]:
    recipient = draft.get("recipient_email") or draft.get("recipient") or draft.get("to")
    if not recipient:
        raise ValueError("Draft is missing recipient email")

    subject = draft.get("subject", "")
    body = draft.get("body", "")

    send_email_via_smtp(subject, body, recipient)

    sent_entry = record_sent_email(subject, body, recipient, draft.get("metadata", {}))
    schedule_followups_for_draft(draft, sent_entry)
    return sent_entry


def generate_followup_email(
    entry: Dict[str, Any], stage: Dict[str, Any]
) -> Dict[str, str]:
    client = get_llm_client()

    prior_messages = [entry.get("initial_body", "")] + [
        item.get("body", "")
        for item in entry.get("followups", [])
        if item.get("body")
    ]
    prior_text = "\n\n".join(text for text in prior_messages if text)

    stage_instruction = {
        "followup1": "This is the first follow-up sent shortly after the initial outreach.",
        "followup2": "This is the second follow-up; mention that you're checking in again politely.",
        "followup3": "This is the final follow-up before marking a lead inactive.",
    }.get(stage["name"], "Send a friendly follow-up.")

    response = client.chat.completions.create(
        model=os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0"),
        temperature=0.4,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert SDR following up with a prospect. "
                    "Write a short, polite email, include value, and a clear call to action."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Prospect email thread subject: {entry['subject']}\n"
                    f"Recipient: {entry['recipient']}\n"
                    f"Stage: {stage_instruction}\n"
                    "Here are previous emails we have sent (latest last):\n"
                    f"{prior_text}\n\n"
                    "Provide only the email body."
                ),
            },
        ],
    )
    body = (response.choices[0].message.content or "").strip()
    subject = entry["subject"] if entry["subject"].lower().startswith("re:") else f"Re: {entry['subject']}"
    return {"subject": subject, "body": body}


def send_followup_email(entry: Dict[str, Any], stage: Dict[str, Any]) -> None:
    import time
    # Add delay to prevent API throttling
    time.sleep(2)
    
    payload = generate_followup_email(entry, stage)
    send_email_via_smtp(payload["subject"], payload["body"], entry["recipient"])
    metadata = {
        "source": "followup_sequence",
        "followup_stage": stage["name"],
        "thread_key": entry["thread_key"],
    }
    sent_entry = record_sent_email(payload["subject"], payload["body"], entry["recipient"], metadata)
    stage["sent_at"] = sent_entry["timestamp"]
    stage["body"] = payload["body"]


def parse_timestamp_safe(timestamp_str: str) -> datetime:
    """Safely parse timestamp string, handling various formats."""
    if not timestamp_str:
        return datetime.now(timezone.utc)
    
    # Remove 'Z' suffix if present and replace with +00:00
    if timestamp_str.endswith('Z'):
        timestamp_str = timestamp_str[:-1] + '+00:00'
    
    # If already has timezone info, don't add it again
    if '+' not in timestamp_str and '-' not in timestamp_str[-6:]:
        timestamp_str = timestamp_str + '+00:00'
    
    try:
        dt = datetime.fromisoformat(timestamp_str)
        return dt.astimezone(timezone.utc)
    except ValueError as e:
        LOGGER.error(f"Failed to parse timestamp '{timestamp_str}': {e}")
        return datetime.now(timezone.utc)


def evaluate_followups(messages: List[Dict[str, Any]]) -> None:
    followups = load_followups()
    if not followups:
        return

    now = datetime.now(timezone.utc)
    modified = False
    smtp_user = (os.getenv("SMTP_USER") or "").lower()

    for entry in followups:
        if entry.get("completed") or entry.get("dead_lead"):
            continue

        recipient = entry.get("recipient_lower") or entry["recipient"].lower()
        thread_key = entry["thread_key"]

        # Detect replies
        reply_found = False
        for message in messages:
            sender = (message.get("sender") or "").lower()
            if not sender or sender == smtp_user:
                continue
            if sender != recipient:
                continue
            subject = message.get("subject", "")
            if build_thread_key(message.get("sender", ""), subject) != thread_key:
                continue
            reply_found = True
            break

        if reply_found:
            LOGGER.info("Reply detected for %s, stopping follow-up sequence", thread_key)
            entry["completed"] = True
            modified = True
            continue

        prev_time = parse_timestamp_safe(entry["initial_sent_at"])

        for stage in entry.get("followups", []):
            sent_at = stage.get("sent_at")
            if sent_at:
                prev_time = parse_timestamp_safe(sent_at)
                continue

            due_time = prev_time + timedelta(seconds=stage.get("delay", 0))
            if now >= due_time:
                LOGGER.info("Sending %s for thread %s", stage["name"], thread_key)
                try:
                    send_followup_email(entry, stage)
                    modified = True
                    prev_time = parse_timestamp_safe(stage["sent_at"])
                except Exception as e:
                    LOGGER.error(f"Failed to send follow-up for {thread_key}: {e}")
                    # Continue processing other follow-ups instead of crashing
                    continue
                continue
            break
        else:
            last_stage = entry.get("followups", [])[-1]
            if last_stage.get("sent_at"):
                last_time = parse_timestamp_safe(last_stage["sent_at"])
                if now >= last_time + timedelta(seconds=DEAD_LEAD_GRACE_SECONDS):
                    entry["dead_lead"] = True
                    modified = True
                    LOGGER.info("Marked thread %s as dead lead", thread_key)

    if modified:
        save_followups(followups)


def load_handled_messages() -> set[str]:
    if not HANDLED_MESSAGES_PATH.exists():
        return set()
    try:
        with HANDLED_MESSAGES_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError:
        return set()
    return set(data)


def save_handled_messages(ids: set[str]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with HANDLED_MESSAGES_PATH.open("w", encoding="utf-8") as handle:
        json.dump(sorted(ids), handle, indent=2)


def load_followups() -> List[Dict[str, Any]]:
    if not FOLLOWUPS_PATH.exists():
        return []
    try:
        with FOLLOWUPS_PATH.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except json.JSONDecodeError:
        LOGGER.warning("Failed to load followups log; starting fresh")
        return []


def save_followups(entries: List[Dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with FOLLOWUPS_PATH.open("w", encoding="utf-8") as handle:
        json.dump(entries, handle, indent=2)


UPLOAD_DIR = Path(".streamlit_uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


def cache_drafts(drafts: List[Dict[str, Any]]) -> None:
    st.session_state["edited_drafts"] = drafts
    pipeline_state = st.session_state.get("pipeline_state")
    if pipeline_state is not None:
        pipeline_state["email_drafts"] = drafts
        st.session_state["pipeline_state"] = pipeline_state


def append_draft(draft: Dict[str, Any]) -> None:
    current = st.session_state.get("edited_drafts", [])
    current.append(draft)
    cache_drafts(current)


def ensure_dict_draft(draft: Any, idx: int) -> Optional[Dict[str, Any]]:
    if isinstance(draft, dict):
        return draft
    if isinstance(draft, str):
        try:
            parsed = json.loads(draft)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            LOGGER.error("Invalid draft format at index %s: %s", idx, draft)
    else:
        LOGGER.error("Unexpected draft type at index %s: %s", idx, type(draft))
    return None


def normalize_draft_payload(payload: Any) -> List[Dict[str, Any]]:
    if payload is None:
        raise ValueError("Model returned empty payload")

    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError as exc:  # noqa: BLE001
            raise ValueError("Model returned non-JSON string") from exc

    if isinstance(payload, dict) and "drafts" in payload:
        payload = payload["drafts"]

    if isinstance(payload, dict):
        payload = [payload]

    if not isinstance(payload, list):
        raise ValueError("Model payload is not a list of drafts")

    normalized: List[Dict[str, Any]] = []
    for idx, item in enumerate(payload):
        parsed = ensure_dict_draft(item, idx)
        if parsed:
            if not parsed.get("recipient_email") and parsed.get("recipient"):
                parsed["recipient_email"] = parsed.get("recipient")
            normalized.append(parsed)

    if not normalized:
        raise ValueError("No valid drafts produced")

    return normalized


def sync_draft_inputs(drafts: List[Dict[str, Any]], reset: bool = False) -> None:
    keys_to_reset = []
    if reset:
        keys_to_reset = [
            key
            for key in list(st.session_state.keys())
            if key.startswith("draft_subject_")
            or key.startswith("draft_body_")
            or key.startswith("subject_")
            or key.startswith("body_")
            or key.startswith("recipient_")
        ]
        for key in keys_to_reset:
            st.session_state.pop(key, None)

    for idx, draft in enumerate(drafts):
        draft = ensure_dict_draft(draft, idx)
        if not draft:
            continue
        subject_key = f"draft_subject_{idx}"
        body_key = f"draft_body_{idx}"
        if reset or subject_key not in st.session_state:
            st.session_state[subject_key] = draft.get("subject", "")
        if reset or body_key not in st.session_state:
            st.session_state[body_key] = draft.get("body", "")


def ensure_chat_state() -> None:
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = [
            {
                "role": "assistant",
                "content": "Hi there! I'm your lead intake assistant. Tell me about the prospect and I'll gather the details we need.",
            }
        ]
    if "chat_lead_data" not in st.session_state:
        st.session_state["chat_lead_data"] = {field: "" for field in CHAT_REQUIRED_FIELDS}
    if "chat_notes" not in st.session_state:
        st.session_state["chat_notes"] = {}


def lead_fields_complete(lead_data: Dict[str, str]) -> bool:
    return all(lead_data.get(field) for field in CHAT_REQUIRED_FIELDS)


def reset_chat_state() -> None:
    st.session_state.pop("chat_history", None)
    st.session_state.pop("chat_lead_data", None)
    st.session_state.pop("chat_notes", None)
    ensure_chat_state()


def call_lead_chat_llm(user_message: str) -> Dict[str, Any]:
    ensure_chat_state()
    client = get_llm_client()
    history = st.session_state.get("chat_history", [])
    lead_data = st.session_state.get("chat_lead_data", {})

    system_prompt = (
        "You are Lead Concierge, an SDR intake assistant. "
        "Maintain a friendly conversation, collect missing lead details, and confirm uncertain values. "
        "Always respond with a JSON object: {\"assistant_reply\": str, \"lead_update\": {..}, \"notes\": str}. "
        "Include only fields that changed inside lead_update. Notes can summarize context for the sales team."
    )

    messages = [{"role": "system", "content": system_prompt}]
    for item in history:
        messages.append({"role": item["role"], "content": item["content"]})

    payload = {
        "user_message": user_message,
        "current_lead": lead_data,
        "required_fields": CHAT_REQUIRED_FIELDS,
    }

    messages.append(
        {
            "role": "user",
            "content": json.dumps(payload, ensure_ascii=False),
        }
    )

    response = client.chat.completions.create(
        model=os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0"),
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=messages,
    )

    content = response.choices[0].message.content or "{}"
    data = json.loads(content)

    assistant_reply = data.get("assistant_reply") or data.get("reply") or "I'm here to help."
    lead_update = data.get("lead_update", {}) or {}
    notes = data.get("notes") or ""

    return {
        "assistant_reply": assistant_reply,
        "lead_update": lead_update,
        "notes": notes,
    }


def update_lead_data(update: Dict[str, Any], notes: str) -> None:
    ensure_chat_state()
    lead_data = st.session_state.get("chat_lead_data", {})
    for key, value in update.items():
        if not value:
            continue
        lead_data[key] = value.strip() if isinstance(value, str) else value
    st.session_state["chat_lead_data"] = lead_data

    if notes:
        st.session_state["chat_notes"][datetime.now(timezone.utc).isoformat()] = notes


def generate_draft_from_chat() -> None:
    ensure_chat_state()
    lead = st.session_state.get("chat_lead_data", {})
    row: Dict[str, Any] = {field: lead.get(field, "") for field in CHAT_REQUIRED_FIELDS}
    for key, value in lead.items():
        if key not in row:
            row[key] = value

    chat_notes = st.session_state.get("chat_notes", {})
    if chat_notes:
        row["Notes"] = " | ".join(chat_notes.values())

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([row]).to_csv(CHAT_LEAD_CSV, index=False)

    state = run_pipeline(CHAT_LEAD_CSV)
    st.session_state["pipeline_state"] = state
    drafts = state.get("email_drafts", [])
    cache_drafts(drafts)
    sync_draft_inputs(drafts, reset=True)
    st.session_state["toast_success"] = "Draft generated from chat lead"



def supervisor_handle_inbox_messages(messages: List[Dict[str, Any]]) -> None:
    evaluate_followups(messages)

    if not messages:
        return

    handled = load_handled_messages()
    smtp_user = (os.getenv("SMTP_USER") or "").lower()
    new_handled = False

    for message in messages:
        message_id = (
            message.get("gmail_message_id")
            or message.get("id")
            or message.get("message_id")
        )
        if not message_id or message_id in handled:
            continue

        sender = (message.get("sender") or "").lower()
        if smtp_user and sender and sender == smtp_user:
            handled.add(message_id)
            new_handled = True
            continue

        raw_body = message.get("body", "")
        body = raw_body.strip()
        subject = message.get("subject", "Product Inquiry")
        if not body or "?" not in body:
            continue

        try:
            draft = generate_product_reply(subject, body, message.get("sender", ""))
            append_draft(draft)
            handled.add(message_id)
            new_handled = True
            LOGGER.info(
                "Supervisor generated knowledge-base draft for message %s", message_id
            )
        except Exception as exc:  # noqa: BLE001
            LOGGER.error("Failed to auto-generate draft for %s: %s", message_id, exc)

    if new_handled:
        save_handled_messages(handled)
        sync_draft_inputs(st.session_state.get("edited_drafts", []), reset=True)

    evaluate_followups(messages)


def render_inbox(messages: List[Dict[str, Any]]) -> None:
    threads = build_threads(messages)

    if not threads:
        st.info("No inbox messages available. Use the upload control or refresh Gmail inbox.")
        return

    options = list(range(len(threads)))
    formatted_labels = []
    for idx, thread in enumerate(threads):
        subject = thread.get("subject", "(No subject)")
        participants = thread.get("participants", [])
        sender = participants[0] if participants else "Unknown"
        snippet = thread.get("snippet", "")
        date_display = format_message_date(thread["last_message"].get("date", ""))
        formatted_labels.append(
            f"{sender}  |  {subject}  |  {snippet}  |  {date_display}"
        )

    default_index = st.session_state.get("selected_thread_index", 0)
    default_index = default_index if default_index < len(options) else 0

    col_list, col_detail = st.columns([0.36, 0.64])

    with col_list:
        st.markdown("**Sender | Subject | Snippet | Received**")
        
        # Check if any delete button was clicked
        deleted_thread_id = None
        for idx, thread in enumerate(threads):
            col_radio, col_del = st.columns([0.85, 0.15])
            
            with col_radio:
                if st.button(
                    formatted_labels[idx],
                    key=f"select_inbox_{idx}",
                    use_container_width=True,
                    type="secondary" if idx != default_index else "primary"
                ):
                    st.session_state["selected_thread_index"] = idx
                    st.rerun()
            
            with col_del:
                if st.button("🗑️", key=f"del_inbox_list_{idx}", help="Delete"):
                    deleted_thread_id = thread.get('thread_id')
                    break
        
        # Handle deletion
        if deleted_thread_id:
            # Delete from Gmail permanently
            try:
                from mail_sync import delete_messages_by_thread_id
                success = delete_messages_by_thread_id(deleted_thread_id)
                if success:
                    LOGGER.info(f"Deleted thread {deleted_thread_id} from Gmail")
                else:
                    LOGGER.warning(f"No messages found for thread {deleted_thread_id}")
            except Exception as e:
                LOGGER.error(f"Failed to delete from Gmail: {e}")
                st.session_state["toast_error"] = f"Failed to delete from Gmail: {e}"
            
            # Delete from local cache
            gmail_inbox = st.session_state.get("gmail_inbox", [])
            updated_inbox = [
                msg for msg in gmail_inbox 
                if msg.get('thread_id') != deleted_thread_id
            ]
            st.session_state["gmail_inbox"] = updated_inbox
            try:
                with open(INBOX_CACHE_PATH, "w") as f:
                    json.dump(updated_inbox, f, indent=2)
            except Exception as e:
                LOGGER.warning(f"Failed to update inbox cache: {e}")
            st.session_state["selected_thread_index"] = 0
            st.session_state["toast_success"] = "Conversation deleted from Gmail and app"
            st.rerun()
        
        selected_index = st.session_state.get("selected_thread_index", 0)
        selected_index = selected_index if selected_index < len(threads) else 0

    st.session_state["selected_thread_index"] = selected_index

    thread = threads[selected_index]

    with col_detail:
        # Header with subject and delete button
        col_subject, col_delete = st.columns([0.85, 0.15])
        with col_subject:
            st.markdown(f"### {thread.get('subject', '(No subject)')}")
        with col_delete:
            delete_key = f"delete_thread_{thread.get('thread_id', selected_index)}"
            if st.button("🗑️ Delete", key=delete_key, help="Delete this conversation"):
                thread_id = thread.get('thread_id')
                
                # Delete from Gmail permanently
                try:
                    from mail_sync import delete_messages_by_thread_id
                    success = delete_messages_by_thread_id(thread_id)
                    if success:
                        LOGGER.info(f"Deleted thread {thread_id} from Gmail")
                    else:
                        LOGGER.warning(f"No messages found for thread {thread_id}")
                except Exception as e:
                    LOGGER.error(f"Failed to delete from Gmail: {e}")
                    st.session_state["toast_error"] = f"Failed to delete from Gmail: {e}"
                
                # Remove from local cache
                gmail_inbox = st.session_state.get("gmail_inbox", [])
                updated_inbox = [
                    msg for msg in gmail_inbox 
                    if msg.get('thread_id') != thread_id
                ]
                st.session_state["gmail_inbox"] = updated_inbox
                
                # Update cache file
                try:
                    with open(INBOX_CACHE_PATH, "w") as f:
                        json.dump(updated_inbox, f, indent=2)
                except Exception as e:
                    LOGGER.warning(f"Failed to update inbox cache: {e}")
                
                # Reset selection
                st.session_state["selected_thread_index"] = 0
                st.session_state["toast_success"] = "Conversation deleted from Gmail and app"
          

        for index, message in enumerate(thread["messages"]):
            sender = message.get("sender", "Unknown sender")
            recipients = ", ".join(message.get("recipients", []))
            date_value = message.get("date", "")
            formatted_date = format_message_date(date_value)
            cleaned_body = clean_email_body(message.get("body", ""))

            header_parts = [f"**{sender}**"]
            if recipients:
                header_parts.append(f"to {recipients}")
            if formatted_date:
                header_parts.append(f"· {formatted_date}")

            st.markdown(" ".join(header_parts))
            st.caption(f"Message {index + 1} of {len(thread['messages'])}")
            escaped_body = html.escape(cleaned_body).replace("\n", "<br>")
            st.markdown(
                f"<div style=\"padding:0.75rem 1rem;border:1px solid #444;border-radius:0.5rem;background-color:rgba(255,255,255,0.03);\">{escaped_body}</div>",
                unsafe_allow_html=True,
            )

            smtp_user = (os.getenv("SMTP_USER") or "").lower()
            sender_email = sender.lower()
            if smtp_user and sender_email and sender_email != smtp_user:
                button_key = f"kb_reply_{thread.get('thread_id', 'thread')}_{index}"
                if st.button("Generate Knowledge-Base Reply", key=button_key):
                    try:
                        draft = generate_product_reply(
                            thread.get("subject", "Product Inquiry"),
                            message.get("body", ""),
                            sender,
                        )
                        append_draft(draft)
                        sync_draft_inputs(
                            st.session_state.get("edited_drafts", []), reset=True
                        )
                        st.session_state["toast_success"] = (
                            f"Draft prepared for {sender} using Apple knowledge base"
                        )
                    except Exception as exc:  # noqa: BLE001
                        st.session_state["toast_error"] = str(exc)
                        st.error(f"Failed to generate draft: {exc}")

            with st.expander("Raw Message", expanded=False):
                st.json(message.get("raw", {}))
            if index < len(thread["messages"]) - 1:
                st.markdown("---")


def render_sent_mail(records: List[Dict[str, Any]]) -> None:
    if not records:
        st.info("No sent emails yet. Use the Drafts tab to send your first message.")
        return

    ordered = sorted(
        records,
        key=lambda item: item.get("timestamp", ""),
        reverse=True,
    )

    options = list(range(len(ordered)))
    formatted_labels = []
    for idx, entry in enumerate(ordered):
        subject = entry.get("subject", "(No subject)")
        recipient = entry.get("recipient", "Unknown recipient")
        timestamp = entry.get("timestamp", "")
        formatted_labels.append(
            f"To: {recipient}  |  {subject}  |  {textwrap.shorten(entry.get('body', ''), width=100, placeholder='…')}  |  {format_iso_timestamp(timestamp)}"
        )

    default_index = st.session_state.get("selected_sent_index", 0)
    default_index = default_index if default_index < len(options) else 0

    col_list, col_detail = st.columns([0.36, 0.64])

    with col_list:
        st.markdown("**Recipient | Subject | Preview | Sent**")
        
        # Check if any delete button was clicked
        deleted_email = None
        for idx, email_entry in enumerate(ordered):
            col_radio, col_del = st.columns([0.85, 0.15])
            
            with col_radio:
                if st.button(
                    formatted_labels[idx],
                    key=f"select_sent_{idx}",
                    use_container_width=True,
                    type="secondary" if idx != default_index else "primary"
                ):
                    st.session_state["selected_sent_index"] = idx
                    st.rerun()
            
            with col_del:
                if st.button("🗑️", key=f"del_sent_list_{idx}", help="Delete"):
                    deleted_email = email_entry
                    break
        
        # Handle deletion
        if deleted_email:
            all_sent = load_sent_emails()
            updated_sent = [
                email for email in all_sent
                if not (email.get('timestamp') == deleted_email.get('timestamp') and 
                       email.get('recipient') == deleted_email.get('recipient') and
                       email.get('subject') == deleted_email.get('subject'))
            ]
            save_sent_emails(updated_sent)
            st.session_state["selected_sent_index"] = 0
            st.session_state["toast_success"] = "Sent email deleted"
            st.rerun()
        
        selected_index = st.session_state.get("selected_sent_index", 0)
        selected_index = selected_index if selected_index < len(ordered) else 0

    st.session_state["selected_sent_index"] = selected_index

    entry = ordered[selected_index]
    recipient = entry.get("recipient", "Unknown recipient")
    subject = entry.get("subject", "(No subject)")
    timestamp = entry.get("timestamp", "")

    with col_detail:
        # Header with subject and delete button
        col_subject, col_delete = st.columns([0.85, 0.15])
        with col_subject:
            st.markdown(f"### {subject}")
        with col_delete:
            delete_key = f"delete_sent_{selected_index}"
            if st.button("🗑️ Delete", key=delete_key, help="Delete this sent email"):
                # Remove this email from sent records
                all_sent = load_sent_emails()
                
                # Find and remove the email by matching timestamp and recipient
                updated_sent = [
                    email for email in all_sent
                    if not (email.get('timestamp') == timestamp and 
                           email.get('recipient') == recipient and
                           email.get('subject') == subject)
                ]
                
                # Save updated list
                save_sent_emails(updated_sent)
                
                # Reset selection
                st.session_state["selected_sent_index"] = 0
                st.session_state["toast_success"] = "Sent email deleted successfully"
                st.rerun()
        
        st.markdown(f"**To:** {recipient}")
        if timestamp:
            st.markdown(f"**Sent:** {format_iso_timestamp(timestamp)}")
        st.markdown("---")
        st.write(entry.get("body", ""))
        metadata = entry.get("metadata")
        if metadata:
            with st.expander("Metadata", expanded=False):
                st.json(metadata)


def render_drafts(drafts: List[Dict[str, Any]], errors: List[str]) -> None:
    if errors:
        st.error("\n".join(errors))

    if not drafts:
        st.info("No drafts available. Upload a CSV to generate new personalized emails.")
        return

    updated_drafts: List[Dict[str, Any]] = []
    sent_indices: List[int] = []

    for idx, draft in enumerate(drafts):
        parsed_draft = ensure_dict_draft(draft, idx)
        if not parsed_draft:
            continue
        recipient = (
            parsed_draft.get("recipient_email")
            or parsed_draft.get("recipient")
            or parsed_draft.get("to")
            or ""
        )
        subject_key = f"draft_subject_{idx}"
        body_key = f"draft_body_{idx}"

        st.markdown(f"### Draft {idx + 1}")
        st.text_input("Recipient", recipient, key=f"recipient_{idx}", disabled=True)
        subject_value = st.text_input(
            "Subject",
            parsed_draft.get("subject", ""),
            key=subject_key,
        )
        body_value = st.text_area(
            "Body",
            parsed_draft.get("body", ""),
            key=body_key,
            height=220,
        )

        current_draft = {
            "recipient_email": recipient,
            "subject": subject_value,
            "body": body_value,
            "metadata": parsed_draft.get("metadata", {}),
        }
        updated_drafts.append(current_draft)

        # Send and Delete buttons side by side
        col_send, col_delete = st.columns([0.5, 0.5])
        
        with col_send:
            if st.button("📧 Send", key=f"send_draft_{idx}", use_container_width=True):
                try:
                    send_email(current_draft)
                    st.success(f"Sent email to {recipient}")
                    sent_indices.append(idx)
                    st.session_state["toast_success"] = f"Sent email to {recipient}"
                except Exception as exc:  # noqa: BLE001
                    st.error(f"Failed to send: {exc}")
                    st.session_state["toast_error"] = str(exc)
        
        with col_delete:
            if st.button("🗑️ Delete Draft", key=f"delete_draft_{idx}", use_container_width=True):
                # Mark for deletion
                sent_indices.append(idx)
                st.session_state["toast_success"] = f"Draft for {recipient} deleted"
                st.rerun()

        st.markdown("---")

    if sent_indices:
        remaining = [draft for i, draft in enumerate(updated_drafts) if i not in sent_indices]
        cache_drafts(remaining)
        sync_draft_inputs(remaining, reset=True)

    else:
        cache_drafts(updated_drafts)


def render_lead_chat() -> None:
    ensure_chat_state()
    history = st.session_state.get("chat_history", [])
    lead_data = st.session_state.get("chat_lead_data", {})
    
    # Custom CSS to make file uploader compact
    st.markdown("""
        <style>
        [data-testid="stFileUploader"] {
            width: 100%;
        }
        [data-testid="stFileUploader"] section {
            padding: 0;
            margin: 0;
        }
        [data-testid="stFileUploader"] section > div {
            padding: 8px;
        }
        </style>
    """, unsafe_allow_html=True)

    # Compact top bar with file upload and reset
    top_cols = st.columns([0.85, 0.15])
    
    with top_cols[0]:
        # Compact file uploader
        uploaded = st.file_uploader(
            "📎 Attach CSV",
            type=["csv"],
            accept_multiple_files=False,
            key="chat_csv_upload",
            label_visibility="collapsed"
        )
    
    with top_cols[1]:
        if st.button("🔄", key="reset_chat", use_container_width=True, help="Reset conversation"):
            reset_chat_state()
            st.rerun()

    # Chat messages display
    chat_container = st.container()
    with chat_container:
        for message in history:
            st.chat_message(message["role"]).write(message["content"])

    # File attachment positioned on left side before chat input
    st.markdown("---")
    st.caption("💬 Chat with your AI assistant")
    
    # Chat input
    user_input = st.chat_input("Type your message here...")
    
    # Handle CSV upload
    if uploaded:
        buffer = uploaded.getbuffer()
        file_signature = f"{uploaded.name}:{len(buffer)}"
        saved_path = UPLOAD_DIR / uploaded.name

        if st.session_state.get("pipeline_signature") != file_signature:
            saved_path.write_bytes(buffer)
            st.session_state["uploaded_csv_path"] = saved_path
            st.session_state["pipeline_signature"] = file_signature

            # Add to chat history
            history.append({"role": "user", "content": f"📎 Uploaded: {uploaded.name}"})
            history.append({"role": "assistant", "content": "Processing your CSV file..."})
            st.session_state["chat_history"] = history

            with st.spinner("Generating emails from CSV..."):
                state = run_pipeline(saved_path)
            st.session_state["pipeline_state"] = state

            drafts = state.get("email_drafts", [])
            cache_drafts(drafts)
            sync_draft_inputs(drafts, reset=True)
            
            # Update chat with results
            history.append({
                "role": "assistant", 
                "content": f"✅ Generated {len(drafts)} email drafts from your CSV! Check them below."
            })
            st.session_state["chat_history"] = history
            st.rerun()
    
    # Handle text input
    if user_input:
        history.append({"role": "user", "content": user_input})
        st.session_state["chat_history"] = history
        try:
            result = call_lead_chat_llm(user_input)
            assistant_reply = result.get("assistant_reply", "Happy to help.")
            update_lead_data(result.get("lead_update", {}), result.get("notes", ""))
            history.append({"role": "assistant", "content": assistant_reply})
            st.session_state["chat_history"] = history
        except Exception as exc:  # noqa: BLE001
            LOGGER.exception("Lead chat failed: %s", exc)
            history.append({"role": "assistant", "content": f"I ran into an error: {exc}"})
            st.session_state["chat_history"] = history
        st.rerun()

    missing = [field for field in CHAT_REQUIRED_FIELDS if not lead_data.get(field)]
    if missing:
        st.info(f"Need more info for: {', '.join(missing)}")

    if lead_fields_complete(lead_data):
        try:
            generate_draft_from_chat()
            st.success("Draft generated from chat inputs. Check the drafts section below.")
            reset_chat_state()
            st.rerun()
        except Exception as exc:  # noqa: BLE001
            st.error(f"Failed to generate draft: {exc}")

def render_followups() -> None:
    followups = load_followups()
    if not followups:
        st.info("No follow-up sequences tracked yet.")
        return

    st.subheader("Follow-up Sequences")
    
    # Track which entry to delete
    delete_index = None

    for idx, entry in enumerate(followups):
        recipient = entry.get("recipient", "Unknown")
        subject = entry.get("subject", "(No subject)")
        status = "Dead Lead" if entry.get("dead_lead") else ("Completed" if entry.get("completed") else "Active")
        last_stage = next(
            (stage for stage in reversed(entry.get("followups", [])) if stage.get("sent_at")),
            None,
        )
        last_sent = (
            format_iso_timestamp(last_stage.get("sent_at")) if last_stage else entry.get("initial_sent_at", "")
        )
        label = f"{recipient} | {subject} | Last touch: {last_sent or 'Not sent'} | Status: {status}"
        
        # Add delete button next to expander
        col_exp, col_del = st.columns([0.95, 0.05])
        
        with col_del:
            if st.button("🗑️", key=f"del_followup_{idx}", help="Delete this follow-up sequence"):
                delete_index = idx
        
        with col_exp:
            with st.expander(label):
                st.markdown(f"**Recipient:** {recipient}")
                st.markdown(f"**Subject:** {subject}")
                st.markdown(f"**Initial send:** {format_iso_timestamp(entry.get('initial_sent_at', ''))}")
                st.markdown(f"**Sequence Status:** {status}")
                st.markdown("---")
                st.markdown("**Follow-up History**")
                for stage in entry.get("followups", []):
                    stage_label = stage.get("name")
                    sent_at = format_iso_timestamp(stage.get("sent_at", "")) if stage.get("sent_at") else "Not sent"
                    st.write(f"{stage_label}: {sent_at}")
                    if stage.get("body"):
                        with st.expander(f"View {stage_label} content", expanded=False):
                            st.write(stage.get("body", ""))
                if entry.get("dead_lead"):
                    st.markdown(
                        "---\n**Lead marked as dead:** No reply received after the follow-up cadence."
                    )
    
    # Handle deletion
    if delete_index is not None:
        followups.pop(delete_index)
        save_followups(followups)
        st.session_state["toast_success"] = "Follow-up sequence deleted"
        st.rerun()


def render_home() -> None:
    if message := st.session_state.pop("toast_success", None):
        st.success(message)
    if error_message := st.session_state.pop("toast_error", None):
        st.error(error_message)

    # Simple conversational header
    st.markdown("# 💬 Email Assistant")
    st.markdown("*Powered by AWS Bedrock*")
    
    # Main chat interface with integrated file upload
    render_lead_chat()
    
    # Get state and saved path
    state: Optional[PipelineState] = st.session_state.get("pipeline_state")
    saved_path: Optional[Path] = st.session_state.get("uploaded_csv_path")

    if saved_path:
        st.session_state["csv_inbox"] = load_inbox_from_csv(saved_path)
        st.session_state["selected_thread_index"] = 0
    elif "csv_inbox" not in st.session_state:
        st.session_state["csv_inbox"] = []
    errors: List[str] = []
    if state:
        errors = state.get("errors", [])

    # Show drafts in a collapsible section
    drafts = load_drafts()
    if drafts:
        with st.expander(f"✉️ Generated Emails ({len(drafts)})", expanded=True):
            render_drafts(drafts, errors)

    # Hide company insights by default (not needed in conversational UI)
    if state:
        company_info = state.get("company_info", {})
        if company_info and any(info.get("scraping_status") != "skipped" for info in company_info.values()):
            with st.expander("🏢 Company Insights", expanded=False):
                for url, info in company_info.items():
                    if info.get("scraping_status") != "skipped":
                        st.json(info)


def render_sync_mail() -> None:
    if message := st.session_state.pop("toast_success", None):
        st.success(message)
    if error_message := st.session_state.pop("toast_error", None):
        st.error(error_message)

    st.title("Sync Mail")

    if "sync_mail_tab" not in st.session_state:
        st.session_state["sync_mail_tab"] = "Inbox"

    gmail_available = bool(os.getenv("SMTP_USER") and os.getenv("SMTP_PASS"))
    refresh_gmail = False
    if not gmail_available:
        st.sidebar.info("Configure SMTP_USER and SMTP_PASS to enable Gmail sync.")
        st.session_state.pop("gmail_inbox", None)
        st.session_state.pop("gmail_sync_attempted", None)
        st.session_state.pop("gmail_last_sync", None)

    sub_options = ["Inbox", "Sent Mail", "Drafts", "Follow-ups"]
    tab_index = sub_options.index(st.session_state.get("sync_mail_tab", "Inbox"))
    selected_tab = st.sidebar.radio(
        "Sync Mail Folders",
        sub_options,
        index=tab_index,
        key="sync_mail_tab",
    )

    last_sync_time = parse_iso_datetime(st.session_state.get("gmail_last_sync"))
    sync_interval_seconds = 60
    now_utc = datetime.now(timezone.utc)
    should_sync = False

    sync_reason: Optional[str] = None

    if gmail_available:
        schedule_auto_reload(sync_interval_seconds)
        if not st.session_state.get("gmail_sync_attempted"):
            sync_reason = "initial sync"
            should_sync = True
        elif not last_sync_time:
            sync_reason = "no prior sync"
            should_sync = True
        elif (now_utc - last_sync_time).total_seconds() >= sync_interval_seconds:
            sync_reason = "interval elapsed"
            should_sync = True
        else:
            should_sync = False
            if last_sync_time:
                remaining = max(
                    0,
                    sync_interval_seconds - (now_utc - last_sync_time).total_seconds(),
                )
                LOGGER.info(
                    "Skipping Gmail sync: next run in %.0f seconds", remaining
                )
            else:
                LOGGER.info("Skipping Gmail sync: awaiting initial sync trigger")
    
    csv_inbox = st.session_state.get("csv_inbox", [])

    if gmail_available and "gmail_inbox" not in st.session_state:
        cached_gmail = load_cached_gmail_inbox()
        st.session_state["gmail_inbox"] = cached_gmail
        if cached_gmail:
            st.session_state["selected_thread_index"] = 0

    if gmail_available and should_sync:
        try:
            LOGGER.info("Starting Gmail sync (%s)...", sync_reason or "auto")
            gmail_messages = sync_gmail_inbox(limit=100)
            st.session_state["gmail_inbox"] = gmail_messages
            st.session_state["selected_thread_index"] = 0
            if sync_reason in {"initial sync", "no prior sync", "interval elapsed"}:
                st.session_state["toast_success"] = "Inbox synced from Gmail"
            st.session_state["gmail_last_sync"] = now_utc.isoformat()
            LOGGER.info(
                "Completed Gmail sync (%s): %d messages", sync_reason or "auto", len(gmail_messages)
            )
            last_sync_time = now_utc
        except RuntimeError as exc:
            LOGGER.error("Gmail sync failed (%s): %s", sync_reason or "auto", exc)
            st.session_state["toast_error"] = str(exc)
        finally:
            st.session_state["gmail_sync_attempted"] = True

    last_sync_time = parse_iso_datetime(st.session_state.get("gmail_last_sync")) or last_sync_time

    if gmail_available:
        if last_sync_time:
            next_sync = last_sync_time + timedelta(seconds=sync_interval_seconds)
            st.caption(
                f"Last synced: {last_sync_time.astimezone().strftime('%b %d %H:%M:%S')} | Next auto-sync at {next_sync.astimezone().strftime('%H:%M:%S')}"
            )
        else:
            st.caption("Inbox has not been synced yet. Auto-sync runs every 5 minutes.")

    gmail_inbox = st.session_state.get("gmail_inbox", []) if gmail_available else []
    if gmail_inbox:
        inbox_messages = gmail_inbox
    elif csv_inbox:
        inbox_messages = csv_inbox
    else:
        inbox_messages = load_synced_emails()

    if selected_tab == "Inbox":
        supervisor_handle_inbox_messages(inbox_messages or [])

    total_messages = len(inbox_messages or [])
    thread_snapshot = build_threads(inbox_messages or []) if inbox_messages else []
    LOGGER.info(
        "Mailbox snapshot (%s): %d messages across %d threads",
        selected_tab,
        total_messages,
        len(thread_snapshot),
    )

    state: Optional[PipelineState] = st.session_state.get("pipeline_state")
    errors: List[str] = []
    if state:
        errors = state.get("errors", [])

    if selected_tab == "Inbox":
        render_inbox(inbox_messages or [])
    elif selected_tab == "Sent Mail":
        render_sent_mail(load_sent_emails())
    elif selected_tab == "Drafts":
        drafts = load_drafts()
        render_drafts(drafts, errors)
    else:
        render_followups()


def display_ui() -> None:
    st.set_page_config(
        page_title="Email Assistant",
        page_icon="💬",
        layout="centered",
        initial_sidebar_state="collapsed"
    )
    ensure_required_env()

    st.sidebar.title("Navigation")
    main_options = ["Home", "Sync Mail"]
    default_index = main_options.index(st.session_state.get("main_nav", "Home"))
    main_choice = st.sidebar.radio(
        "Main Menu",
        main_options,
        index=default_index,
        key="main_nav",
    )

    if main_choice == "Sync Mail":
        render_sync_mail()
    else:
        render_home()


if __name__ == "__main__":
    display_ui()

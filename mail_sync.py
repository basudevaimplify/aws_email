"""Minimal Gmail mail sync script."""

import json
import os
import re
from email import message_from_bytes
from email.header import decode_header
from pathlib import Path
from typing import Dict, Iterable, List
import imaplib

from dotenv import load_dotenv


def decode_header_value(value: str) -> str:
    if not value:
        return ""
    decoded_parts = []
    for text, encoding in decode_header(value):
        if isinstance(text, bytes):
            decoded_parts.append(text.decode(encoding or "utf-8", errors="ignore"))
        else:
            decoded_parts.append(text)
    return " ".join(part.strip() for part in decoded_parts if part).strip()


def extract_plain_body(message) -> str:
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    return payload.decode(part.get_content_charset() or "utf-8", errors="ignore").strip()
        return ""
    payload = message.get_payload(decode=True)
    if not payload:
        return ""
    return payload.decode(message.get_content_charset() or "utf-8", errors="ignore").strip()


def fetch_recent_messages(limit: int = 20, folder: str = "INBOX") -> List[Dict[str, str]]:
    load_dotenv()
    email_user = os.environ.get("SMTP_USER")
    email_pass = os.environ.get("SMTP_PASS", "").strip('"')

    if not email_user or not email_pass:
        raise RuntimeError("Missing SMTP_USER or SMTP_PASS in environment")

    with imaplib.IMAP4_SSL("imap.gmail.com", 993) as imap:
        imap.login(email_user, email_pass)
        target_folder = folder if folder.upper() == "INBOX" else f'"{folder}"'
        status, _ = imap.select(target_folder)
        if status != "OK":
            raise RuntimeError(f"Unable to select folder {folder}")
        status, data = imap.search(None, "ALL")
        if status != "OK" or not data or not data[0]:
            return []

        message_ids = data[0].split()[-limit:]
        messages: List[Dict[str, str]] = []

        for msg_id in reversed(message_ids):
            status, payload = imap.fetch(msg_id, "(X-GM-THRID X-GM-MSGID RFC822)")
            if status != "OK" or not payload:
                continue
            raw_email = b""
            thread_id = ""
            gmail_message_id = ""
            for response_part in payload:
                if not isinstance(response_part, tuple):
                    continue
                metadata = response_part[0].decode(errors="ignore")
                thread_match = re.search(r"X-GM-THRID (\d+)", metadata)
                msgid_match = re.search(r"X-GM-MSGID (\d+)", metadata)
                if thread_match:
                    thread_id = thread_match.group(1)
                if msgid_match:
                    gmail_message_id = msgid_match.group(1)
                raw_email = response_part[1]
            if not raw_email:
                continue
            email_message = message_from_bytes(raw_email)
            body = extract_plain_body(email_message)
            messages.append(
                {
                    "id": decode_header_value(email_message.get("Message-ID", "")),
                    "subject": decode_header_value(email_message.get("Subject", "No subject")),
                    "from": decode_header_value(email_message.get("From", "")),
                    "to": decode_header_value(email_message.get("To", "")),
                    "date": decode_header_value(email_message.get("Date", "")),
                    "snippet": (body[:200] + "...") if len(body) > 200 else body,
                    "body": body,
                    "thread_id": thread_id,
                    "gmail_message_id": gmail_message_id,
                    "in_reply_to": decode_header_value(email_message.get("In-Reply-To", "")),
                    "references": decode_header_value(email_message.get("References", "")),
                    "folder": folder,
                }
            )
        return messages


def fetch_folders_messages(
    folders: Iterable[str], limit: int = 20
) -> List[Dict[str, str]]:
    all_messages: List[Dict[str, str]] = []
    for folder in folders:
        try:
            folder_messages = fetch_recent_messages(limit=limit, folder=folder)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"Failed to fetch folder {folder}: {exc}") from exc
        all_messages.extend(folder_messages)
    return all_messages


def delete_messages_by_thread_id(thread_id: str) -> bool:
    """Delete all messages in a Gmail thread permanently."""
    load_dotenv()
    email_user = os.environ.get("SMTP_USER")
    email_pass = os.environ.get("SMTP_PASS", "").strip('"')

    if not email_user or not email_pass:
        raise RuntimeError("Missing SMTP_USER or SMTP_PASS in environment")

    try:
        with imaplib.IMAP4_SSL("imap.gmail.com", 993) as imap:
            imap.login(email_user, email_pass)
            
            # Search in all folders
            folders = ["INBOX", "[Gmail]/Sent Mail", "[Gmail]/All Mail"]
            deleted_count = 0
            
            for folder in folders:
                try:
                    target_folder = folder if folder.upper() == "INBOX" else f'"{folder}"'
                    status, _ = imap.select(target_folder)
                    if status != "OK":
                        continue
                    
                    # Search for all messages
                    status, data = imap.search(None, "ALL")
                    if status != "OK" or not data or not data[0]:
                        continue
                    
                    message_ids = data[0].split()
                    
                    # Find messages with matching thread_id
                    for msg_id in message_ids:
                        status, payload = imap.fetch(msg_id, "(X-GM-THRID)")
                        if status != "OK" or not payload:
                            continue
                        
                        for response_part in payload:
                            if not isinstance(response_part, tuple):
                                continue
                            metadata = response_part[0].decode(errors="ignore")
                            thread_match = re.search(r"X-GM-THRID (\d+)", metadata)
                            if thread_match and thread_match.group(1) == thread_id:
                                # Mark for deletion
                                imap.store(msg_id, '+FLAGS', '\\Deleted')
                                deleted_count += 1
                    
                    # Expunge to permanently delete
                    imap.expunge()
                    
                except Exception as e:
                    print(f"Error deleting from {folder}: {e}")
                    continue
            
            return deleted_count > 0
            
    except Exception as e:
        raise RuntimeError(f"Failed to delete messages: {e}") from e


def store_messages(messages: List[Dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(messages, fh, indent=2)


def main():
    messages = fetch_recent_messages()
    store_messages(messages, Path("data/simple_email_sync.json"))
    print(f"Stored {len(messages)} messages in data/simple_email_sync.json")


if __name__ == "__main__":
    main()

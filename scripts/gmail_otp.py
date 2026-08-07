#!/usr/bin/env python3
"""Check a Gmail inbox over IMAP for a verification/OTP email.

Credentials come from state/gmail_credentials.md (gitignored — never commit real values):

    GMAIL_ADDRESS: someone@gmail.com
    GMAIL_APP_PASSWORD: xxxxxxxxxxxxxxxx

Prints matching emails (date, from, subject, body) rather than trying to extract "the code"
itself — every target formats/phrases OTPs differently, so let the calling agent read the body
and pull the actual code out. Read-only: never marks messages as read/deleted.

Usage:
    python3 scripts/gmail_otp.py                              # last 10 min, any sender/subject
    python3 scripts/gmail_otp.py --since-minutes 30
    python3 scripts/gmail_otp.py --from example.com --subject verify
    python3 scripts/gmail_otp.py --wait 60 --poll-interval 5   # poll until a match or timeout
"""

import argparse
import email
import imaplib
import re
import sys
import time
from email.header import decode_header
from email.utils import parsedate_to_datetime
from datetime import datetime, timedelta, timezone
from pathlib import Path

CREDENTIALS_FILE = Path(__file__).resolve().parent.parent / "state" / "gmail_credentials.md"
IMAP_HOST = "imap.gmail.com"


def load_credentials() -> tuple[str, str]:
    if not CREDENTIALS_FILE.exists():
        sys.exit(
            f"No credentials file at {CREDENTIALS_FILE}. Create it with:\n"
            "  GMAIL_ADDRESS: someone@gmail.com\n"
            "  GMAIL_APP_PASSWORD: xxxxxxxxxxxxxxxx\n"
            "(16-char App Password from Google Account > Security > 2-Step Verification > App passwords)"
        )
    text = CREDENTIALS_FILE.read_text()
    address = re.search(r"GMAIL_ADDRESS:\s*(\S+)", text)
    password = re.search(r"GMAIL_APP_PASSWORD:\s*(\S+)", text)
    if not address or not password:
        sys.exit(f"{CREDENTIALS_FILE} is missing GMAIL_ADDRESS or GMAIL_APP_PASSWORD.")
    return address.group(1), password.group(1)


def decode_str(value: str | None) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    out = []
    for chunk, enc in parts:
        if isinstance(chunk, bytes):
            out.append(chunk.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(chunk)
    return "".join(out)


def get_body(msg: email.message.Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(
                part.get("Content-Disposition", "")
            ):
                charset = part.get_content_charset() or "utf-8"
                return part.get_payload(decode=True).decode(charset, errors="replace")
        for part in msg.walk():
            if part.get_content_type() == "text/html" and "attachment" not in str(
                part.get("Content-Disposition", "")
            ):
                charset = part.get_content_charset() or "utf-8"
                return part.get_payload(decode=True).decode(charset, errors="replace")
        return ""
    charset = msg.get_content_charset() or "utf-8"
    payload = msg.get_payload(decode=True)
    return payload.decode(charset, errors="replace") if payload else ""


def search_once(imap: imaplib.IMAP4_SSL, since_minutes: int, from_substr: str | None, subject_substr: str | None):
    since_date = (datetime.now(timezone.utc) - timedelta(minutes=since_minutes)).strftime("%d-%b-%Y")
    criteria = ["SINCE", since_date]
    if from_substr:
        criteria += ["FROM", f'"{from_substr}"']
    if subject_substr:
        criteria += ["SUBJECT", f'"{subject_substr}"']

    status, data = imap.search(None, *criteria)
    if status != "OK" or not data or not data[0]:
        return []

    ids = data[0].split()
    results = []
    for msg_id in reversed(ids):  # newest first
        status, msg_data = imap.fetch(msg_id, "(BODY.PEEK[])")  # PEEK = don't mark as read
        if status != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
            continue
        msg = email.message_from_bytes(msg_data[0][1])
        date_hdr = msg.get("Date")
        try:
            dt = parsedate_to_datetime(date_hdr) if date_hdr else None
        except (TypeError, ValueError):
            dt = None
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=since_minutes)
        if dt and dt.astimezone(timezone.utc) < cutoff:
            continue
        results.append(
            {
                "date": date_hdr or "",
                "from": decode_str(msg.get("From")),
                "subject": decode_str(msg.get("Subject")),
                "body": get_body(msg).strip(),
            }
        )
    return results


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--since-minutes", type=int, default=10, help="only consider emails newer than this (default 10)")
    p.add_argument("--from", dest="from_substr", default=None, help="substring to match in the From header")
    p.add_argument("--subject", dest="subject_substr", default=None, help="substring to match in the Subject header")
    p.add_argument("--wait", type=int, default=0, help="poll for up to this many seconds waiting for a match")
    p.add_argument("--poll-interval", type=int, default=5, help="seconds between polls when --wait is set")
    p.add_argument("--max-results", type=int, default=3, help="max matching emails to print (default 3)")
    args = p.parse_args()

    address, app_password = load_credentials()

    imap = imaplib.IMAP4_SSL(IMAP_HOST)
    try:
        imap.login(address, app_password)
    except imaplib.IMAP4.error as e:
        sys.exit(
            f"IMAP login failed: {e}\n"
            "Check: App Password is correct and not revoked, 2-Step Verification is still enabled, "
            "and IMAP access hasn't been disabled in Gmail settings."
        )
    imap.select("INBOX", readonly=True)

    deadline = time.time() + args.wait
    while True:
        results = search_once(imap, args.since_minutes, args.from_substr, args.subject_substr)
        if results or time.time() >= deadline:
            break
        time.sleep(args.poll_interval)

    imap.logout()

    if not results:
        print(f"No matching emails in the last {args.since_minutes} minute(s).")
        sys.exit(1)

    for i, r in enumerate(results[: args.max_results], 1):
        print(f"--- Match {i} ---")
        print(f"Date:    {r['date']}")
        print(f"From:    {r['from']}")
        print(f"Subject: {r['subject']}")
        print("Body:")
        print(r["body"][:3000])
        print()


if __name__ == "__main__":
    main()

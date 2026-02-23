import os
import smtplib
import imaplib
import email
import email.utils
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
IMAP_SERVER = os.getenv("IMAP_SERVER", "imap.gmail.com")


def _check_env():
    if not EMAIL_ADDRESS or not EMAIL_PASSWORD:
        raise EnvironmentError("EMAIL_ADDRESS and EMAIL_PASSWORD must be set.")


def _connect_imap():
    _check_env()
    mail = imaplib.IMAP4_SSL(IMAP_SERVER)
    mail.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
    mail.select("inbox")
    return mail


def _parse_message(raw):
    msg = email.message_from_bytes(raw)
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            ct = part.get_content_type()
            cd = str(part.get("Content-Disposition", ""))
            if ct == "text/plain" and "attachment" not in cd:
                try:
                    body = part.get_payload(decode=True).decode("utf-8", errors="replace")
                    break
                except Exception:
                    pass
    else:
        try:
            body = msg.get_payload(decode=True).decode("utf-8", errors="replace")
        except Exception:
            body = ""
    return {
        "from": msg.get("From", ""),
        "subject": msg.get("Subject", "(no subject)"),
        "date": msg.get("Date", ""),
        "body": body[:2000],
    }


def send_email(to, subject, body, html=False):
    _check_env()
    msg = MIMEMultipart("alternative")
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to
    msg["Subject"] = subject
    mime_type = "html" if html else "plain"
    msg.attach(MIMEText(body, mime_type))
    import smtplib
    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.sendmail(EMAIL_ADDRESS, to.split(","), msg.as_string())
    except smtplib.SMTPResponseException as e:
        if e.smtp_code != 250:
            raise
    return {"status": "sent", "to": to, "subject": subject}



def fetch_unread(limit=10):
    mail = _connect_imap()
    _, data = mail.search(None, "UNSEEN")
    ids = data[0].split()[-limit:]
    results = []
    for email_id in reversed(ids):
        _, msg_data = mail.fetch(email_id, "(RFC822)")
        results.append(_parse_message(msg_data[0][1]))
    mail.close()
    mail.logout()
    return results


def fetch_unread_with_ids(limit=10):
    mail = _connect_imap()
    _, data = mail.search(None, "UNSEEN")
    ids = data[0].split()[-limit:]
    results = []
    for email_id in reversed(ids):
        _, msg_data = mail.fetch(email_id, "(RFC822)")
        msg = email.message_from_bytes(msg_data[0][1])
        parsed = _parse_message(msg_data[0][1])
        parsed["message_id"] = msg.get("Message-ID", "")
        raw_from = msg.get("From", "")
        parsed["from_addr"] = email.utils.parseaddr(raw_from)[1] if raw_from else ""
        results.append(parsed)
    mail.close()
    mail.logout()
    return results


def search_emails(query, limit=10):
    mail = _connect_imap()
    _, data = mail.search(None, f'SUBJECT "{query}"')
    ids = data[0].split()[-limit:]
    results = []
    for email_id in reversed(ids):
        _, msg_data = mail.fetch(email_id, "(RFC822)")
        results.append(_parse_message(msg_data[0][1]))
    mail.close()
    mail.logout()
    return results


def reply_email(to, subject, body, reply_to_msg_id=None):
    _check_env()
    msg = MIMEMultipart("alternative")
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to
    msg["Subject"] = subject if subject.lower().startswith("re:") else f"Re: {subject}"
    if reply_to_msg_id:
        msg["In-Reply-To"] = reply_to_msg_id
        msg["References"] = reply_to_msg_id
    msg.attach(MIMEText(body, "plain"))
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.ehlo()
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.sendmail(EMAIL_ADDRESS, [to], msg.as_string())
    return {"status": "replied", "to": to, "subject": msg["Subject"]}

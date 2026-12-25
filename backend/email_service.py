import os
import ssl
import smtplib

from pathlib import Path
from dotenv import load_dotenv
from email.message import EmailMessage


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def send_email(recipient, subject, body):

    smtp_host = os.getenv(
        "SMTP_HOST", "smtp.gmail.com"
    )

    smtp_port = int(
        os.getenv("SMTP_PORT", "465")
    )

    sender = os.getenv("SMTP_EMAIL", "").strip()

    password = os.getenv(
        "SMTP_APP_PASSWORD", ""
    ).replace(" ", "")

    if not sender or not password:

        raise RuntimeError(
            "SMTP configuration is missing"
        )

    message = EmailMessage()

    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject

    message.set_content(body)

    context = ssl.create_default_context()

    with smtplib.SMTP_SSL(
        smtp_host,
        smtp_port,
        context=context,
        timeout=30
    ) as server:

        server.login(sender, password)

        server.send_message(message)


def send_reset_otp(recipient, otp):

    subject = "DeepGuard AI - Password Reset OTP"

    body = f"""
Hello,

You requested a password reset for your DeepGuard AI account.

Your verification OTP is: {otp}

This OTP is valid for 5 minutes.

Do not share this OTP with anyone.

If you did not request a password reset,
please ignore this email.

Regards,
DeepGuard AI Security Team
"""

    send_email(
        recipient,
        subject,
        body
    )
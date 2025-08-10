import os
import smtplib
import socket
import uuid
from datetime import datetime, timezone
from typing import Optional, Sequence, Tuple

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import mimetypes


class MailerConfig:
    """SMTP and proxy-email configuration loaded from environment variables.

    Required for sending:
    - SMTP_HOST
    - SMTP_PORT (defaults to 587)
    - SMTP_USERNAME
    - SMTP_PASSWORD

    Proxy email generation:
    - PROXY_BASE_EMAIL (e.g. "[email protected]")
    - PROXY_MODE: "plus" (default) or "none"
      - plus: generates addresses like local+tag@domain
      - none: uses SMTP_USERNAME as the From address
    - PROXY_DISPLAY_NAME (optional)
    """

    def __init__(self) -> None:
        self.smtp_host: str = os.getenv("SMTP_HOST", "localhost")
        self.smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username: Optional[str] = os.getenv("SMTP_USERNAME")
        self.smtp_password: Optional[str] = os.getenv("SMTP_PASSWORD")
        self.smtp_use_tls: bool = os.getenv("SMTP_USE_TLS", "true").lower() == "true"

        self.proxy_mode: str = os.getenv("PROXY_MODE", "plus").lower()
        self.proxy_base_email: Optional[str] = os.getenv("PROXY_BASE_EMAIL")
        self.proxy_display_name: Optional[str] = os.getenv("PROXY_DISPLAY_NAME")

        # Basic validation hints (not raising to allow flexible environments)
        if self.proxy_mode == "plus" and not self.proxy_base_email:
            # Fall back to SMTP username if base email not provided
            self.proxy_base_email = self.smtp_username


class ProxyEmailManager:
    """Generates proxy email addresses on-the-fly.

    Default mode: plus addressing, e.g., base+dept-abc123@domain
    """

    def __init__(self, config: MailerConfig) -> None:
        self.config = config

    @staticmethod
    def _split_email(email_address: str) -> Tuple[str, str]:
        local, _, domain = email_address.partition("@")
        if not local or not domain:
            raise ValueError(f"Invalid email address: {email_address}")
        return local, domain

    @staticmethod
    def _safe_tag(text: str) -> str:
        return "".join(ch for ch in text.lower().strip().replace(" ", "-") if ch.isalnum() or ch in {"-", "_"})[:48]

    def generate(self, department: str, context: Optional[str] = None) -> str:
        if self.config.proxy_mode == "none":
            # Use SMTP username as-is
            if not self.config.smtp_username:
                raise RuntimeError("SMTP_USERNAME must be set when PROXY_MODE=none")
            return self.config.smtp_username

        base = self.config.proxy_base_email
        if not base:
            raise RuntimeError("PROXY_BASE_EMAIL or SMTP_USERNAME must be set for proxy address generation")

        local, domain = self._split_email(base)
        depar = self._safe_tag(department or "dept")
        ctx = self._safe_tag(context or "")
        short = uuid.uuid4().hex[:8]
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        tag = "-".join([part for part in [depar, ctx, short, ts] if part])
        return f"{local}+{tag}@{domain}"


class MailerService:
    def __init__(self, config: Optional[MailerConfig] = None) -> None:
        self.config = config or MailerConfig()
        self.proxy = ProxyEmailManager(self.config)

    def _build_message(self, *,
                       from_email: str,
                       to_emails: Sequence[str],
                       subject: str,
                       body_text: str,
                       cc_emails: Optional[Sequence[str]] = None,
                       reply_to: Optional[str] = None,
                       attachments: Optional[Sequence[Tuple[str, bytes, Optional[str]]]] = None) -> MIMEMultipart:
        display = self.config.proxy_display_name
        from_header = f"{display} <{from_email}>" if display else from_email

        msg = MIMEMultipart()
        msg["From"] = from_header
        msg["To"] = ", ".join(to_emails)
        if cc_emails:
            msg["Cc"] = ", ".join(cc_emails)
        if reply_to:
            msg["Reply-To"] = reply_to
        msg["Subject"] = subject
        msg.attach(MIMEText(body_text, "plain", _charset="utf-8"))
        if attachments:
            for filename, content_bytes, provided_type in attachments:
                content_type = provided_type or (mimetypes.guess_type(filename)[0] or "application/octet-stream")
                maintype, _, subtype = content_type.partition("/")
                part = MIMEBase(maintype, subtype or "octet-stream")
                part.set_payload(content_bytes)
                encoders.encode_base64(part)
                part.add_header("Content-Disposition", f"attachment; filename=\"{filename}\"")
                msg.attach(part)
        return msg

    def send_department_email(
        self,
        *,
        department: str,
        to_emails: Sequence[str],
        subject: str,
        body_text: str,
        context: Optional[str] = None,
        cc_emails: Optional[Sequence[str]] = None,
        reply_to: Optional[str] = None,
        attachments: Optional[Sequence[Tuple[str, bytes, Optional[str]]]] = None,
    ) -> dict:
        """Send an email using a per-message proxy From address.

        Returns a result dict with keys: status, from_email, to_emails, error(optional)
        """
        from_email = self.proxy.generate(department=department, context=context)
        msg = self._build_message(
            from_email=from_email,
            to_emails=to_emails,
            subject=subject,
            body_text=body_text,
            cc_emails=cc_emails,
            reply_to=reply_to,
            attachments=attachments,
        )

        all_recipients = list(to_emails) + (list(cc_emails) if cc_emails else [])

        try:
            with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port, timeout=20) as server:
                if self.config.smtp_use_tls:
                    server.ehlo()
                    server.starttls()
                    server.ehlo()
                if self.config.smtp_username and self.config.smtp_password:
                    server.login(self.config.smtp_username, self.config.smtp_password)
                server.sendmail(from_email, all_recipients, msg.as_string())
            return {
                "status": "sent",
                "from_email": from_email,
                "to_emails": all_recipients,
            }
        except (smtplib.SMTPException, OSError, socket.timeout) as exc:
            return {
                "status": "error",
                "error": str(exc),
                "from_email": from_email,
                "to_emails": all_recipients,
            }


# Convenience singleton for simple imports
_default_mailer = MailerService()


def send_department_email(**kwargs) -> dict:
    """Proxy to MailerService.send_department_email for quick usage.

    Example:
    send_department_email(department="roads", to_emails=["[email protected]"], subject="..", body_text="..")
    """
    return _default_mailer.send_department_email(**kwargs)



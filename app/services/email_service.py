import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .. import config

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates" / "emails"
_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)


def render_template(template_name: str, **context) -> str:
    template = _env.get_template(template_name)
    return template.render(
        company_name=config.COMPANY_NAME,
        company_email=config.COMPANY_EMAIL,
        company_phone=config.COMPANY_PHONE,
        company_website=config.COMPANY_WEBSITE,
        **context,
    )


def send_email(to_email: str, subject: str, html_body: str, attachments: list[dict] | None = None) -> None:
    if not config.SMTP_HOST or not config.SMTP_USER or not config.SMTP_PASSWORD:
        raise RuntimeError("SMTP_HOST / SMTP_USER / SMTP_PASSWORD not configured on the server")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{config.EMAIL_FROM_NAME} <{config.EMAIL_FROM}>"
    msg["To"] = to_email
    msg.set_content("This email requires an HTML-capable email client.")
    msg.add_alternative(html_body, subtype="html")

    for att in attachments or []:
        msg.add_attachment(
            att["content"],
            maintype=att.get("maintype", "application"),
            subtype=att.get("subtype", "octet-stream"),
            filename=att["filename"],
        )

    tls_context = ssl.create_default_context()
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
        server.starttls(context=tls_context)
        server.login(config.SMTP_USER, config.SMTP_PASSWORD)
        server.send_message(msg)

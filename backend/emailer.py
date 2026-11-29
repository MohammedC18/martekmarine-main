"""
Resend transactional email helper.

Graceful degradation contract:
- If RESEND_API_KEY is missing / empty, `send()` logs a warning and returns None.
- If Resend rejects the send (sandbox restriction, invalid API key, etc.),
  `send()` logs the error and returns None.
- Callers must NEVER let email failure break the primary request.

This module is fire-and-forget from the FastAPI request path: use `asyncio.to_thread`
to keep the event loop unblocked (Resend SDK is synchronous).
"""
from __future__ import annotations

import asyncio
import logging
import os
from html import escape
from typing import Optional

import resend

logger = logging.getLogger(__name__)

BRAND_INK = "#0B111A"
BRAND_ACCENT = "#FF4F00"
BRAND_SOFT = "#F4F4F5"


def _api_key() -> Optional[str]:
    return (os.environ.get("RESEND_API_KEY") or "").strip() or None


def _from_address() -> str:
    return (os.environ.get("RESEND_FROM_ADDRESS") or "onboarding@resend.dev").strip()


def _notifications_to() -> str:
    return (os.environ.get("QUOTE_NOTIFICATIONS_TO") or "info@martekmarineservices.com").strip()


def _public_url() -> str:
    base = (os.environ.get("APP_PUBLIC_URL") or "").strip()
    return base.rstrip("/")


def _configured() -> bool:
    key = _api_key()
    if not key:
        return False
    resend.api_key = key
    return True


def _send_sync(params: dict) -> Optional[dict]:
    """Blocking Resend call — run in a thread from async callers."""
    try:
        return resend.Emails.send(params)
    except Exception as exc:  # noqa: BLE001
        # Log but never raise — email failure must not break the API call.
        logger.error(f"Resend send failed: {exc!r} params={ {k: params.get(k) for k in ('to','subject')} }")
        return None


async def _send(params: dict) -> Optional[dict]:
    if not _configured():
        logger.warning(
            "Email send skipped — RESEND_API_KEY not set. "
            f"to={params.get('to')} subject={params.get('subject')!r}"
        )
        return None
    try:
        result = await asyncio.to_thread(_send_sync, params)
        if result and result.get("id"):
            logger.info(f"Resend sent id={result['id']} to={params.get('to')}")
        return result
    except Exception as exc:  # noqa: BLE001
        logger.error(f"Resend dispatch error: {exc!r}")
        return None


# ---------- Shared template shell ----------
def _shell(title: str, preview: str, body_html: str, footer_note: str = "") -> str:
    return f"""\
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{escape(title)}</title>
  </head>
  <body style="margin:0;padding:0;background:{BRAND_SOFT};font-family:-apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif;color:{BRAND_INK};">
    <div style="display:none;max-height:0;overflow:hidden;color:transparent;">{escape(preview)}</div>
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{BRAND_SOFT};padding:32px 12px;">
      <tr>
        <td align="center">
          <table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff;border:1px solid #e2e8f0;">
            <tr>
              <td style="background:{BRAND_INK};padding:18px 28px;">
                <table role="presentation" width="100%" cellpadding="0" cellspacing="0">
                  <tr>
                    <td style="color:#ffffff;font-weight:900;letter-spacing:-0.02em;font-size:16px;">
                      <span style="background:{BRAND_ACCENT};display:inline-block;width:24px;height:24px;line-height:24px;text-align:center;margin-right:10px;color:#ffffff;">◆</span>
                      MARTEK<span style="color:{BRAND_ACCENT};">·</span>MARINE
                    </td>
                    <td align="right" style="color:#ffffff;opacity:0.6;font-family:'IBM Plex Mono',ui-monospace,Menlo,monospace;font-size:10px;letter-spacing:0.25em;text-transform:uppercase;">
                      Service · Spare Parts · Maintenance
                    </td>
                  </tr>
                </table>
              </td>
            </tr>
            <tr>
              <td style="padding:36px 32px 12px 32px;">
                {body_html}
              </td>
            </tr>
            <tr>
              <td style="padding:24px 32px 32px 32px;border-top:1px solid #e2e8f0;color:#64748b;font-size:12px;line-height:1.6;">
                {footer_note or "Martek Marine Services LLP · India · Singapore · Dubai"}
                <br />
                <span style="font-family:'IBM Plex Mono',ui-monospace,Menlo,monospace;font-size:10px;letter-spacing:0.2em;text-transform:uppercase;color:#94a3b8;">
                  © Martek Marine Services LLP · Delivered to worldwide ports
                </span>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""


def _row(label: str, value: Optional[str]) -> str:
    if not value:
        return ""
    return (
        f'<tr>'
        f'<td style="padding:8px 0;color:#64748b;font-family:\'IBM Plex Mono\',ui-monospace,Menlo,monospace;font-size:10px;letter-spacing:0.2em;text-transform:uppercase;width:38%;vertical-align:top;">{escape(label)}</td>'
        f'<td style="padding:8px 0;color:#0B111A;font-size:14px;line-height:1.5;">{escape(str(value))}</td>'
        f'</tr>'
    )


# ---------- Public senders ----------
async def send_quote_notification(quote: dict) -> None:
    """Notify the Martek team of a new quote request."""
    to_addr = _notifications_to()
    subject = f"◆ New quote request — {quote.get('service') or 'General inquiry'}"

    rows = "".join([
        _row("Service", quote.get("service")),
        _row("Name", quote.get("name")),
        _row("Company", quote.get("company")),
        _row("Vessel / IMO", quote.get("vessel")),
        _row("Email", quote.get("email")),
        _row("Phone", quote.get("phone")),
    ])

    message_html = escape(quote.get("message") or "").replace("\n", "<br />")
    quote_id = quote.get("id") or ""

    body = f"""\
<p style="font-family:'IBM Plex Mono',ui-monospace,Menlo,monospace;font-size:11px;letter-spacing:0.3em;text-transform:uppercase;color:{BRAND_ACCENT};margin:0 0 8px 0;">◢ NEW REQUEST · #{escape(quote_id[:8])}</p>
<h1 style="margin:0 0 16px 0;font-size:26px;font-weight:900;letter-spacing:-0.02em;line-height:1.15;color:{BRAND_INK};">A new quote just landed.</h1>
<p style="color:#475569;font-size:15px;line-height:1.6;margin:0 0 24px 0;">A visitor has submitted a request through the Martek Marine site. Details below — hit <strong>Reply</strong> to respond straight to the customer.</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-top:1px solid #e2e8f0;border-bottom:1px solid #e2e8f0;margin:0 0 24px 0;">
  {rows}
</table>
<div style="background:{BRAND_SOFT};padding:20px;border-left:3px solid {BRAND_ACCENT};">
  <p style="font-family:'IBM Plex Mono',ui-monospace,Menlo,monospace;font-size:10px;letter-spacing:0.2em;text-transform:uppercase;color:{BRAND_ACCENT};margin:0 0 8px 0;">◢ Request details</p>
  <p style="margin:0;color:{BRAND_INK};font-size:15px;line-height:1.6;">{message_html or '—'}</p>
</div>
"""
    text = (
        f"New quote request (#{quote_id[:8]})\n\n"
        f"Service: {quote.get('service')}\n"
        f"Name:    {quote.get('name')}\n"
        f"Company: {quote.get('company') or '-'}\n"
        f"Vessel:  {quote.get('vessel') or '-'}\n"
        f"Email:   {quote.get('email')}\n"
        f"Phone:   {quote.get('phone') or '-'}\n\n"
        f"Message:\n{quote.get('message')}\n"
    )

    await _send({
        "from": _from_address(),
        "to": [to_addr],
        "reply_to": quote.get("email") or None,
        "subject": subject,
        "html": _shell(subject, "New quote request from the Martek Marine site", body),
        "text": text,
    })


async def send_quote_acknowledgement(quote: dict) -> None:
    """Send a friendly acknowledgement to the customer who filled the form."""
    to_addr = quote.get("email")
    if not to_addr:
        return
    name = quote.get("name") or "there"
    subject = "We've got your quote request — Martek Marine"

    body = f"""\
<p style="font-family:'IBM Plex Mono',ui-monospace,Menlo,monospace;font-size:11px;letter-spacing:0.3em;text-transform:uppercase;color:{BRAND_ACCENT};margin:0 0 8px 0;">◢ Received</p>
<h1 style="margin:0 0 12px 0;font-size:26px;font-weight:900;letter-spacing:-0.02em;line-height:1.15;color:{BRAND_INK};">Thanks, {escape(name)} — we've received your request.</h1>
<p style="color:#475569;font-size:15px;line-height:1.6;margin:0 0 24px 0;">
  Our team has your request for <strong>{escape(quote.get('service') or 'service support')}</strong>. We usually respond within one business day with a quotation, lead time and the nearest port we can ship to.
</p>
<div style="background:{BRAND_SOFT};padding:20px;border-left:3px solid {BRAND_ACCENT};margin:0 0 24px 0;">
  <p style="font-family:'IBM Plex Mono',ui-monospace,Menlo,monospace;font-size:10px;letter-spacing:0.2em;text-transform:uppercase;color:#64748b;margin:0 0 8px 0;">Your reference</p>
  <p style="margin:0;font-weight:700;font-size:16px;color:{BRAND_INK};">#{escape((quote.get('id') or '')[:8])}</p>
</div>
<p style="color:#475569;font-size:14px;line-height:1.6;margin:0;">
  Need to reach us sooner? Call <strong>+91 97691 70311</strong> · <strong>+91 91379 41860</strong><br />
  or email <a href="mailto:info@martekmarineservices.com" style="color:{BRAND_ACCENT};text-decoration:none;">info@martekmarineservices.com</a>.
</p>
"""
    text = (
        f"Thanks, {name} — we've received your request.\n\n"
        f"Service: {quote.get('service')}\n"
        f"Reference: #{(quote.get('id') or '')[:8]}\n\n"
        "Our team usually responds within one business day.\n\n"
        "Need to reach us sooner? +91 97691 70311 / +91 91379 41860 · info@martekmarineservices.com\n"
    )

    await _send({
        "from": _from_address(),
        "to": [to_addr],
        "reply_to": _notifications_to(),
        "subject": subject,
        "html": _shell(subject, "We've received your Martek Marine quote request", body),
        "text": text,
    })


async def send_password_reset(email: str, token: str, name: Optional[str] = None) -> None:
    """Send the password reset link to the user."""
    base = _public_url()
    reset_link = f"{base}/reset-password?token={token}" if base else f"/reset-password?token={token}"
    subject = "Reset your Martek Marine password"
    display_name = escape(name or email.split("@")[0])

    body = f"""\
<p style="font-family:'IBM Plex Mono',ui-monospace,Menlo,monospace;font-size:11px;letter-spacing:0.3em;text-transform:uppercase;color:{BRAND_ACCENT};margin:0 0 8px 0;">◢ Password reset</p>
<h1 style="margin:0 0 12px 0;font-size:26px;font-weight:900;letter-spacing:-0.02em;line-height:1.15;color:{BRAND_INK};">Reset your password, {display_name}.</h1>
<p style="color:#475569;font-size:15px;line-height:1.6;margin:0 0 24px 0;">
  Someone (hopefully you) asked to reset the password on your Martek Marine account. Click the button below to set a new one. This link is good for the next <strong>30 minutes</strong>.
</p>
<div style="margin:0 0 28px 0;">
  <a href="{escape(reset_link)}" style="background:{BRAND_ACCENT};color:#ffffff;text-decoration:none;display:inline-block;padding:16px 28px;font-weight:700;letter-spacing:0.15em;text-transform:uppercase;font-size:12px;">Reset password</a>
</div>
<p style="color:#64748b;font-size:12px;line-height:1.6;margin:0 0 8px 0;">Or paste this URL into your browser:</p>
<p style="color:{BRAND_INK};font-family:'IBM Plex Mono',ui-monospace,Menlo,monospace;font-size:12px;word-break:break-all;background:{BRAND_SOFT};padding:12px;border:1px dashed #cbd5e1;margin:0 0 24px 0;">{escape(reset_link)}</p>
<p style="color:#64748b;font-size:13px;line-height:1.6;margin:0;">If you didn't request this, you can safely ignore this email — your current password stays active.</p>
"""
    text = (
        f"Reset your Martek Marine password\n\n"
        f"Reset link (valid 30 min):\n{reset_link}\n\n"
        "If you didn't request this, you can safely ignore this email.\n"
    )

    await _send({
        "from": _from_address(),
        "to": [email],
        "subject": subject,
        "html": _shell(subject, "Reset your Martek Marine password", body),
        "text": text,
    })

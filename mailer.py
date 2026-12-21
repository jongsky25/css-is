"""
Office Connect mailer — sends account emails (invite + password reset).

Honest by design: if no transport is configured, it does NOT pretend to send.
It records the message to an outbox log and reports sent=False, so the caller
can fall back to showing the link to the admin.

TWO TRANSPORTS, tried in this order:

1. HTTPS relay (preferred on the Hugging Face Space) — the Space's network
   blocks outbound SMTP on every port (587 and 465 both time out; see
   docs/MAIL_RELAY_SETUP.md), while outbound HTTPS works fine, which is how
   ai_core.py reaches Gemini. So mail goes out as an HTTPS POST to a Google
   Apps Script web app bound to the sending mailbox, which calls Gmail on our
   behalf. Sending as that real mailbox also means Google signs the mail, so
   there is no SPF/DKIM/DNS setup to arrange.
       CSS_MAIL_RELAY_URL      (the Apps Script /exec web-app URL)
       CSS_MAIL_RELAY_SECRET   (shared token; the script rejects anything else)
       CSS_MAIL_RELAY_NAME     (optional display name, default "Office Connect")

2. SMTP — kept for networks that actually allow it (e.g. the LAN pilot).
       CSS_SMTP_HOST   (required to enable this transport)
       CSS_SMTP_PORT   (default 587 = STARTTLS; 465 = implicit TLS/SSL from
                        connect, auto-detected — no other config needed)
       CSS_SMTP_USER   (login user; also the default From)
       CSS_SMTP_PASS   (login password)
       CSS_SMTP_FROM   (From address; defaults to CSS_SMTP_USER)
       CSS_SMTP_TLS    ("1"/"0", default "1" = STARTTLS; ignored on port 465,
                        which is always encrypted)
"""

from __future__ import annotations
import html as htmlmod
import os
import re
import smtplib
import socket
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr

import time

import httpx

import tzutil as tz

_OUTBOX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outbox.log")

# The relay does one small POST; Apps Script cold-starts can take a few seconds.
_RELAY_TIMEOUT = httpx.Timeout(30.0, connect=10.0)

# A non-JSON 200 usually means a real access misconfiguration (see
# _send_via_relay), but Apps Script is also known to serve a one-off HTML
# interstitial on an infrequently-used deployment (e.g. right after Google's
# own cold-start or cache-warming) even when access is correctly "Anyone" —
# that clears itself a moment later. One short retry tells the two apart
# instead of reporting a permanent-looking failure for a blip.
_RELAY_RETRY_DELAY = 2.0


_real_getaddrinfo = socket.getaddrinfo   # captured before send() ever patches it


def _ipv4_only_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    """Some hosting sandboxes assign the container an IPv6 address with no
    default IPv6 route, so a connection to a host that resolves to IPv6 (e.g.
    Gmail's SMTP servers) fails instantly with "Network is unreachable" —
    before ever trying the IPv4 address that would actually work. Filtering
    resolution to IPv4-only sidesteps that; the hostname itself is untouched,
    so TLS certificate validation still checks the real domain name.

    Calls _real_getaddrinfo, NOT socket.getaddrinfo — send() reassigns the
    latter to this very function while connecting, so looking it up by that
    name here would recurse into itself forever."""
    return _real_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)


# ---- Delivery policy (admin-set at /admin/email) -----------------------------
#
# mailer stays DB-free: the app and the reminder sweep install a loader that
# returns {"redirect_to", "from_name", "reply_to", "subject_prefix"} (blank =
# unset). Applied to every message, account mail included: a staging redirect
# that let a password reset through to a real person would defeat its purpose.

_policy_loader = None


def set_policy_loader(fn):
    global _policy_loader
    _policy_loader = fn


def delivery_policy():
    try:
        pol = _policy_loader() if _policy_loader else None
    except Exception:                                  # noqa: BLE001 - a broken policy read must never stop mail
        pol = None
    return {k: " ".join(str((pol or {}).get(k) or "").split()) for k in
            ("redirect_to", "from_name", "reply_to", "subject_prefix")}


def _apply_policy(to, subject, body, html):
    """(to, subject, body, html, from_name, reply_to) after the admin's delivery policy."""
    pol = delivery_policy()
    if pol["redirect_to"]:
        note = f"[Staging copy — this would have gone to {to}]"
        subject = f"[Staging: {to}] {subject}"
        body = f"{note}\n\n{body}"
        if html:
            html = f'<div style="font:12px Arial;background:#fff3cd;padding:6px 10px">{_e(note)}</div>' + html
        to = pol["redirect_to"]
    if pol["subject_prefix"]:
        subject = f"{pol['subject_prefix']} {subject}"
    return to, subject, body, html, pol["from_name"], pol["reply_to"]


def relay_configured():
    return bool(os.environ.get("CSS_MAIL_RELAY_URL") and os.environ.get("CSS_MAIL_RELAY_SECRET"))


def smtp_configured():
    return bool(os.environ.get("CSS_SMTP_HOST"))


def email_configured():
    """True when ANY transport can actually send."""
    return relay_configured() or smtp_configured()


def _from_addr():
    return os.environ.get("CSS_SMTP_FROM") or os.environ.get("CSS_SMTP_USER") or "css-is@localhost"


def _record(to, subject, body, note):
    """Append the message to the outbox log so an undelivered link is never lost."""
    try:
        with open(_OUTBOX, "a", encoding="utf-8") as f:
            f.write(f"\n===== {tz.now_iso()} [{note}] =====\n")
            f.write(f"To: {to}\nSubject: {subject}\n\n{body}\n")
    except OSError:
        pass


def _post_to_relay(url, payload):
    """One raw POST to the relay. Returns (resp, exc) — exactly one is None."""
    try:
        # follow_redirects is REQUIRED: an Apps Script /exec URL answers with a
        # 302 over to script.googleusercontent.com and only that second
        # response carries the JSON. httpx does not follow redirects by
        # default, so without this every send would read as a failure.
        return httpx.post(url, json=payload, timeout=_RELAY_TIMEOUT, follow_redirects=True), None
    except Exception as e:                   # noqa: BLE001 - report, don't crash a request
        return None, e


def _get_relay_reply(url):
    """Re-fetch a URL with a plain GET — used ONLY to retry reading the
    relay's reply, never to retry the send. Returns (resp, exc)."""
    try:
        return httpx.get(url, timeout=_RELAY_TIMEOUT, follow_redirects=True), None
    except Exception as e:                   # noqa: BLE001 - report, don't crash a request
        return None, e


def _parse_relay_json(resp):
    if resp is None or resp.status_code != 200:
        return None
    try:
        return resp.json()
    except ValueError:
        return None


# Apps Script's own HTML error pages for a request that never ran doPost() to
# completion — the reference script catches everything inside doPost() and
# answers JSON, so one of these means the script itself couldn't run.
_APPS_SCRIPT_ERROR_RE = re.compile(
    r"(Script function not found: \w+|Authorization is required to perform that action)")


def _relay_not_run_reason(resp):
    """For a 200 reply that isn't JSON: the reason doPost() definitely did NOT
    run, or None when it may well have (the ambiguous echo case below).

    The URL the redirects ended on tells the two apart. doPost() ran → Google
    302s to script.googleusercontent.com/macros/echo to hand back its reply.
    Web-app access not set to "Anyone" (or a Workspace domain that only allows
    "Anyone within <domain>") → Google 302s the anonymous POST to
    accounts.google.com, whose sign-in page answers 200 — the request never
    reached the script, so nothing was sent and nothing can be double-sent."""
    try:
        url = httpx.URL(str(resp.url))
    except Exception:                        # noqa: BLE001 - unparseable: stay ambiguous
        return None
    if url.host == "accounts.google.com" or "ServiceLogin" in url.path:
        return ("the relay answered with a Google sign-in page, so the script "
                "never ran. Its web app access isn't set to \"Anyone\" — "
                "redeploy it with that access (see docs/MAIL_RELAY_SETUP.md)")
    if url.host != "script.googleusercontent.com":
        m = _APPS_SCRIPT_ERROR_RE.search(resp.text or "")
        if m:
            return (f"the relay script couldn't run (Apps Script said "
                    f"\"{m.group(1)}\"). Check its code and redeploy a new "
                    f"version (see docs/MAIL_RELAY_SETUP.md)")
    return None


def _send_via_relay(to, subject, body, html=None, attachments=None, from_name="", reply_to=""):
    """POST the message to the Apps Script web app, which sends it as the
    mailbox the script belongs to. Returns {'sent': bool, 'detail': str}."""
    url = os.environ["CSS_MAIL_RELAY_URL"]
    payload = {"secret": os.environ["CSS_MAIL_RELAY_SECRET"],
               "to": to, "subject": subject, "text": body, "html": html or "",
               "fromName": from_name or os.environ.get("CSS_MAIL_RELAY_NAME", "Office Connect")}
    if reply_to:
        payload["replyTo"] = reply_to                  # an older relay script ignores the key
    if attachments:
        # Needs the relay script updated to read `attachments` (docs/MAIL_RELAY_SETUP.md); an older
        # script simply ignores the key and the mail goes out without the file.
        import base64
        payload["attachments"] = [{"name": n, "mimeType": m.split(";")[0], "base64": base64.b64encode(b).decode("ascii")}
                                  for n, m, b in attachments]

    resp, exc = _post_to_relay(url, payload)
    if exc is not None:
        _record(to, subject, body, f"SEND FAILED (relay): {exc}")
        return {"sent": False, "detail": f"Email send failed: mail relay unreachable ({exc})"}

    if resp.status_code != 200:
        # Apps Script returns the login page (HTML) instead of JSON when the
        # web app was deployed without "Anyone" access — a common setup slip
        # worth naming rather than dumping raw markup at the admin.
        _record(to, subject, body, f"SEND FAILED (relay HTTP {resp.status_code})")
        return {"sent": False,
                "detail": f"Email send failed: mail relay returned HTTP {resp.status_code}"}

    data = _parse_relay_json(resp)
    if data is None:
        reason = _relay_not_run_reason(resp)
        if reason:
            _record(to, subject, body, f"SEND FAILED (relay: {reason})")
            return {"sent": False, "detail": f"Email not sent: {reason}."}
    if data is None:
        # Not a sign-in page or script error page: doPost() has almost
        # certainly ALREADY run by the time this POST gets a response — its 302 just points at an "echo" URL Google uses to hand back the
        # JSON doPost() returned, and MailApp.sendEmail() inside doPost() has
        # already fired. A flaky echo step here means the mail still went
        # out; only the confirmation failed to come back as JSON. So the
        # retry MUST be a plain GET on that same (already-redirected-to) URL
        # — the reference relay script defines no doGet, so a GET can never
        # re-trigger doPost() — and must NEVER be another POST, which would
        # re-run doPost() and send the message a second time.
        time.sleep(_RELAY_RETRY_DELAY)
        resp2, exc2 = _get_relay_reply(resp.url)
        data = _parse_relay_json(resp2) if exc2 is None else None

    if data is None:
        # doPost() ran exactly once (during the original POST, above) — the
        # GET retry only re-fetches the same echo URL and never re-invokes
        # it. Both attempts answered with HTTP 200, the one signal that
        # actually distinguishes a real access misconfiguration, where the
        # request never reaches doPost() at all. Real-world testing on this
        # exact deployment (access confirmed "Anyone") showed the mail is
        # reliably delivered in this case; only the echo step's JSON
        # confirmation is unreliable. Reporting this as a FAILURE would
        # invite an admin to click "Resend email" again, which — unlike this
        # GET-only retry — really would send the message a second time. So a
        # 200 with no parseable JSON is reported as sent, with the
        # uncertainty named plainly, never as a failure that prompts a
        # manual resend.
        _record(to, subject, body, "SENT (relay, unconfirmed — 200 with no parseable reply)")
        return {"sent": True, "detail": (
            "Email likely sent — the mail relay answered but didn't confirm "
            "it with the usual reply, which normally means Apps Script already "
            "ran and sent the message before this reply came back. Check the "
            "recipient's inbox to be sure; if it truly didn't arrive, see "
            "docs/MAIL_RELAY_SETUP.md and \"Send test to me\" on Admin → Email.")}
    return _relay_result(to, subject, body, data)


def _relay_result(to, subject, body, data):
    if not data.get("ok"):
        err = str(data.get("error") or "unknown error")
        _record(to, subject, body, f"SEND FAILED (relay: {err})")
        return {"sent": False, "detail": f"Email send failed: mail relay said {err}"}
    _record(to, subject, body, "SENT (relay)")
    return {"sent": True, "detail": "Email sent."}


def send(to, subject, body, html=None, attachments=None):
    """Send an email. `html` is optional — when given, the message is sent as
    text+HTML alternatives (a client shows whichever it supports); when
    omitted, plain text only. Returns {'sent': bool, 'detail': str}.
    With no transport configured, records to the outbox and reports sent=False."""
    to, subject, body, html, from_name, reply_to = _apply_policy(to, subject, body, html)
    if not email_configured():
        _record(to, subject, body, "NOT SENT - no mail transport configured")
        return {"sent": False, "detail": "Email is not configured on this server."}
    if relay_configured():
        return _send_via_relay(to, subject, body, html=html, attachments=attachments,
                               from_name=from_name, reply_to=reply_to)
    host = os.environ["CSS_SMTP_HOST"]
    port = int(os.environ.get("CSS_SMTP_PORT", "587"))
    use_tls = os.environ.get("CSS_SMTP_TLS", "1") != "0"
    user = os.environ.get("CSS_SMTP_USER")
    pw = os.environ.get("CSS_SMTP_PASS")

    msg = EmailMessage()
    msg["From"] = formataddr((from_name, _from_addr())) if from_name else _from_addr()
    if reply_to:
        msg["Reply-To"] = reply_to
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    if html:
        msg.add_alternative(html, subtype="html")
    for fname, mime, data in (attachments or ()):
        main, _, sub = mime.split(";")[0].partition("/")
        msg.add_attachment(data, maintype=main or "application", subtype=sub or "octet-stream", filename=fname)
    try:
        socket.getaddrinfo = _ipv4_only_getaddrinfo
        # Port 465 is implicit TLS from the first byte (SMTP_SSL); STARTTLS
        # (port 587 and friends) upgrades a plain connection after EHLO.
        # Mixing them up talks the wrong protocol to the server.
        smtp_cls = smtplib.SMTP_SSL if port == 465 else smtplib.SMTP
        with smtp_cls(host, port, timeout=15) as s:
            if use_tls and port != 465:
                s.starttls()
            if user and pw:
                s.login(user, pw)
            s.send_message(msg)
        _record(to, subject, body, "SENT")
        return {"sent": True, "detail": "Email sent."}
    except Exception as e:                       # noqa: BLE001 - report, don't crash a request
        _record(to, subject, body, f"SEND FAILED: {e}")
        return {"sent": False, "detail": f"Email send failed: {e}"}
    finally:
        socket.getaddrinfo = _real_getaddrinfo


def send_status(result):
    """Classify a mailer.send() result dict into the email_log status
    vocabulary (docs/ADMIN_EMAIL_FEATURES_PLAN.md Phase 6): 'sent', 'failed',
    or 'not_configured'. Never 'skipped_off' — that's decided by the caller
    BEFORE send() is even attempted, since a disabled feature makes no
    attempt at all."""
    if result["sent"]:
        return "sent"
    return "not_configured" if not email_configured() else "failed"


# ---- HTML template (all composers below share this shell) -------------------
#
# Email HTML is a different discipline from web HTML: no <style> block (many
# clients strip it), no flexbox/grid, every rule inline, and layout done with
# <table> so it degrades safely in Outlook's Word rendering engine. Colors
# match the app's light-mode palette (static/css/app.css --accent etc.); the
# header leads with "Office Connect" — that's the product's name now.
#
# `intro` and `extra_html` are pre-built HTML fragments — callers interpolate
# their own dynamic values (names, titles, dates, remarks) through _e() before
# embedding them, since this shell does not escape those two params. Every
# other param (`greeting`, `heading`, `footnote`, and `label`/`text` inside
# _note_box_html) IS escaped internally — pass those as plain, unescaped text.

_ACCENT = "#1040a0"
_GREEN = "#1a7f37"
_RED = "#b42318"
_INK = "#1b2230"
_SOFT = "#5a6473"
_BORDER = "#e2e8f0"
_BG = "#f4f6fa"


def _e(value):
    """Shorthand HTML-escape for interpolating dynamic data into intro/extra_html."""
    return htmlmod.escape(str(value)) if value is not None else ""


def _button_html(label, link, color=None):
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:26px 0;">'
            f'<tr><td style="border-radius:8px; background:{color or _ACCENT};">'
            f'<a href="{link}" target="_blank" style="display:inline-block; padding:13px 28px; '
            f'font-family:Arial,Helvetica,sans-serif; font-size:15px; font-weight:700; '
            f'color:#ffffff; text-decoration:none; border-radius:8px;">{htmlmod.escape(label)}</a>'
            f'</td></tr></table>')


def _list_html(rows):
    items = "".join(
        f'<li style="margin:0 0 6px; font-family:Arial,Helvetica,sans-serif; '
        f'font-size:14px; color:{_INK};">{htmlmod.escape(r)}</li>' for r in rows)
    return f'<ul style="margin:0 0 18px; padding-left:20px;">{items}</ul>'


def _section_label_html(text):
    return (f'<p style="margin:0 0 6px; font-family:Arial,Helvetica,sans-serif; '
            f'font-size:13px; font-weight:700; color:{_INK};">{htmlmod.escape(text)}</p>')


def _note_box_html(label, text):
    """A shaded callout for an admin remark or a reply quote — e.g. the note
    on a decided wellness/AWA request, or a reply to Spot Feedback."""
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:18px 0;">'
            f'<tr><td style="padding:12px 16px; background:{_BG}; border-left:3px solid {_ACCENT}; border-radius:4px;">'
            f'<p style="margin:0 0 2px; font-family:Arial,Helvetica,sans-serif; font-size:11px; font-weight:700; '
            f'color:{_SOFT}; text-transform:uppercase; letter-spacing:.03em;">{htmlmod.escape(label)}</p>'
            f'<p style="margin:0; font-family:Arial,Helvetica,sans-serif; font-size:14px; line-height:1.5; '
            f'color:{_INK};">{htmlmod.escape(text)}</p></td></tr></table>')


def _email_html(greeting, heading, intro, cta_label=None, link=None, footnote="", extra_html=""):
    """`cta_label`/`link` are the shell's own single call-to-action button — most
    composers pass both. Omit them (leave both None) when `extra_html` already
    supplies its own action button(s) and no further "click here" / "paste this
    link" fallback should be shown (e.g. the wellness decide-by-email buttons,
    which are the only thing this recipient should be able to click)."""
    button = _button_html(cta_label, link) if (cta_label and link) else ""
    footnote_html = (f'<p style="margin:0; font-family:Arial,Helvetica,sans-serif; font-size:13px; '
                      f'line-height:1.6; color:{_SOFT};">{htmlmod.escape(footnote)}</p>') if footnote else ""
    paste_link_html = (f'<p style="margin:22px 0 0; font-family:Arial,Helvetica,sans-serif; font-size:12px; '
                        f'line-height:1.5; color:{_SOFT}; word-break:break-all;">Or paste this link into your '
                        f'browser:<br><a href="{link}" style="color:{_ACCENT};">{link}</a></p>') if link else ""
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="margin:0; padding:0; background:{_BG};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{_BG}; padding:32px 16px;">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:520px; background:#ffffff; border:1px solid {_BORDER}; border-radius:12px;">
<tr><td style="padding:26px 32px 18px; border-bottom:1px solid {_BORDER};">
  <div style="font-family:Arial,Helvetica,sans-serif; font-weight:800; font-size:18px; color:{_INK};">Office Connect</div>
  <div style="font-family:Arial,Helvetica,sans-serif; font-size:11px; color:{_SOFT}; letter-spacing:.04em; text-transform:uppercase; margin-top:3px;">Bureau of Local Health Systems Development</div>
</td></tr>
<tr><td style="padding:30px 32px;">
  <p style="margin:0 0 6px; font-family:Arial,Helvetica,sans-serif; font-size:14px; color:{_SOFT};">{htmlmod.escape(greeting)}</p>
  <h1 style="margin:0 0 14px; font-family:Arial,Helvetica,sans-serif; font-size:20px; color:{_INK};">{htmlmod.escape(heading)}</h1>
  <p style="margin:0; font-family:Arial,Helvetica,sans-serif; font-size:15px; line-height:1.6; color:{_INK};">{intro}</p>
  {extra_html}
  {button}
  {footnote_html}
  {paste_link_html}
</td></tr>
<tr><td style="padding:16px 32px; background:{_BG}; border-top:1px solid {_BORDER}; border-radius:0 0 12px 12px;">
  <p style="margin:0; font-family:Arial,Helvetica,sans-serif; font-size:12px; color:{_SOFT};">This is an automated message from Office Connect. Please do not reply to this email.</p>
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""


# ---- message composers ------------------------------------------------------

def invite_message(name, link, inviter=None):
    """Returns (subject, plain_text_body, html_body)."""
    subject = "Your Office Connect account — set your password"
    who = f" by {inviter}" if inviter else ""
    body = (f"Hello {name or 'there'},\n\n"
            f"An account was created for you{who} on Office Connect, the bureau's "
            f"staff system. To finish setting it up, choose your password here:\n\n"
            f"  {link}\n\n"
            f"This link expires in 7 days. If you weren't expecting this, you can "
            f"ignore this message.\n")
    intro = (f"An account was created for you{htmlmod.escape(who)} on Office Connect, the "
             f"bureau's staff system. To finish setting it up, choose your password below.")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Set up your account",
        intro=intro,
        cta_label="Set your password",
        link=link,
        footnote="This link expires in 7 days. If you weren't expecting this, you can safely "
                 "ignore this message.",
    )
    return subject, body, html


def reset_message(name, link):
    """Returns (subject, plain_text_body, html_body)."""
    subject = "Office Connect — reset your password"
    body = (f"Hello {name or 'there'},\n\n"
            f"We received a request to reset your Office Connect password. Set a new one here:\n\n"
            f"  {link}\n\n"
            f"This link expires in 1 hour. If you didn't request this, you can safely "
            f"ignore this message — your password won't change.\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Reset your password",
        intro="We received a request to reset your Office Connect password. Set a new one below.",
        cta_label="Reset your password",
        link=link,
        footnote="This link expires in 1 hour. If you didn't request this, you can safely "
                 "ignore this message — your password won't change.",
    )
    return subject, body, html


def recovery_message(name, link, event_title=None):
    where = f" for {event_title}" if event_title else ""
    subject = f"Your registration link{where}"
    body = (f"Hello {name or 'there'},\n\n"
            f"Here is your personal link back to your registration{where}. "
            f"Open it on any device to pick up where you left off and give your "
            f"feedback:\n\n"
            f"  {link}\n\n"
            f"Keep this link to yourself — it's tied to your registration.\n")
    return subject, body


def event_update_message(name, link, event_title, update_text):
    """Returns (subject, plain_text_body, html_body). An organizer's pinned update,
    emailed to a registrant with their own link back to the activity page."""
    update_text = (update_text or "").replace("\r\n", "\n").replace("\r", "\n")
    subject = f"Update — {event_title}"
    body = (f"Hello {name or 'there'},\n\n"
            f"There's an update for “{event_title}”:\n\n"
            f"{update_text}\n\n"
            f"Your personal link to the activity page:\n\n"
            f"  {link}\n\n"
            f"Keep this link to yourself — it's tied to your registration.\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="An update for your activity",
        intro=(f"There's an update for &ldquo;{_e(event_title)}&rdquo;:<br><br>"
               f"{_e(update_text).replace(chr(10), '<br>')}"),
        cta_label="Open the activity page",
        link=link,
        footnote="Keep this link to yourself — it's tied to your registration.",
    )
    return subject, body, html


def css_reminder_message(name, link, event_title, close_label=None):
    """Returns (subject, plain_text_body, html_body). The organizer's one-click
    nudge from Monitor to a registrant who hasn't finished the activity's
    feedback. `link` is their own resume link (same as the recovery email), so
    it lands them back on the forms they still owe."""
    by = f" by {close_label}" if close_label else ""
    subject = f"Reminder — please finish your feedback for {event_title}"
    body = (f"Hello {name or 'there'},\n\n"
            f"Thank you for joining “{event_title}”. Your feedback isn't "
            f"finished yet — please complete it{by}. Your personal link picks "
            f"up where you left off:\n\n"
            f"  {link}\n\n"
            f"Keep this link to yourself — it's tied to your registration.\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Your feedback isn't finished yet",
        intro=(f"Thank you for joining &ldquo;{_e(event_title)}&rdquo;. Please "
               f"complete your feedback{_e(by)} — your personal link picks up "
               f"where you left off."),
        cta_label="Finish my feedback",
        link=link,
        footnote="Keep this link to yourself — it's tied to your registration.",
    )
    return subject, body, html


def registration_confirmed_message(name, link, event_title, event_date=None, venue=None):
    """Returns (subject, plain_text_body, html_body). Sent right after an
    attendee registers (or asks for their personal link again)."""
    when = f" on {event_date}" if event_date else ""
    where = f" at {venue}" if venue else ""
    subject = f"You're registered — {event_title}"
    body = (f"Hello {name or 'there'},\n\n"
            f"You're registered for “{event_title}”{when}{where}. Save this email or "
            f"bookmark the link below. It's how you get event updates, the feedback "
            f"forms (open once the activity starts) and your certificate:\n\n"
            f"  {link}\n\n"
            f"If you didn't request this, you can ignore this message.\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="You're registered",
        intro=(f"You're registered for &ldquo;{_e(event_title)}&rdquo;{_e(when)}{_e(where)}. "
               f"Save this email or bookmark the link below. It's how you get event "
               f"updates, the feedback forms (open once the activity starts) and your "
               f"certificate."),
        cta_label="Open my event page",
        link=link,
        footnote="If you didn't request this, you can safely ignore this message.",
    )
    return subject, body, html


# ---- action-needed notifications --------------------------------------------
# Each returns (subject, plain_text_body, html_body), same shape as invite/reset.

def certificate_ready_message(name, link, event_title):
    """Returns (subject, plain_text_body, html_body). Sent once, the moment an
    attendee finishes every feedback form on an activity that has certificates
    enabled — mirrors the button that already appears on the thanks/link-tree
    pages, for the participant who doesn't come back to click it."""
    subject = f"Your Certificate of Appearance is ready — {event_title}"
    body = (f"Hello {name or 'there'},\n\n"
            f"Thanks for completing your feedback for “{event_title}”. Your "
            f"Certificate of Appearance is ready to download:\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Your certificate is ready",
        intro=(f"Thanks for completing your feedback for &ldquo;{_e(event_title)}&rdquo;. "
               f"Your Certificate of Appearance is ready to download."),
        cta_label="Download your certificate",
        link=link,
    )
    return subject, body, html


def raffle_winner_message(name, event_title, prize, link):
    """Returns (subject, plain_text_body, html_body). Sent to a raffle winner who
    left an email on file (registered attendees only — anonymous/walk-in
    commenters are still announced on the draw screen, just not emailed)."""
    prize_text = prize or "a prize"
    subject = f"You won the raffle — {event_title}!"
    body = (f"Hello {name or 'there'},\n\n"
            f"Congratulations — you won {prize_text} in the raffle for "
            f"“{event_title}”! Get in touch with the organizer to claim it.\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="You won the raffle!",
        intro=(f"Congratulations — you won {_e(prize_text)} in the raffle for "
               f"&ldquo;{_e(event_title)}&rdquo;! Get in touch with the organizer "
               f"to claim it."),
        cta_label="View the activity",
        link=link,
    )
    return subject, body, html


def event_reminder_message(name, title, event_date, venue, link):
    """Returns (subject, plain_text_body, html_body). Sent the day before an
    activity to a registrant, its creator, or its section chief — `link` is
    whichever page fits the recipient (their registration, or the monitor)."""
    when = f" tomorrow, {event_date}" if event_date else " tomorrow"
    where = f" at {venue}" if venue else ""
    subject = f"Reminder — {title} is tomorrow"
    body = (f"Hello {name or 'there'},\n\n"
            f"“{title}” is happening{when}{where}.\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Your activity is tomorrow",
        intro=f"&ldquo;{_e(title)}&rdquo; is happening{_e(when)}{_e(where)}.",
        cta_label="View details",
        link=link,
    )
    return subject, body, html


def event_dates_changed_message(name, title, old_when, new_when, venue, link):
    """Returns (subject, plain_text_body, html_body). Sent to a registrant when an
    organiser re-dates an activity they signed up for."""
    where = f" at {venue}" if venue else ""
    subject = f"New date — {title}"
    body = (f"Hello {name or 'there'},\n\n"
            f"“{title}” has moved{where}.\n\n"
            f"  Was: {old_when}\n  Now: {new_when}\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="The date changed",
        intro=(f"&ldquo;{_e(title)}&rdquo; has moved{_e(where)}. "
               f"It was {_e(old_when)}; it is now <strong>{_e(new_when)}</strong>."),
        cta_label="View your registration",
        link=link,
    )
    return subject, body, html


def meeting_notice_message(name, title, when, where, meeting_link, agenda, others, sender, link):
    """Returns (subject, plain_text_body, html_body). The notice of meeting a person sends from a calendar item:
    what, when, where, the online link if any, the agenda they typed, and who else is expected from other offices."""
    subject = f"Notice of meeting — {title}"
    agenda_lines = [l for l in str(agenda or "").split("\n") if l.strip()]
    rows = [("When", when), ("Where", where)] + ([("Link", meeting_link)] if meeting_link else [])
    body = (f"Hello {name or 'there'},\n\n{sender} is inviting you to a meeting.\n\n  {title}\n"
            + "".join(f"  {k}: {v}\n" for k, v in rows)
            + ("\nAgenda:\n" + "\n".join(f"  {l}" for l in agenda_lines) + "\n" if agenda_lines else "")
            + ("\nAlso expected:\n" + "\n".join(f"  {o}" for o in others) + "\n" if others else "")
            + f"\nSee it on the calendar:\n  {link}\n")
    cells = "".join(
        f'<tr><td style="padding:6px 12px 6px 0; font-family:Arial,Helvetica,sans-serif; font-size:13px; '
        f'color:{_SOFT}; vertical-align:top;">{_e(k)}</td>'
        f'<td style="padding:6px 0; font-family:Arial,Helvetica,sans-serif; font-size:14px; color:{_INK};">{_e(v)}</td></tr>'
        for k, v in rows)
    extra = (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:16px 0 4px;">{cells}</table>')
    if agenda_lines:
        extra += (f'<p style="font-family:Arial,Helvetica,sans-serif; font-size:13px; color:{_SOFT}; margin:12px 0 4px;">Agenda</p>'
                  f'<p style="font-family:Arial,Helvetica,sans-serif; font-size:14px; color:{_INK}; margin:0;">'
                  + "<br>".join(_e(l) for l in agenda_lines) + "</p>")
    if others:
        extra += (f'<p style="font-family:Arial,Helvetica,sans-serif; font-size:13px; color:{_SOFT}; margin:12px 0 4px;">Also expected</p>'
                  f'<p style="font-family:Arial,Helvetica,sans-serif; font-size:14px; color:{_INK}; margin:0;">'
                  + "<br>".join(_e(o) for o in others) + "</p>")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Notice of meeting",
        intro=f"{_e(sender)} is inviting you to <strong>{_e(title)}</strong>.",
        extra_html=extra, cta_label="See it on the calendar", link=link)
    return subject, body, html


def calendar_css_nudge_message(name, title, when, link):
    """Returns (subject, plain_text_body, html_body). Sent once, the day after a
    training that was only on the calendar, to ask the organiser if they want to
    collect feedback for it."""
    subject = f"Collect feedback for “{title}”?"
    body = (f"Hello {name or 'there'},\n\n"
            f"“{title}” ({when}) is on the calendar but has no feedback form yet. "
            f"If you'd like to collect feedback, you can set one up from it.\n\n"
            f"  {link}\n\n"
            f"If you don't need one, ignore this — we won't ask again.\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Collect feedback?",
        intro=(f"&ldquo;{_e(title)}&rdquo; ({_e(when)}) is on the calendar but has no "
               f"feedback form yet. Set one up from it if you'd like responses. "
               f"We won't ask again."),
        cta_label="Open the calendar item",
        link=link,
    )
    return subject, body, html


_CAL_KIND_WORD = {"added": "New", "changed": "Changed", "cancelled": "Cancelled", "removed": "Removed from"}


def calendar_changes_message(name, rows, link):
    """Returns (subject, plain_text_body, html_body). One email per person per burst of calendar
    edits. `rows` is [{kind, title, when, where, what, url}] — kind is added / changed /
    cancelled / removed; `what` says which parts moved for a change."""
    if len(rows) == 1:
        r = rows[0]
        subject = {"added": f"Added to the calendar: {r['title']}",
                   "changed": f"Changed on the calendar: {r['title']}",
                   "cancelled": f"Cancelled: {r['title']}",
                   "removed": f"Taken off your calendar: {r['title']}"}[r["kind"]]
    else:
        subject = f"Calendar update: {len(rows)} items"

    def line(r):
        bits = [r["when"]] + ([r["where"]] if r.get("where") else []) + ([r["what"]] if r.get("what") else [])
        return f"  • {_CAL_KIND_WORD[r['kind']]}: {r['title']} — " + " · ".join(bits) + (f"\n    {r['url']}" if r.get("url") else "")
    body = (f"Hello {name or 'there'},\n\nHere is what changed on the calendar for you:\n\n"
            + "\n".join(line(r) for r in rows) + f"\n\nOpen your calendar:\n  {link}\n\n"
            "You can turn these emails off on your profile.\n")
    cells = "".join(
        f'<tr><td style="padding:6px 12px 6px 0; font-family:Arial,Helvetica,sans-serif; font-size:13px; '
        f'color:{_SOFT}; vertical-align:top;">{_e(_CAL_KIND_WORD[r["kind"]])}</td>'
        f'<td style="padding:6px 0; font-family:Arial,Helvetica,sans-serif; font-size:14px; color:{_INK};">'
        f'<strong>{_e(r["title"])}</strong><br><span style="color:{_SOFT}; font-size:13px;">'
        f'{_e(" · ".join([r["when"]] + ([r["where"]] if r.get("where") else []) + ([r["what"]] if r.get("what") else [])))}'
        f'</span></td></tr>' for r in rows)
    table = (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
             f'style="margin:16px 0 4px;">{cells}</table>')
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Your calendar changed",
        intro="Here is what was added, changed or cancelled for you.",
        extra_html=table, cta_label="Open my calendar", link=link,
        footnote="You can turn these emails off on your profile.",
    )
    return subject, body, html


def birthday_tomorrow_message(name, day_label, celebrants, link):
    """Returns (subject, plain_text_body, html_body). To a celebration coordinator the day before:
    `celebrants` is [(name, unit)]. Only people who chose to share their birthday with this
    coordinator are ever listed."""
    one = len(celebrants) == 1
    subject = (f"Tomorrow: {celebrants[0][0]}'s birthday" if one else f"Tomorrow: {len(celebrants)} birthdays")
    lines = "\n".join(f"  • {n}" + (f" ({u})" if u else "") for n, u in celebrants)
    body = (f"Hello {name or 'there'},\n\nYou are down as organising birthday celebrations. "
            f"Tomorrow, {day_label}:\n\n{lines}\n\nThe month's list: {link}\n")
    items = "".join(f'<li style="margin:3px 0;">{_e(n)}' + (f' <span style="color:{_SOFT};">({_e(u)})</span>' if u else "") + "</li>"
                    for n, u in celebrants)
    html = _email_html(
        greeting=f"Hi {name or 'there'},", heading="Birthday tomorrow 🎂",
        intro=f"Tomorrow, {_e(day_label)}, you are down to organise a little something for:",
        extra_html=f'<ul style="font-family:Arial,Helvetica,sans-serif; font-size:14px; color:{_INK};">{items}</ul>',
        cta_label="See the month's list", link=link,
        footnote="You get this because an admin ticked you as a celebration coordinator.")
    return subject, body, html


def birthday_month_message(name, month_label, rows, link):
    """Returns (subject, plain_text_body, html_body). The first working day of the month, to a
    coordinator: `rows` is [(day_label, name, unit)] for birthdays shared with them."""
    subject = f"{month_label} celebrants"
    lines = "\n".join(f"  {d}  {n}" + (f" ({u})" if u else "") for d, n, u in rows)
    body = (f"Hello {name or 'there'},\n\nBirthdays this month ({len(rows)}):\n\n{lines}\n\n"
            f"Printable list: {link}\n")
    cells = "".join(f'<tr><td style="padding:4px 12px 4px 0; font-family:Arial,Helvetica,sans-serif; font-size:13px; '
                    f'color:{_SOFT};">{_e(d)}</td><td style="padding:4px 0; font-family:Arial,Helvetica,sans-serif; '
                    f'font-size:14px; color:{_INK};">{_e(n)}' + (f' <span style="color:{_SOFT};">({_e(u)})</span>' if u else "")
                    + "</td></tr>" for d, n, u in rows)
    html = _email_html(
        greeting=f"Hi {name or 'there'},", heading=f"{month_label} celebrants 🎂",
        intro="Here are the birthdays shared with you this month.",
        extra_html=f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:12px 0;">{cells}</table>',
        cta_label="Open the printable list", link=link,
        footnote="You get this because an admin ticked you as a celebration coordinator.")
    return subject, body, html


# Birthday greeting to the celebrant (docs/BIRTHDAY_GREETINGS_PLAN.md). Every message is Tagalog
# and English together, thanks the person, and never mentions age. The pool is read aloud in the
# owner's review before it ships; add to the END so a person's yearly pick stays stable.
GREETING_POOL = (
    ("Maligayang kaarawan! Salamat sa iyong sipag at malasakit sa ating mga kasamahan at sa mga taong ating pinaglilingkuran.",
     "Happy birthday! Thank you for your hard work and your care for our colleagues and the people we serve."),
    ("Isang masaya at mapayapang kaarawan sa iyo! Nawa'y mapuno ng saya ang buong araw mo.",
     "Wishing you a joyful and peaceful birthday. May your whole day be full of happiness."),
    ("Hindi matatawaran ang iyong ambag sa ating opisina. Maraming salamat, at maligayang kaarawan!",
     "Your contribution to our office means more than we can say. Thank you, and happy birthday!"),
    ("Nawa'y pagpalain ka ng mabuting kalusugan, kapayapaan at ng mga taong nagmamahal sa iyo. Maligayang kaarawan!",
     "May you be blessed with good health, peace and the people who love you. Happy birthday!"),
    ("Ngayon ay araw mo. Magpahinga ka nang kaunti, magpakasaya, at damhin kung gaano ka kahalaga sa amin.",
     "Today is your day. Take a moment to rest, enjoy it, and feel how much you matter to us."),
    ("Salamat sa pagiging bahagi ng ating pamilya sa BLHSD. Maligayang kaarawan!",
     "Thank you for being part of our BLHSD family. Happy birthday!"),
    ("Isa kang biyaya sa ating opisina. Nawa'y bumalik sa iyo ang kabutihang ibinibigay mo sa iba.",
     "You are a blessing to our office. May the kindness you give to others come back to you."),
    ("Isa na namang taon ng pag-asa at bagong simula. Mabuhay ka, at maligayang kaarawan!",
     "Another year of hope and fresh starts. Cheers to you, and happy birthday!"),
    ("Pagbati mula sa puso! Sana'y makasama mo ngayon ang mga mahal mo sa buhay.",
     "Warm wishes from the heart! May you spend today with the people you love."),
    ("Ang iyong ngiti at pagtulong ay nagbibigay-sigla sa aming lahat. Maligayang kaarawan!",
     "Your smile and your willingness to help lift all of us. Happy birthday!"),
    ("Sa mga araw na nakapapagod, alalahanin mong mahalaga ka at pinahahalagahan ka namin. Magdiwang ka!",
     "On tiring days, remember that you are valued and appreciated. Go and celebrate!"),
    ("Mula sa aming lahat: maraming salamat, at isang napakasayang kaarawan sa iyo!",
     "From all of us: thank you, and a very happy birthday to you!"),
)


def birthday_greeting_message(name, variant, link):
    """Returns (subject, plain_text_body, html_body). Sent to the celebrant themselves, from BLHSD.
    `variant` picks one of GREETING_POOL (any int; it wraps). No date and no age appear anywhere."""
    tl, en = GREETING_POOL[variant % len(GREETING_POOL)]
    who = name or ""
    subject = f"Maligayang kaarawan, {who}! 🎂 Happy birthday!" if who else "Maligayang kaarawan! 🎂 Happy birthday!"
    sign = "Mula sa lahat ng nasa BLHSD / From all of us at BLHSD"
    body = (f"Mahal naming {who or 'kasama'} / Dear {who or 'colleague'},\n\n{tl}\n\n{en}\n\n{sign}\n\n"
            f"Office Connect: {link}\n")
    intro = (f'{_e(tl)}<br><br><span style="color:{_SOFT};">{_e(en)}</span>'
             f'<br><br><strong>{_e(sign)}</strong>')
    html = _email_html(
        greeting=f"Mahal naming {who or 'kasama'} / Dear {who or 'colleague'},",
        heading="Maligayang kaarawan! 🎂 Happy birthday!",
        intro=intro, cta_label="Buksan ang Office Connect / Open Office Connect", link=link,
        footnote="Natanggap mo ito dahil nasa iyong profile ang iyong kaarawan. / You get this because "
                 "your birthday is on your profile; you can remove it there any time.")
    return subject, body, html


def calendar_day_before_message(name, day_label, items, link):
    """Returns (subject, plain_text_body, html_body). The day before a calendar entry the person
    is on: `items` is [{title, when, where, url}]."""
    subject = (f"Tomorrow: {items[0]['title']}" if len(items) == 1 else f"Tomorrow: {len(items)} things on your calendar")

    def one(i):
        bits = [b for b in (i["when"], i.get("where")) if b]
        return f"  • {i['title']}" + (" — " + " · ".join(bits) if bits else "") + (f"\n    {i['url']}" if i.get("url") else "")
    body = (f"Hello {name or 'there'},\n\nTomorrow, {day_label}, you are on:\n\n" + "\n".join(one(i) for i in items)
            + f"\n\nYour calendar: {link}\n\nYou can turn these reminders off on your profile.\n")
    cells = "".join(f'<tr><td style="padding:5px 0; font-family:Arial,Helvetica,sans-serif; font-size:14px; color:{_INK};">'
                    f'<strong>{_e(i["title"])}</strong><br><span style="font-size:13px; color:{_SOFT};">'
                    f'{_e(" · ".join(b for b in (i["when"], i.get("where")) if b))}</span></td></tr>' for i in items)
    html = _email_html(
        greeting=f"Hi {name or 'there'},", heading="Coming up tomorrow",
        intro=f"Tomorrow, {_e(day_label)}, you are on:",
        extra_html=f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:8px 0;">{cells}</table>',
        cta_label="Open my calendar", link=link, footnote="You can turn these reminders off on your profile.")
    return subject, body, html


_TRAVEL_KIND = {"ca": "cash advance", "liquidation": "liquidation", "reimbursement": "reimbursement"}


def travel_filing_due_message(name, items, owed, link):
    """Returns (subject, plain_text_body, html_body). `items` is [{title, kind, when, url}] for open
    travel claims that are due soon or overdue; `owed` is [{title, url}] for submitted cash advances
    whose activity is over and still have no liquidation."""
    n = len(items) + len(owed)
    subject = ("Travel claim due: " + (items or owed)[0]["title"]) if n == 1 else f"{n} travel claims need your attention"
    lines = []
    if items:
        lines.append("Due soon or overdue:")
        for i in items:
            lines.append(f"  • {i['title']} — {_TRAVEL_KIND.get(i['kind'], i['kind'])}, {(i['when'] or '').lower() or 'open'}\n    {i['url']}")
    if owed:
        if lines:
            lines.append("")
        lines.append("Cash advances that still need a liquidation (the activity is over). Under DM 2026-0521 a late "
                     "liquidation gets a Notice to Liquidate and lower priority at FMS, and blocks any new cash advance:")
        for o in owed:
            lines.append(f"  • {o['title']}\n    {o['url']}")
    body = (f"Hello {name or 'there'},\n\nThese travel claims are waiting on you:\n\n" + "\n".join(lines)
            + f"\n\nAll your travel claims: {link}\n\nYou get this because you have a travel claim open in Office Connect.\n")
    def row(title, sub, url):
        return (f'<tr><td style="padding:5px 0; font-family:Arial,Helvetica,sans-serif; font-size:14px; color:{_INK};">'
                f'<a href="{_e(url)}" style="color:{_INK};"><strong>{_e(title)}</strong></a><br>'
                f'<span style="font-size:13px; color:{_SOFT};">{_e(sub)}</span></td></tr>')
    cells = "".join(row(i["title"], f"{_TRAVEL_KIND.get(i['kind'], i['kind']).capitalize()} · {i['when']}", i["url"])
                    for i in items)
    cells += "".join(row(o["title"], "Cash advance · liquidation still to file (late: Notice to Liquidate, lower FMS priority)",
                         o["url"]) for o in owed)
    html = _email_html(
        greeting=f"Hi {name or 'there'},", heading="Travel claims waiting on you",
        intro="These travel claims are waiting on you:",
        extra_html=f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:8px 0;">{cells}</table>',
        cta_label="Open my travel claims", link=link,
        footnote="You get this because you have a travel claim open in Office Connect.")
    return subject, body, html


def csm_rp_results_message(rp_name, topic, event_title, link):
    """Returns (subject, plain_text_body, html_body). Sent once to a resource
    person (speaker) with a login, after their own Type-3 CSM ratings for a
    session have concluded — the results view requires signing in, so this
    only goes to an RP with an admin_user account."""
    subject = f"Your CSM results are ready — {topic}"
    body = (f"Hello {rp_name or 'there'},\n\n"
            f"The Client Satisfaction Measurement results for your session "
            f"“{topic}” at “{event_title}” are ready to view.\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {rp_name or 'there'},",
        heading="Your CSM results are ready",
        intro=(f"The Client Satisfaction Measurement results for your session "
               f"&ldquo;{_e(topic)}&rdquo; at &ldquo;{_e(event_title)}&rdquo; are "
               f"ready to view."),
        cta_label="View your results",
        link=link,
    )
    return subject, body, html


def csm_activity_results_message(name, title, link):
    """Returns (subject, plain_text_body, html_body). Sent once to an
    activity's creator/section chief after its overall CSM/feedback picture
    has concluded — enough responses are in and the response window (or a
    grace period past the activity's end) has passed."""
    subject = f"CSM results are ready — {title}"
    body = (f"Hello {name or 'there'},\n\n"
            f"The Client Satisfaction Measurement results for “{title}” are "
            f"ready to view.\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="CSM results are ready",
        intro=(f"The Client Satisfaction Measurement results for "
               f"&ldquo;{_e(title)}&rdquo; are ready to view."),
        cta_label="View results",
        link=link,
    )
    return subject, body, html


def event_created_message(creator_name, title, event_date, link):
    subject = f"Event created — {title}"
    body = (f"Hello {creator_name or 'there'},\n\n"
            f"Your event “{title}” on {event_date} was created. "
            f"Manage it here:\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {creator_name or 'there'},",
        heading="Event created",
        intro=f"Your event &ldquo;{_e(title)}&rdquo; on {_e(event_date)} was created.",
        cta_label="Manage event",
        link=link,
    )
    return subject, body, html


def event_section_notify_message(chief_name, creator_name, title, event_date, link):
    subject = f"New event under your section — {title}"
    body = (f"Hello {chief_name or 'there'},\n\n"
            f"{creator_name} created a new event under your section: "
            f"“{title}” on {event_date}.\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {chief_name or 'there'},",
        heading="New event under your section",
        intro=(f"{_e(creator_name)} created a new event under your section: "
               f"&ldquo;{_e(title)}&rdquo; on {_e(event_date)}."),
        cta_label="View event",
        link=link,
    )
    return subject, body, html


def wellness_pending_message(approver_name, claimant_name, break_date, start_time, hours, link,
                              approve_link=None, deny_link=None):
    """`approve_link`/`deny_link` are optional one-click decide-by-email links
    (see auth.make_wellness_decide_token) that open a confirm page and require
    no login. When given, they're the only thing this email asks the approver
    to click — `link` (the approvals dashboard) is dropped entirely rather than
    shown as a second, redundant link. `link` is used as the sole call to
    action only when approve_link/deny_link aren't given."""
    subject = f"Wellness break needs your approval — {claimant_name}"
    intro = (f"{claimant_name} requested a {hours}-hour wellness break on "
             f"{break_date} at {start_time}. It's waiting on your decision.")
    if approve_link and deny_link:
        body = (f"Hello {approver_name or 'there'},\n\n{intro}\n\n"
                f"Approve:\n  {approve_link}\n\n"
                f"Deny:\n  {deny_link}\n\n"
                f"(These links expire in 14 days and ask you to confirm before "
                f"deciding anything.)\n")
        extra_html = (
            _button_html("Approve", approve_link, color=_GREEN)
            + _button_html("Deny", deny_link, color=_RED)
            + f'<p style="margin:0 0 4px; font-family:Arial,Helvetica,sans-serif; font-size:12px; '
              f'color:{_SOFT};">These links expire in 14 days and ask you to confirm before deciding anything.</p>'
        )
        html = _email_html(
            greeting=f"Hi {approver_name or 'there'},",
            heading="Wellness break needs your approval",
            intro=(f"{_e(claimant_name)} requested a {_e(hours)}-hour wellness break on "
                   f"{_e(break_date)} at {_e(start_time)}. It's waiting on your decision."),
            extra_html=extra_html,
        )
    else:
        body = f"Hello {approver_name or 'there'},\n\n{intro}\n\n  {link}\n"
        html = _email_html(
            greeting=f"Hi {approver_name or 'there'},",
            heading="Wellness break needs your approval",
            intro=(f"{_e(claimant_name)} requested a {_e(hours)}-hour wellness break on "
                   f"{_e(break_date)} at {_e(start_time)}. It's waiting on your decision."),
            cta_label="Review request",
            link=link,
        )
    return subject, body, html


def wellness_pending_reminder_message(approver_name, claimant_name, break_date, start_time,
                                      hours, link, approve_link=None, deny_link=None):
    """Returns (subject, plain_text_body, html_body). A follow-up to
    wellness_pending_message for a claim that's still undecided as its
    one-click decide link nears expiry — the links here are freshly minted
    (a new 14-day window), not the original ones. Like the original message,
    the dashboard link is dropped when approve_link/deny_link are given, so
    Approve and Deny are the only things to click."""
    subject = f"Reminder: wellness break still needs your approval — {claimant_name}"
    intro = (f"{claimant_name}'s {hours}-hour wellness break on {break_date} at "
             f"{start_time} is still waiting on your decision.")
    html_intro = (f"{_e(claimant_name)}'s {_e(hours)}-hour wellness break on "
                  f"{_e(break_date)} at {_e(start_time)} is still waiting on your decision.")
    if approve_link and deny_link:
        body = (f"Hello {approver_name or 'there'},\n\n{intro}\n\n"
                f"Approve:\n  {approve_link}\n\n"
                f"Deny:\n  {deny_link}\n")
        html = _email_html(
            greeting=f"Hi {approver_name or 'there'},",
            heading="Still waiting on your decision",
            intro=html_intro,
            extra_html=(_button_html("Approve", approve_link, color=_GREEN)
                        + _button_html("Deny", deny_link, color=_RED)),
        )
    else:
        body = f"Hello {approver_name or 'there'},\n\n{intro}\n\n  {link}\n"
        html = _email_html(
            greeting=f"Hi {approver_name or 'there'},",
            heading="Still waiting on your decision",
            intro=html_intro,
            cta_label="Review request",
            link=link,
        )
    return subject, body, html


def wellness_decided_message(claimant_name, action, break_date, note, link):
    subject = f"Your wellness break was {action} — {break_date}"
    note_line = f"\nNote: {note}\n" if note else ""
    body = (f"Hello {claimant_name or 'there'},\n\n"
            f"Your wellness break on {break_date} was {action}.\n{note_line}\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {claimant_name or 'there'},",
        heading=f"Your wellness break was {action}",
        intro=f"Your wellness break on {_e(break_date)} was {_e(action)}.",
        cta_label="View details",
        link=link,
        extra_html=_note_box_html("Note", note) if note else "",
    )
    return subject, body, html


def wellness_cancelled_message(approver_name, claimant_name, break_date, start_time,
                               hours, reason, link):
    """Returns (subject, plain_text_body, html_body). Sent to the approver when
    a claimant withdraws their own break — the pending decider if it hadn't
    been decided yet, or whoever approved it if it had (Spot Feedback #75:
    "how will I know if the approver was notified of my cancellation?")."""
    subject = f"Wellness break withdrawn — {claimant_name}"
    reason_line = f"\nReason given: {reason}\n" if reason else ""
    body = (f"Hello {approver_name or 'there'},\n\n"
            f"{claimant_name} withdrew their {hours}-hour wellness break on "
            f"{break_date} at {start_time}. No action is needed from you.\n"
            f"{reason_line}\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {approver_name or 'there'},",
        heading="Wellness break withdrawn",
        intro=(f"{_e(claimant_name)} withdrew their {_e(hours)}-hour wellness break on "
               f"{_e(break_date)} at {_e(start_time)}. No action is needed from you."),
        cta_label="View in the dashboard",
        link=link,
        extra_html=_note_box_html("Reason given", reason) if reason else "",
    )
    return subject, body, html


def work_arrangement_reopened_message(name, period_label, link, note=None):
    """Returns (subject, plain_text_body, html_body). Sent to staff who missed
    the period's own filing deadline, once an admin temporarily reopens it."""
    subject = f"Work arrangement filing reopened — {period_label}"
    note_line = f"\nNote from admin: {note}\n" if note else ""
    body = (f"Hello {name or 'there'},\n\n"
            f"You didn't file a work arrangement for {period_label} before its "
            f"deadline. An admin has temporarily reopened it, so you can still "
            f"file now.\n{note_line}\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Filing reopened",
        intro=(f"You didn't file a work arrangement for {_e(period_label)} before "
               f"its deadline. An admin has temporarily reopened it, so you can "
               f"still file now."),
        cta_label="File your work arrangement",
        link=link,
        extra_html=_note_box_html("Note from admin", note) if note else "",
    )
    return subject, body, html


def wellness_file_reminder_message(name, deadline_label, link):
    """Returns (subject, plain_text_body, html_body). A nudge, timed the day
    before the Mon-Fri window closes, for someone who hasn't used any of this
    week's wellness entitlement yet — unused hours don't carry over."""
    subject = "Reminder: file your wellness break this week"
    body = (f"Hello {name or 'there'},\n\n"
            f"You haven't used this week's wellness break entitlement yet. "
            f"Breaks can only be scheduled Monday through Friday, so any hours "
            f"left unused by {deadline_label} won't carry over.\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Your wellness break is still unused",
        intro=(f"You haven't used this week's wellness break entitlement yet. "
               f"Breaks can only be scheduled Monday through Friday, so any "
               f"hours left unused by {_e(deadline_label)} won't carry over."),
        cta_label="File a wellness break",
        link=link,
    )
    return subject, body, html


def work_arrangement_file_reminder_message(name, period_label, deadline_label, link):
    """Returns (subject, plain_text_body, html_body). A nudge, timed the day
    before a filing period's own Friday deadline, for someone with no work
    arrangement on file for it yet."""
    subject = f"Reminder: file your work arrangement — {period_label}"
    body = (f"Hello {name or 'there'},\n\n"
            f"You haven't filed a work arrangement for {period_label} yet. "
            f"The deadline is {deadline_label}.\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Work arrangement not yet filed",
        intro=(f"You haven't filed a work arrangement for {_e(period_label)} yet. "
               f"The deadline is {_e(deadline_label)}."),
        cta_label="File your work arrangement",
        link=link,
    )
    return subject, body, html


def whereabouts_week_message(name, week_label, days, link, birthdays=None, events=None, events_more=0):
    """Returns (subject, plain_text_body, html_body). The Monday "where will you
    be this week?" email. `days` is a list of (day_label, plotted_label) for
    Monday-Friday — already plotted from the person's filed work arrangement, so
    the email reads as a confirmation: change only what is different."""
    subject = f"Where will you be this week? {week_label}"
    lines = "\n".join(f"  {d}: {w}" for d, w in days)
    ev_text = ""
    if events:
        ev_text = ("On the calendar this week:\n" + "\n".join(f"  {d}  {t}" for d, t in events)
                   + (f"\n  …and {events_more} more" if events_more else ""))
    bday_text = ("🎂 Birthdays this week: " + ", ".join(f"{n} ({when})" for n, when in birthdays)) if birthdays else ""
    body = (f"Hello {name or 'there'},\n\n"
            f"Here is where we have you for {week_label}, from your work arrangement:\n\n"
            f"{lines}\n\n" + (f"{ev_text}\n\n" if ev_text else "") + (f"{bday_text}\n\n" if bday_text else "") +
            f"If anything is different (in the field, on leave, or in the office), "
            f"change it here — one tap, no login:\n\n  {link}\n")
    rows = "".join(
        f'<tr><td style="padding:6px 12px 6px 0; font-family:Arial,Helvetica,sans-serif; '
        f'font-size:14px; color:{_SOFT};">{_e(d)}</td>'
        f'<td style="padding:6px 0; font-family:Arial,Helvetica,sans-serif; font-size:14px; '
        f'font-weight:700; color:{_INK};">{_e(w)}</td></tr>' for d, w in days)
    table = (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
             f'style="margin:16px 0 4px;">{rows}</table>')
    if events:
        ev_rows = "".join(f'<tr><td style="padding:3px 12px 3px 0; font-family:Arial,Helvetica,sans-serif; font-size:13px; '
                          f'color:{_SOFT};">{_e(d)}</td><td style="padding:3px 0; font-family:Arial,Helvetica,sans-serif; '
                          f'font-size:14px; color:{_INK};">{_e(t)}</td></tr>' for d, t in events)
        more = (f'<tr><td></td><td style="font-size:13px; color:{_SOFT};">…and {events_more} more</td></tr>' if events_more else "")
        table += (f'<p style="margin:16px 0 4px; font-family:Arial,Helvetica,sans-serif; font-size:14px; font-weight:700; '
                  f'color:{_INK};">On the calendar this week</p><table role="presentation" cellpadding="0" cellspacing="0" '
                  f'border="0">{ev_rows}{more}</table>')
    if bday_text:
        table += (f'<p style="margin:14px 0 0; font-family:Arial,Helvetica,sans-serif; font-size:14px; '
                  f'color:{_INK};">{_e(bday_text)}</p>')
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading=f"Where will you be this week?",
        intro=(f"Here is where we have you for {_e(week_label)}, plotted from your work "
               f"arrangement. If anything is different, change it — Office, Field or Leave."),
        extra_html=table,
        cta_label="Confirm or change my week",
        link=link,
        footnote="No login needed. Colleagues see this on the Who's in page.",
    )
    return subject, body, html


def whereabouts_nudge_message(name, week_label, link):
    """Returns (subject, plain_text_body, html_body). The Tuesday nudge to
    someone who hasn't answered the Monday whereabouts email."""
    subject = f"Reminder: confirm where you'll be — {week_label}"
    body = (f"Hello {name or 'there'},\n\n"
            f"We haven't heard where you'll be for {week_label}. It takes one tap "
            f"(your work arrangement is already filled in):\n\n  {link}\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},",
        heading="Where will you be this week?",
        intro=(f"We haven't heard from you for {_e(week_label)} yet. Your week is already "
               f"plotted from your work arrangement — confirm it, or change a day to "
               f"Office, Field or Leave."),
        cta_label="Confirm or change my week",
        link=link,
        footnote="No login needed.",
    )
    return subject, body, html


def whereabouts_rollup_message(chief_name, week_label, missing, total, link, calendar_lines=None):
    """Returns (subject, plain_text_body, html_body). The chief's mid-week list
    of who in their area still hasn't reported where they'll be."""
    n = len(missing)
    subject = f"{n} still to report their week — {week_label}"
    body = (f"Hello {chief_name or 'there'},\n\n"
            f"{total - n} of {total} in your area have reported where they'll be for "
            f"{week_label}. Still undeclared ({n}):\n\n"
            + "\n".join(f"  - {m}" for m in missing)
            + (f"\n\nCalendar and report disagree ({len(calendar_lines)}):\n"
               + "\n".join(f"  - {m}" for m in calendar_lines) if calendar_lines else "")
            + f"\n\nSee who's in: {link}\n")
    html = _email_html(
        greeting=f"Hi {chief_name or 'there'},",
        heading="Whereabouts not yet reported",
        intro=(f"{total - n} of {total} in your area have reported where they'll be for "
               f"{_e(week_label)}. Still undeclared ({n}):"),
        extra_html=_list_html(missing) + (
            f'<p style="margin:16px 0 4px; font-family:Arial,Helvetica,sans-serif; font-size:14px; font-weight:700;">'
            f'Calendar and report disagree ({len(calendar_lines)})</p>' + _list_html(calendar_lines) if calendar_lines else ""),
        cta_label="See who's in",
        link=link,
    )
    return subject, body, html


def awa_pending_message(approver_name, requester_name, period_label, arrangement, link):
    subject = f"Work arrangement needs your approval — {requester_name}"
    body = (f"Hello {approver_name or 'there'},\n\n"
            f"{requester_name} filed a {arrangement} work arrangement for "
            f"{period_label}. It's waiting on your decision:\n\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {approver_name or 'there'},",
        heading="Work arrangement needs your approval",
        intro=(f"{_e(requester_name)} filed a {_e(arrangement)} work arrangement for "
               f"{_e(period_label)}. It's waiting on your decision."),
        cta_label="Review request",
        link=link,
    )
    return subject, body, html


def awa_decided_message(requester_name, action, period_label, note, link):
    subject = f"Your work arrangement was {action} — {period_label}"
    note_line = f"\nNote: {note}\n" if note else ""
    body = (f"Hello {requester_name or 'there'},\n\n"
            f"Your work arrangement for {period_label} was {action}.\n{note_line}\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {requester_name or 'there'},",
        heading=f"Your work arrangement was {action}",
        intro=f"Your work arrangement for {_e(period_label)} was {_e(action)}.",
        cta_label="View details",
        link=link,
        extra_html=_note_box_html("Note", note) if note else "",
    )
    return subject, body, html


def approvals_digest_message(approver_name, wellness_lines, awa_lines, wellness_link, awa_link):
    """Returns (subject, plain_text_body, html_body). A catch-all bundling
    EVERY wellness break and work arrangement still awaiting this approver's
    decision — in case an individual notification for one of them was missed
    or lost. `wellness_lines`/`awa_lines` are already-formatted one-line
    summaries, oldest-request-first; either may be empty (never both, or the
    caller shouldn't have sent this)."""
    subject = "Your pending approvals"
    txt_parts = []
    if wellness_lines:
        txt_parts.append("Wellness breaks awaiting your decision:\n"
                         + "\n".join(f"  - {l}" for l in wellness_lines))
    if awa_lines:
        txt_parts.append("Work arrangements awaiting your decision:\n"
                         + "\n".join(f"  - {l}" for l in awa_lines))
    body = (f"Hello {approver_name or 'there'},\n\n"
            f"You have requests still waiting on your decision.\n\n"
            + "\n\n".join(txt_parts) + "\n\n"
            + (f"Wellness approvals: {wellness_link}\n" if wellness_lines else "")
            + (f"Work arrangement approvals: {awa_link}\n" if awa_lines else ""))

    extra_html = ""
    if wellness_lines:
        extra_html += _section_label_html(
            f"Wellness breaks ({len(wellness_lines)})") + _list_html(wellness_lines)
    if awa_lines:
        extra_html += _section_label_html(
            f"Work arrangements ({len(awa_lines)})") + _list_html(awa_lines)
    if wellness_lines and awa_lines:
        extra_html += _button_html("Review work arrangement approvals", awa_link)
        cta_label, link = "Review wellness approvals", wellness_link
    elif wellness_lines:
        cta_label, link = "Review wellness approvals", wellness_link
    else:
        cta_label, link = "Review work arrangement approvals", awa_link

    html = _email_html(
        greeting=f"Hi {approver_name or 'there'},",
        heading="Your pending approvals",
        intro="You have requests still waiting on your decision.",
        cta_label=cta_label,
        link=link,
        extra_html=extra_html,
    )
    return subject, body, html


def feedback_update_message(submitter_name, status, reply, link):
    subject = f"Update on your Spot Feedback — {status}"
    reply_line = f"\n“{reply}”\n" if (reply or "").strip() else ""
    body = (f"Hello {submitter_name or 'there'},\n\n"
            f"There's an update on the feedback you sent. Status: {status}.\n"
            f"{reply_line}\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {submitter_name or 'there'},",
        heading="Update on your Spot Feedback",
        intro=f"There's an update on the feedback you sent. Status: {_e(status)}.",
        cta_label="View feedback",
        link=link,
        extra_html=_note_box_html("Their reply", reply) if (reply or "").strip() else "",
    )
    return subject, body, html


def _supply_email(name, subject, heading, intro, link, cta, *, note=None, rows=None, footnote=""):
    """Shared shape for the Supplies emails: plain text, plus the standard HTML shell."""
    lines = [f"Hello {name or 'there'},", "", intro]
    if rows:
        lines += [""] + [f"  • {r}" for r in rows]
    if note:
        lines += ["", f"{note[0]}: {note[1]}"]
    lines += ["", f"{cta}:", f"  {link}"]
    if footnote:
        lines += ["", footnote]
    extra = (_note_box_html(*note) if note else "") + (_list_html(rows) if rows else "")
    html = _email_html(greeting=f"Hi {name or 'there'},", heading=heading, intro=_e(intro),
                       cta_label=cta, link=link, footnote=footnote, extra_html=extra)
    return subject, "\n".join(lines) + "\n", html


def supply_request_pending_message(approver_name, requester_name, control_number, unit, purpose, link):
    """To a request approver: a supply request in their unit is waiting for a decision."""
    return _supply_email(
        approver_name, f"Supply request to decide: {control_number}", "Supply request to decide",
        f"{requester_name or 'A staff member'} ({unit}) submitted supply request {control_number} and it is waiting for your decision.",
        link, "Review the request", note=("Purpose", purpose),
        footnote="You get this because you are a supply request approver for this unit.")


_SUPPLY_DECISION = {"approved": "approved", "returned": "returned for correction", "rejected": "rejected"}


def supply_request_decided_message(name, control_number, decision, reason, link):
    """To the requester: their supply request was approved, returned for correction, or rejected."""
    verdict = _SUPPLY_DECISION.get(decision, decision)
    intro = f"Your supply request {control_number} was {verdict}."
    if decision == "approved":
        intro += " The custodian will tell you when the supplies are ready to collect."
    elif decision == "returned":
        intro += " Fix the points below, then submit it again."
    return _supply_email(
        name, f"Supply request {verdict}: {control_number}", f"Supply request {verdict}", intro, link,
        "Open the request", note=("Approver's note", reason) if reason else None)


def supply_replenishment_pending_message(approver_name, preparer_name, control_number, purpose, link):
    """To a replenishment approver: a custodian submitted a purchase request for decision."""
    return _supply_email(
        approver_name, f"Replenishment to decide: {control_number}", "Replenishment to decide",
        f"{preparer_name or 'A custodian'} submitted replenishment {control_number} and it is waiting for your decision.",
        link, "Review the replenishment", note=("Purpose", purpose),
        footnote="You get this because you are a replenishment approver.")


def supply_replenishment_decided_message(name, control_number, decision, reason, link):
    """To the custodian who prepared it: approved, returned for correction, or rejected."""
    verdict = _SUPPLY_DECISION.get(decision, decision)
    intro = f"Replenishment {control_number} was {verdict}."
    if decision == "approved":
        intro += " You can now record the order."
    elif decision == "returned":
        intro += " Fix the points below, then submit it again."
    return _supply_email(
        name, f"Replenishment {verdict}: {control_number}", f"Replenishment {verdict}", intro, link,
        "Open the replenishment", note=("Approver's note", reason) if reason else None)


def supply_issue_recorded_message(name, release_number, control_number, lines, link):
    """To the recipient: the custodian recorded a handover of supplies to them and they should confirm it."""
    return _supply_email(
        name, f"Supplies released to you: {release_number}", "Please confirm you received your supplies",
        f"The custodian recorded release {release_number} for your supply request {control_number}. "
        "Please confirm you received it, or report a problem.",
        link, "Confirm receipt", rows=lines,
        footnote="You get this because supplies were released to you in Office Connect.")


def supply_stock_ready_message(name, control_number, lines, link):
    """To the requester: stock is now set aside for an approved request (first time, or more after a delivery)."""
    return _supply_email(
        name, f"Supplies ready for your request {control_number}", "Your supplies are ready",
        f"Stock is now set aside for your approved supply request {control_number}. "
        "Please arrange to collect it with the custodian.",
        link, "Open the request", rows=lines,
        footnote="Any part still short will follow when more stock arrives.")


def supply_digest_message(name, week_label, digest, link):
    """Monday to each custodian: unresolved stock warnings and approved requests still to hand over."""
    parts = []
    if digest["to_issue"]:
        parts.append(f"{digest['to_issue']} approved request(s) ready to hand over")
    if digest["awaiting_stock"]:
        parts.append(f"{digest['awaiting_stock']} approved request(s) waiting for stock")
    rows = list(digest["warnings"])
    intro = ("This is your Supplies summary for the week of " + week_label + ". "
             + ("; ".join(parts).capitalize() + ". " if parts else "")
             + (f"{digest['warning_count']} item(s) have an open stock warning." if digest["warning_count"] else ""))
    subject, body, html = _supply_email(
        name, f"Supplies summary: week of {week_label}", "Supplies summary", intro.strip(), link, "Open Supplies",
        rows=rows, footnote="You get this on Mondays because you are a supply custodian and something needs your attention.")
    return subject, body, html


def travel_review_request_message(reviewer_name, traveller_name, ref, title, link, again=False):
    """To the chosen reviewer: a travel claim's papers are waiting for their check (spot feedback #174)."""
    subject = f"{'Travel papers ready to check again' if again else 'Travel papers to review'}: {ref}"
    intro = (f"{traveller_name or 'A traveller'} fixed the notes and asked you to check the papers again for {title} ({ref})."
             if again else f"{traveller_name or 'A traveller'} asked you to check the papers for {title} ({ref}) for completeness.")
    body = (f"Hello {reviewer_name or 'there'},\n\n{intro}\n\n"
            "Open the claim, check the generated and uploaded documents, then note what is missing or wrong, or approve.\n"
            f"  {link}\n")
    html = _email_html(
        greeting=f"Hi {reviewer_name or 'there'},",
        heading="Travel papers to review" if not again else "Travel papers to check again",
        intro=_e(intro),
        cta_label="Review the papers",
        link=link,
    )
    return subject, body, html


def travel_review_result_message(traveller_name, ref, title, approved, notes, link):
    """To the traveller: the reviewer approved the papers, or sent notes back (`notes` = [(document, kind, text)])."""
    subject = (f"Your travel papers were approved: {ref}" if approved else f"Your travel papers need changes: {ref}")
    if approved:
        intro = f"The reviewer checked the papers for {title} ({ref}) and found them complete. You can now mark the claim ready."
        lines = ""
    else:
        intro = f"The reviewer sent notes back on the papers for {title} ({ref}). Fix each one, then ask for the review again."
        lines = "".join(f"  - {doc + ': ' if doc else ''}[{kind}] {text}\n" for doc, kind, text in notes)
    body = f"Hello {traveller_name or 'there'},\n\n{intro}\n\n{lines}\n  {link}\n"
    extra = ""
    if notes and not approved:
        extra = "".join(_note_box_html((f"{doc} · " if doc else "") + kind.capitalize(), text) for doc, kind, text in notes)
    html = _email_html(
        greeting=f"Hi {traveller_name or 'there'},",
        heading="Your travel papers were approved" if approved else "Your travel papers need changes",
        intro=_e(intro),
        cta_label="Open the claim",
        link=link,
        extra_html=extra,
    )
    return subject, body, html


# ---- Conference room (docs/ROOM_RESERVATION_PLAN.md section 6) --------------

def _decide_buttons(approve_link, decline_link):
    if not (approve_link and decline_link):
        return "", ""
    text = (f"Approve:\n  {approve_link}\n\nDecline:\n  {decline_link}\n\n"
            "(These links expire in 14 days and ask you to confirm before deciding anything.)\n\n")
    html = (_button_html("Approve", approve_link) + _button_html("Decline", decline_link)
            + f'<p style="margin:0 0 4px; font-family:Arial,Helvetica,sans-serif; font-size:12px; '
              f'color:{_SOFT};">These links expire in 14 days and ask you to confirm before deciding anything.</p>')
    return text, html


def room_request_message(approver_name, who, when_line, title, details, link,
                         approve_link=None, decline_link=None):
    """To an Administrative Section member: a room request is waiting. `details` is a short
    extra line (attendees, meals, purpose) or ''."""
    subject = f"Conference room request: {title}, {when_line}"
    buttons, buttons_html = _decide_buttons(approve_link, decline_link)
    body = (f"Hello {approver_name or 'there'},\n\n{who} asked for the conference room: {title}\n"
            f"{when_line}\n{details + chr(10) if details else ''}\n{buttons}"
            f"Or review it in the Approvals page:\n  {link}\n")
    html = _email_html(
        greeting=f"Hi {approver_name or 'there'},", heading="A conference room request is waiting",
        intro=f"{_e(who)} asked for the conference room: <b>{_e(title)}</b>, {_e(when_line)}."
              + (f" {_e(details)}" if details else ""),
        cta_label="Review in Approvals", link=link, extra_html=buttons_html)
    return subject, body, html


_ROOM_DECIDED = {   # kind -> (subject verb, heading, lead sentence)
    "approved": ("approved", "Your conference room request was approved", "Your request is approved."),
    "declined": ("declined", "Your conference room request was declined", "Your request was declined."),
    "cancelled": ("cancelled", "Your conference room booking was cancelled", "Your booking was cancelled."),
    "encoded": ("booked for you", "The conference room was booked for you", "The Administrative Section booked the room for you."),
    "expired": ("expired", "Your conference room request expired", "Nobody decided this request before its date, so it has expired."),
    "received": ("received", "We received your conference room request", "Your request is in. The Administrative Section will decide, and we'll email you."),
}


def room_decided_message(name, kind, title, when_line, ref, note, link, suggestions=None):
    """To the requester (or a guest's email). `suggestions` = list of 'Thu 15 Oct · 9 AM – 11 AM'
    labels offered after a cancellation or decline."""
    verb, heading, lead = _ROOM_DECIDED.get(kind, _ROOM_DECIDED["approved"])
    subject = f"Conference room {verb}: {title}, {when_line}"
    note_line = f"\n{'Reason' if kind in ('declined', 'cancelled') else 'Note'}: {note}\n" if note else ""
    sug_text = ("\nNearest free times:\n" + "\n".join(f"  - {x}" for x in suggestions) + "\n") if suggestions else ""
    body = (f"Hello {name or 'there'},\n\n{lead}\n\n{title}\n{when_line}\nReference: {ref}\n"
            f"{note_line}{sug_text}\n{'Pick a new time or see the details' if suggestions else 'Details'}:\n  {link}\n")
    extra = (_note_box_html("Reason" if kind in ("declined", "cancelled") else "Note", note) if note else "")
    if suggestions:
        extra += _section_label_html("Nearest free times") + _list_html(suggestions)
    html = _email_html(
        greeting=f"Hi {name or 'there'},", heading=heading,
        intro=f"<b>{_e(title)}</b><br>{_e(when_line)}<br>Reference: {_e(ref)}",
        cta_label=("Pick a new time" if suggestions else
                   "Track or withdraw your request" if kind == "received" else "See the details"), link=link,
        footnote="Keep the reference handy if you need to call the Administrative Section.",
        extra_html=extra)
    return subject, body, html


def room_reminder_message(name, title, when_line, ref, link):
    subject = f"Reminder: conference room tomorrow, {when_line}"
    body = (f"Hello {name or 'there'},\n\nA reminder that you have the conference room tomorrow.\n\n"
            f"{title}\n{when_line}\nReference: {ref}\n\nChange of plan? Withdraw it so others can use the room:\n  {link}\n")
    html = _email_html(
        greeting=f"Hi {name or 'there'},", heading="You have the conference room tomorrow",
        intro=f"<b>{_e(title)}</b><br>{_e(when_line)}<br>Reference: {_e(ref)}",
        cta_label="See or withdraw", link=link,
        footnote="If your plans changed, please withdraw so others can use the room.")
    return subject, body, html


def room_alert_message(name, heading, line, link, approve_link=None, decline_link=None):
    """To the Admin Head (a request has waited too long) or the section (a short-notice withdrawal)."""
    subject = f"Conference room: {heading}"
    buttons, buttons_html = _decide_buttons(approve_link, decline_link)
    body = f"Hello {name or 'there'},\n\n{line}\n\n{buttons}Open the Approvals page:\n  {link}\n"
    html = _email_html(greeting=f"Hi {name or 'there'},", heading=heading, intro=_e(line),
                       cta_label="Open Approvals", link=link, extra_html=buttons_html)
    return subject, body, html


def room_digest_message(name, open_lines, tomorrow_lines, link):
    """The Administrative Section's summary: open requests (morning) or tomorrow's schedule (afternoon)."""
    if open_lines and not tomorrow_lines:
        n = len(open_lines)
        subject = f"Conference room: {n} request{'' if n == 1 else 's'} waiting"
    elif tomorrow_lines and not open_lines:
        subject = f"Conference room tomorrow: {len(tomorrow_lines)} booking{'' if len(tomorrow_lines) == 1 else 's'}"
    else:
        subject = "Conference room summary"
    parts, extra = [f"Hello {name or 'there'},\n"], ""
    if open_lines:
        parts.append("Waiting on a decision:\n" + "\n".join(f"  - {x}" for x in open_lines) + "\n")
        extra += _section_label_html("Waiting on a decision") + _list_html(open_lines)
    if tomorrow_lines:
        parts.append("Tomorrow's room schedule (setup and meals):\n" + "\n".join(f"  - {x}" for x in tomorrow_lines) + "\n")
        extra += _section_label_html("Tomorrow's room schedule") + _list_html(tomorrow_lines)
    body = "\n".join(parts) + f"\nOpen the Approvals page:\n  {link}\n"
    html = _email_html(greeting=f"Hi {name or 'there'},",
                       heading="Conference room: what needs you" if open_lines else "Conference room tomorrow",
                       intro="Here is where the room stands.", cta_label="Open Approvals", link=link, extra_html=extra)
    return subject, body, html


# ---- Admin email control center (docs/ADMIN_EMAIL_FEATURES_PLAN.md) --------
#
# The catalog of every gateable email feature, keyed the same as the
# `email_feature.<key>` app_setting rows storage.py reads/writes. This module
# stays DB-free by design (tests/test_mailer.py imports it standalone), so it
# only holds the catalog — never the setting itself. `group` is
# "transactional" (fires from a user action) or "scheduled" (one of
# send_reminders._ALL_JOBS, 1:1 with the "job_*" keys below).
#
# key -> (label, hint, group)
FEATURES = {
    "event_created": (
        "Event created",
        "The organizer gets a confirmation with the monitor link.",
        "transactional"),
    "event_section_notify": (
        "New event under your section",
        "The section chief is told when someone creates an event under them.",
        "transactional"),
    "registration_confirmed": (
        "Registration confirmed",
        "A registrant gets their personal link back to the activity.",
        "transactional"),
    "certificate_ready": (
        "Certificate ready",
        "Sent the moment a participant finishes an activity's feedback.",
        "transactional"),
    "raffle_winner": (
        "Raffle winner",
        "A winner who registered with an email is told they won.",
        "transactional"),
    "wellness_approval": (
        "Wellness approval needed",
        "The approver is told a wellness break is waiting on their decision.",
        "transactional"),
    "wellness_decided": (
        "Wellness decision result",
        "The claimant is told their wellness break was approved or denied.",
        "transactional"),
    "wellness_cancelled": (
        "Wellness break withdrawn",
        "The approver is told when a claimant withdraws their own request.",
        "transactional"),
    "room_new_request": (
        "Conference room request",
        "The Administrative Section is told a room request is waiting, with approve and decline links.",
        "transactional"),
    "room_decided": (
        "Conference room decision result",
        "The requester is told their room request was approved, declined, cancelled or expired, or that it was booked for them.",
        "transactional"),
    "room_reminder": (
        "Conference room day-before reminder",
        "The person with a booking is reminded the afternoon before.",
        "transactional"),
    "room_admin_alerts": (
        "Conference room alerts for the section",
        "The Admin Head is told a request has waited too long, and the section is told of a short-notice withdrawal.",
        "transactional"),
    "room_meal_alerts": (
        "Conference room meal alerts",
        "The Administrative Section is told a meal form is ready to order, was changed, or needs cancelling.",
        "transactional"),
    "room_digest": (
        "Conference room daily summary",
        "The Administrative Section gets the open requests each morning and tomorrow's room schedule each afternoon.",
        "transactional"),
    "awa_approval": (
        "Work arrangement approval needed",
        "The approver is told a work arrangement is waiting on their decision.",
        "transactional"),
    "awa_decided": (
        "Work arrangement decision result",
        "The requester is told their work arrangement was approved or denied.",
        "transactional"),
    "awa_reopened": (
        "Filing reopened",
        "Staff who missed a deadline are told an admin reopened it.",
        "transactional"),
    "supplies_request_pending": (
        "Supply request to decide",
        "A request approver is told a supply request from their unit was submitted and is waiting for a decision.",
        "transactional"),
    "supplies_request_decided": (
        "Supply request decision result",
        "The requester is told their supply request was approved, returned for correction, or rejected.",
        "transactional"),
    "supplies_replenishment_pending": (
        "Replenishment to decide",
        "A replenishment approver is told a custodian submitted a purchase request that needs a decision.",
        "transactional"),
    "supplies_replenishment_decided": (
        "Replenishment decision result",
        "The custodian who prepared a replenishment is told it was approved, returned for correction, or rejected.",
        "transactional"),
    "supplies_issue_recorded": (
        "Supplies released — confirm receipt",
        "The person supplies were handed to is asked to confirm they received them, or report a problem.",
        "transactional"),
    "supplies_stock_ready": (
        "Supplies ready for an approved request",
        "A requester is told stock is set aside for their approved request, including when a delivery fills a shortage.",
        "transactional"),
    "travel_review_request": (
        "Travel papers to review",
        "The chosen reviewer is told a traveller asked them to check a claim's papers (or asked again after fixing notes).",
        "transactional"),
    "travel_review_result": (
        "Travel papers review result",
        "The traveller is told the reviewer approved the papers or sent notes back.",
        "transactional"),
    "feedback_update": (
        "Spot Feedback update",
        "The submitter is told about a status change or reply.",
        "transactional"),
    "event_dates_changed": (
        "Activity re-dated",
        "A registrant is told when an organiser moves an activity they signed up for "
        "(the organiser chooses whether to notify).",
        "transactional"),
    "meeting_notice": (
        "Notice of meeting",
        "The people on a calendar item (and any extra addresses) get the meeting's date, place and agenda when "
        "someone presses Send notice of meeting.",
        "transactional"),
    "calendar_changes": (
        "Calendar — added / changed / cancelled",
        "A person on a calendar item gets one email (not one per edit) when it is added, changed "
        "or cancelled. Never the person who made the change.",
        "transactional"),
    "css_reminder": (
        "Monitor — remind unfinished registrants",
        "An organizer's one-click reminder, from Monitor, to every registrant "
        "who hasn't finished an activity's feedback.",
        "transactional"),
    "event_update": (
        "Activity — pinned update",
        "When an organizer posts a pinned update and ticks \"Also email registrants\", "
        "each registrant with an email on file gets the update and their own link back "
        "to the activity page.",
        "transactional"),
    "job_events": (
        "Day-before activity reminder",
        "Registrants, the organizer, and the section chief are reminded the "
        "day before an activity.",
        "scheduled"),
    "job_wellness_expiry": (
        "Wellness decide-link expiry reminder",
        "Re-notifies an approver whose one-click decide link is about to expire.",
        "scheduled"),
    "job_digest": (
        "Weekly pending-approvals digest",
        "A Monday bundle of everything still awaiting each approver's decision.",
        "scheduled"),
    "job_csm_rp": (
        "CSM results — resource person",
        "A resource person is emailed their own CSM results once concluded.",
        "scheduled"),
    "job_csm_activity": (
        "CSM results — activity",
        "An activity's organizer and chief get its overall CSM results.",
        "scheduled"),
    "job_wellness_file": (
        "Wellness filing nudge",
        "Nudges staff who haven't used this week's wellness entitlement yet.",
        "scheduled"),
    "job_awa_file": (
        "Work arrangement filing nudge",
        "Nudges staff with no work arrangement filed before the deadline.",
        "scheduled"),
    "job_calendar_css_nudge": (
        "Calendar — collect feedback nudge",
        "The day after a training that was only on the calendar, its creator is asked "
        "once whether to collect feedback for it.",
        "scheduled"),
    "job_birthday_greeting": (
        "Birthdays — greeting to the celebrant",
        "The celebrant gets a warm Tagalog and English greeting from BLHSD on their birthday (or the "
        "working day before, if it falls on a weekend or holiday). Never sent late. Goes to everyone "
        "with a birthday on file.",
        "scheduled"),
    "job_birthday_coordinators": (
        "Birthdays — day before, to coordinators",
        "Each celebration coordinator an admin ticked is told the day before who has a birthday "
        "(only birthdays shared with them). Nobody ticked, nothing is sent.",
        "scheduled"),
    "job_birthday_month": (
        "Birthdays — monthly list, to coordinators",
        "On the first working day of the month, each coordinator gets the month's celebrants "
        "(only birthdays shared with them).",
        "scheduled"),
    "job_calendar_day_before": (
        "Calendar — day-before reminder",
        "Each person on a calendar entry that starts tomorrow gets one reminder listing them. CSS "
        "activities are left to the existing activity reminder, so nobody is told twice.",
        "scheduled"),
    "job_work_updates": ("Shared work — discussion digests", "Optional daily or Monday digests chosen by each user; required workflow alerts stay separate.", "scheduled"),
    "job_documents": ("Documents — workflow notices", "Access-checked document workflow notices and deadline reminders.", "scheduled"),
    "job_intake_digest": ("Documents — daily Inbox digest", "Optional daily counts of Inbox emails due soon, for action and new, chosen by each records officer. Counts and a sign-in link only.", "scheduled"),
    "job_supplies_digest": (
        "Supplies — weekly custodian summary",
        "Each supply custodian gets one email on Mondays listing open stock warnings and approved requests still to "
        "hand over or waiting for stock. Nothing is sent when there is nothing to chase.",
        "scheduled"),
    "job_travel_filing_due": (
        "Travel claims — due soon or overdue",
        "Each person gets one email a day while a travel claim of theirs is due within the lead time "
        "(or overdue), or a cash advance still needs its liquidation. Nothing is sent when there is nothing due.",
        "scheduled"),
    "job_whereabouts_nudge": (
        "Weekly whereabouts — Tuesday nudge",
        "Nudges staff who haven't answered the Monday whereabouts email.",
        "scheduled"),
    "job_whereabouts_rollup": (
        "Weekly whereabouts — chief roll-up",
        "Each chief is told who in their area still hasn't reported their week.",
        "scheduled"),
    "job_whereabouts": (
        "Weekly whereabouts",
        "A Monday email to each staff member with their week plotted from their "
        "work arrangement, to confirm or change to Office, Field or Leave.",
        "scheduled"),
}

# Email sent by a deliberate, audited action in another module, with its own
# switch and receipts there. Not switchable here (and not paused by the global
# pause), but listed so the console shows every way this system sends mail, and
# its sends appear in the send log under the same key.
# key -> (label, why, where to change it)
EXTERNAL = {
    "document_dispatch": (
        "Official document dispatch",
        "A signed outgoing document is emailed to its recipients by an authorized officer. "
        "Controlled by Document sending, with its own release checks and receipts.",
        "/admin/documents/setup"),
}

# Attachment options: not emails of their own, but a part of one that an admin
# may want to leave off (a calendar app invite can clash with the person's own
# calendar). Stored as `email_option.<key>`, default on.
# key -> (label, hint)
OPTIONS = {
    "calendar_ics": (
        "Calendar changes — attach the calendar file",
        "Each calendar-change email carries an .ics file so the item lands in the person's own calendar app."),
    "room_ics": (
        "Conference room approval — attach the calendar file",
        "An approved room booking carries an .ics file so it lands in the requester's calendar app."),
}

# Account/recovery mail: never admin-disableable (see the admin email plan,
# D3) — turning any of these off could lock someone out of their own account
# recovery. Listed in the console anyway, greyed, so an admin who goes
# looking for the toggle learns why it isn't there instead of wondering if
# it's a bug. key -> (label, why)
ALWAYS_ON = {
    "invite": (
        "Account invite",
        "A new account cannot be set up without it."),
    "reset": (
        "Password reset",
        "Disabling it would lock people out of their account for good."),
    "recovery": (
        "Registration link re-send",
        "A participant's only way back into a lost registration."),
}


# ---- Preview samples (Phase 5) ----------------------------------------------
#
# One sample per key, each a zero-arg callable that calls the REAL composer
# above with representative sample data — a preview can never drift from what
# actually sends, because it IS what sends. Covers every FEATURES key plus
# every ALWAYS_ON key (tests/test_email_admin.py loops over both catalogs and
# asserts a sample exists for each one).

_SAMPLE_LINK = "https://example.invalid/sample"

_PREVIEWS = {
    "event_created": lambda: event_created_message(
        "Jane Dela Cruz", "Basic Life Support Training", "October 2, 2026", _SAMPLE_LINK),
    "event_section_notify": lambda: event_section_notify_message(
        "Maria Santos", "Jane Dela Cruz", "Basic Life Support Training",
        "October 2, 2026", _SAMPLE_LINK),
    "registration_confirmed": lambda: registration_confirmed_message(
        "Juan Reyes", _SAMPLE_LINK, "Basic Life Support Training",
        event_date="October 2, 2026", venue="DOH Conference Room"),
    "certificate_ready": lambda: certificate_ready_message(
        "Juan Reyes", _SAMPLE_LINK, "Basic Life Support Training"),
    "raffle_winner": lambda: raffle_winner_message(
        "Juan Reyes", "Basic Life Support Training", "a tumbler", _SAMPLE_LINK),
    "wellness_approval": lambda: wellness_pending_message(
        "Maria Santos", "Juan Reyes", "October 2, 2026", "10:00 AM", 2, _SAMPLE_LINK,
        approve_link=_SAMPLE_LINK, deny_link=_SAMPLE_LINK),
    "wellness_decided": lambda: wellness_decided_message(
        "Juan Reyes", "approved", "October 2, 2026", None, _SAMPLE_LINK),
    "wellness_cancelled": lambda: wellness_cancelled_message(
        "Maria Santos", "Juan Reyes", "October 2, 2026", "10:00 AM", 1,
        "urgent office matter", _SAMPLE_LINK),
    "room_new_request": lambda: room_request_message(
        "Maria Santos", "Juan Reyes (Section 1)", "Thu 15 Oct 2026, 9 AM – 11 AM", "Section planning",
        "12 attending · meals requested", _SAMPLE_LINK, approve_link=_SAMPLE_LINK, decline_link=_SAMPLE_LINK),
    "room_decided": lambda: room_decided_message(
        "Juan Reyes", "cancelled", "Section planning", "Thu 15 Oct 2026, 9 AM – 11 AM", "CR-2610-0042",
        "The Director needs the room", _SAMPLE_LINK,
        suggestions=["Fri 16 Oct · 9 AM – 11 AM", "Mon 19 Oct · 9 AM – 11 AM"]),
    "room_reminder": lambda: room_reminder_message(
        "Juan Reyes", "Section planning", "Thu 15 Oct 2026, 9 AM – 11 AM", "CR-2610-0042", _SAMPLE_LINK),
    "room_admin_alerts": lambda: room_alert_message(
        "Maria Santos", "a request has waited over a day",
        "Section planning (Thu 15 Oct 2026, 9 AM – 11 AM) from Juan Reyes is still waiting for a decision.",
        _SAMPLE_LINK, approve_link=_SAMPLE_LINK, decline_link=_SAMPLE_LINK),
    "room_meal_alerts": lambda: room_alert_message(
        "Maria Santos", "a meal form is ready to order",
        "Section planning, Thu 15 Oct 2026, 9 AM – 11 AM: 20 meal(s) for 20 pax.", _SAMPLE_LINK),
    "room_digest": lambda: room_digest_message(
        "Maria Santos", ["Thu 15 Oct, 9 AM – 11 AM: Section planning (Juan Reyes)"],
        [], _SAMPLE_LINK),
    "awa_approval": lambda: awa_pending_message(
        "Maria Santos", "Juan Reyes", "October 1-15, 2026", "work-from-home", _SAMPLE_LINK),
    "awa_decided": lambda: awa_decided_message(
        "Juan Reyes", "approved", "October 1-15, 2026", None, _SAMPLE_LINK),
    "awa_reopened": lambda: work_arrangement_reopened_message(
        "Juan Reyes", "October 1-15, 2026", _SAMPLE_LINK),
    "supplies_request_pending": lambda: supply_request_pending_message(
        "Maria Santos", "Juan Reyes", "SUP-2026-00012", "Planning Unit", "Bond paper for the section report", _SAMPLE_LINK),
    "supplies_request_decided": lambda: supply_request_decided_message(
        "Juan Reyes", "SUP-2026-00012", "returned", "Please reduce the quantity of folders.", _SAMPLE_LINK),
    "supplies_replenishment_pending": lambda: supply_replenishment_pending_message(
        "Maria Santos", "Gilbert Cruz", "REP-2026-00003", "Restock bond paper and folders", _SAMPLE_LINK),
    "supplies_replenishment_decided": lambda: supply_replenishment_decided_message(
        "Gilbert Cruz", "REP-2026-00003", "approved", "", _SAMPLE_LINK),
    "supplies_issue_recorded": lambda: supply_issue_recorded_message(
        "Juan Reyes", "ISS-2026-00007", "SUP-2026-00012", ["3 ream Bond paper A4", "2 box Folders"], _SAMPLE_LINK),
    "supplies_stock_ready": lambda: supply_stock_ready_message(
        "Juan Reyes", "SUP-2026-00012", ["3 of 5 ream Bond paper A4"], _SAMPLE_LINK),
    "travel_review_request": lambda: travel_review_request_message(
        "Gilbert", "Ana Reyes", "TF-2610-0007", "Regional Planning Workshop", _SAMPLE_LINK),
    "travel_review_result": lambda: travel_review_result_message(
        "Ana", "TF-2610-0007", "Regional Planning Workshop", False,
        [("Plane ticket / e-ticket", "missing", "The e-ticket is not attached."),
         ("Appendix A: Itinerary of Travel", "incorrect", "The second day shows the wrong venue.")], _SAMPLE_LINK),
    "feedback_update": lambda: feedback_update_message(
        "Juan Reyes", "resolved", "Thanks for flagging this — fixed.", _SAMPLE_LINK),
    "event_update": lambda: event_update_message(
        "Juan Reyes", _SAMPLE_LINK, "Basic Life Support Training",
        "The session has moved to Room 3B. Doors open at 8:30 AM."),
    "css_reminder": lambda: css_reminder_message(
        "Juan Reyes", _SAMPLE_LINK, "Basic Life Support Training",
        close_label="October 9, 2026, 5:00 PM"),
    "job_events": lambda: event_reminder_message(
        "Juan Reyes", "Basic Life Support Training", "October 2, 2026",
        "DOH Conference Room", _SAMPLE_LINK),
    "job_wellness_expiry": lambda: wellness_pending_reminder_message(
        "Maria Santos", "Juan Reyes", "October 2, 2026", "10:00 AM", 2, _SAMPLE_LINK,
        approve_link=_SAMPLE_LINK, deny_link=_SAMPLE_LINK),
    "job_digest": lambda: approvals_digest_message(
        "Maria Santos", ["Juan Reyes — 2h, October 2, 2026"],
        ["Juan Reyes — work-from-home, October 1-15, 2026"], _SAMPLE_LINK, _SAMPLE_LINK),
    "job_csm_rp": lambda: csm_rp_results_message(
        "Dr. Ana Lopez", "Infection Control 101", "Basic Life Support Training", _SAMPLE_LINK),
    "job_csm_activity": lambda: csm_activity_results_message(
        "Jane Dela Cruz", "Basic Life Support Training", _SAMPLE_LINK),
    "job_wellness_file": lambda: wellness_file_reminder_message(
        "Juan Reyes", "Friday", _SAMPLE_LINK),
    "job_awa_file": lambda: work_arrangement_file_reminder_message(
        "Juan Reyes", "October 1-15, 2026", "Friday", _SAMPLE_LINK),
    "meeting_notice": lambda: meeting_notice_message(
        "Juan", "Meeting with Central Luzon CHD", "Thursday, October 29, 2026, 09:00 to 11:00", "Conference room",
        "", "1. Opening\n2. Updates from the regions", ["Maria Santos, Central Luzon CHD"], "Rey Ventura", _SAMPLE_LINK),
    "calendar_changes": lambda: calendar_changes_message(
        "Juan Reyes",
        [{"kind": "added", "title": "Orientation for new staff", "when": "Tue, Oct 14 · 9:00–10:00",
          "where": "DOH Conference Room", "what": "", "url": _SAMPLE_LINK},
         {"kind": "changed", "title": "Section 2 meeting", "when": "Wed, Oct 15", "where": "",
          "what": "moved: start date, venue", "url": _SAMPLE_LINK}], _SAMPLE_LINK),
    "event_dates_changed": lambda: event_dates_changed_message(
        "Juan Reyes", "Basic Life Support Training", "October 2, 2026",
        "October 9, 2026", "DOH Conference Room", _SAMPLE_LINK),
    "job_birthday_greeting": lambda: birthday_greeting_message("Mae", 0, _SAMPLE_LINK),
    "job_birthday_coordinators": lambda: birthday_tomorrow_message(
        "Maria Santos", "Wednesday, October 14", [("Riza", "Section 1"), ("Tek", "Section 3")], _SAMPLE_LINK),
    "job_birthday_month": lambda: birthday_month_message(
        "Maria Santos", "October 2026", [("Wed 14", "Riza", "Section 1"), ("Sat 17", "Tek", "Section 3")], _SAMPLE_LINK),
    "job_calendar_day_before": lambda: calendar_day_before_message(
        "Juan Reyes", "Wednesday, October 14",
        [{"title": "Orientation for new staff", "when": "9:00–10:00", "where": "DOH Conference Room", "url": _SAMPLE_LINK}],
        _SAMPLE_LINK),
    "job_work_updates": lambda: work_digest_message(_SAMPLE_LINK),
    "job_documents": lambda: document_notice_message(_SAMPLE_LINK),
    "job_intake_digest": lambda: intake_digest_message(_SAMPLE_LINK, {"open": 14, "due": 3, "action": 5, "new": 6, "attention": 1}),
    "job_supplies_digest": lambda: supply_digest_message(
        "Gilbert Cruz", "October 26", {"warnings": ["PPR-A4 Bond paper A4: out of stock (0 ream available, 0 on hand)"],
                                       "warning_count": 1, "to_issue": 2, "awaiting_stock": 1}, _SAMPLE_LINK),
    "job_travel_filing_due": lambda: travel_filing_due_message(
        "Juan Reyes",
        [{"title": "Basic Life Support Training", "kind": "reimbursement", "when": "Due in 2 days", "url": _SAMPLE_LINK}],
        [{"title": "Regional Planning Workshop", "url": _SAMPLE_LINK}], _SAMPLE_LINK),
    "job_calendar_css_nudge": lambda: calendar_css_nudge_message(
        "Jane Dela Cruz", "Basic Life Support Training", "October 2, 2026", _SAMPLE_LINK),
    "job_whereabouts_nudge": lambda: whereabouts_nudge_message(
        "Juan Reyes", "October 5-9, 2026", _SAMPLE_LINK),
    "job_whereabouts_rollup": lambda: whereabouts_rollup_message(
        "Maria Santos", "October 5-9, 2026", ["Juan Reyes", "Ana Lopez"], 6, _SAMPLE_LINK),
    "job_whereabouts": lambda: whereabouts_week_message(
        "Juan Reyes", "October 5-9, 2026",
        [("Monday, October 5", "Office"), ("Tuesday, October 6", "Office"),
         ("Wednesday, October 7", "Work from home (AWA)"),
         ("Thursday, October 8", "Office"), ("Friday, October 9", "Office")],
        _SAMPLE_LINK),
    # Always-on (ALWAYS_ON keys, not FEATURES — never toggleable, but still
    # previewable so an admin can see what they're not allowed to turn off).
    "invite": lambda: invite_message("Juan Reyes", _SAMPLE_LINK, inviter="Maria Santos"),
    "reset": lambda: reset_message("Juan Reyes", _SAMPLE_LINK),
    "recovery": lambda: recovery_message(
        "Juan Reyes", _SAMPLE_LINK, "Basic Life Support Training"),
}


def sample_message(key):
    """(subject, plain_text_body, html_or_None) for `key`, built by calling
    the REAL composer with sample data — a preview or test-send can never
    drift from what actually sends, because it IS what sends. None for a key
    with no sample. `html` is None for a plain-text-only composer
    (`recovery_message` — see app.py's registration-link re-send, which calls
    mailer.send with no html= at all)."""
    fn = _PREVIEWS.get(key)
    if fn is None:
        return None
    result = fn()
    if len(result) == 3:
        return result
    subject, body = result
    return subject, body, None


def preview(key):
    """(subject, html) for `key` — see sample_message(). A plain-text-only
    composer's body is wrapped in a minimal HTML shell so every key still
    previews as a renderable page."""
    sample = sample_message(key)
    if sample is None:
        return None
    subject, body, html = sample
    if html is None:
        html = (f'<!DOCTYPE html><html><head><meta charset="utf-8"></head>'
                f'<body style="font-family:Arial,Helvetica,sans-serif; white-space:pre-wrap;">'
                f'{htmlmod.escape(body)}</body></html>')
    return subject, html


def work_digest_message(url):
    """Minimal discussion digest: content and authorization stay in the app."""
    return ('Your shared-work discussion digest',
            'You have unread discussion updates in Office Connect. '
            'Sign in to see the updates you currently have access to.\n\n' + url)


def intake_digest_message(link, counts):
    """Daily Inbox digest: counts only (no subjects, senders or deadlines) and a sign-in link."""
    from html import escape
    lines = [f"Due soon: {counts.get('due', 0)}", f"For action: {counts.get('action', 0)}",
             f"New in the last day: {counts.get('new', 0)}", f"Waiting in total: {counts.get('open', 0)}"]
    if counts.get('attention'):
        lines.append(f"Needs attention: {counts['attention']}")
    body = "Your Office Connect Inbox today:\n" + "\n".join(lines) + "\n\nSign in to review: " + link
    html = ('<p>Your Office Connect Inbox today:</p><ul>' + ''.join('<li>' + escape(x) + '</li>' for x in lines)
            + '</ul><a href="' + escape(link, quote=True) + '">Sign in to review</a>')
    return "Your Inbox digest", body, html


def document_notice_message(link):
    from html import escape
    return ("A document needs your attention", "Sign in to review your document queue: " + link,
            '<p>A document needs your attention.</p><a href="'+escape(link,quote=True)+'">Sign in to review</a>')

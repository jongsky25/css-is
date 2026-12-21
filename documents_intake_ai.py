"""Intake sorting, stage 5 (docs/DOCUMENT_INTAKE_AGENT_PLAN.md): AI for what the rules could not read.

Only emails the rules left without a type, an action or a suggested unit are sent. Both tiers use the
existing Gemini key (CSS_GEMINI_API_KEY; owner decision Dec 5). Simple work (a two-line summary, type,
action and unit from the opening of the email) is the quick reading (`intake_label`). Long emails and
unsure routing get the full reading (`intake_read`, Gemini only, its own daily cap), which also lists
the requests. Both features are off until an administrator turns them on at /admin/ai.

A third opt-in feature (`intake_attach`) reads the email body together with an attachment's OCR text
when a reviewer runs OCR on an email attachment; the OCR text is used once and never stored.

Every answer except the summary must quote the email word for word; a value whose quote is not in
the text, or that is not one of the allowed choices, is dropped. Results are suggestions: they fill
only an empty or "Unclassified" type, and a person still confirms everything.
"""
import json
import re
from datetime import date

import ai_core
import documents_intake_label as labelling
import documents_routing as routing
import tzutil as tz
from documents_storage import rows

SIMPLE_CHARS = 4000
FULL_CHARS = 30000
RETRY_HOURS = 24
TYPES = list(dict.fromkeys(t for t, _ in labelling.TYPES))
ACTIONS = [a for a, _ in labelling.ACTIONS]
SYSTEM = ('You read official emails received by a government health bureau and suggest how to file them. '
          'Use only the email text. For type, action and unit choose exactly one of the listed options or leave it empty. '
          'For each value, copy a short passage from the email word for word that supports it. '
          'Write the summary in plain English, at most two lines. Never invent names, numbers or dates.')


def _norm(text):
    return ' '.join(str(text or '').split()).casefold()


def _quoted(quote, source):
    quote = _norm(quote)
    return 8 <= len(quote) <= 400 and quote in _norm(source)


def schema(full):
    field = {'type': 'OBJECT', 'properties': {'value': {'type': 'STRING'}, 'quote': {'type': 'STRING'}},
             'required': ['value', 'quote']}
    props = {'summary': {'type': 'STRING'}, 'type': field, 'action': field, 'unit': field}
    if full:
        props['requests'] = {'type': 'ARRAY', 'items': {'type': 'OBJECT', 'properties': {
            'action': {'type': 'STRING'}, 'deadline': {'type': 'STRING'}, 'quote': {'type': 'STRING'}},
            'required': ['action', 'deadline', 'quote']}}
    return {'type': 'OBJECT', 'properties': props, 'required': list(props)}


def needs(labels, suggestion):
    """Missing a type or an action, or no confident unit (none, or a tie)."""
    unsure = (not suggestion or not suggestion.get('unit')
              or bool(suggestion.get('others') and suggestion['others'][0]['score'] == suggestion['score']))
    return not labels.get('type') or not labels.get('action') or unsure, unsure


def prompt(subject, body, units, full):
    text = body[:FULL_CHARS if full else SIMPLE_CHARS]
    ask = ('List each request the sender makes of the bureau (action, deadline as YYYY-MM-DD or empty, quote).\n'
           if full else '')
    return (f'Type options: {"; ".join(TYPES)}\nAction options: {"; ".join(ACTIONS)}\n'
            f'Unit options: {"; ".join(u["name"] for u in units)}\n{ask}\n'
            f'Subject: {subject}\n\nEmail text:\n{text}'), text


def validate(parsed, subject, text, units, full):
    """Keep only allowed values backed by a word-for-word quote from the subject or email text."""
    source = subject + '\n' + text
    out = {}
    summary = ' '.join(str((parsed or {}).get('summary') or '').split())[:300]
    if summary:
        out['summary'] = summary
    choices = {'type': {t.casefold(): t for t in TYPES}, 'action': {a.casefold(): a for a in ACTIONS},
               'unit': {u['name'].casefold(): u for u in units}}
    for key, allowed in choices.items():
        field = (parsed or {}).get(key) or {}
        value = allowed.get(str(field.get('value') or '').strip().casefold()) if isinstance(field, dict) else None
        if value and _quoted(field.get('quote'), source):
            quote = ' '.join(str(field['quote']).split())
            out[key] = ({'value': value['name'], 'unit_id': value['id']} if key == 'unit' else {'value': value})
            out[key]['quote'] = quote
    if full:
        found = []
        for r in ((parsed or {}).get('requests') or [])[:8]:
            if not isinstance(r, dict) or not _quoted(r.get('quote'), source):
                continue
            action = ' '.join(str(r.get('action') or '').split())[:200]
            deadline = str(r.get('deadline') or '').strip()
            try:
                deadline = date.fromisoformat(deadline).isoformat() if deadline else ''
            except ValueError:
                deadline = ''
            if action:
                found.append({'action': action, 'deadline': deadline, 'quote': ' '.join(str(r['quote']).split())})
        out['requests'] = found
    return out


def _store(conn, email, record):
    conn.execute('UPDATE document_intake_email SET ai_json=? WHERE id=?', (json.dumps(record), email['id']))
    if record['state'] == 'done' and record.get('type'):
        # Same rule as the label prefill: only an empty or default type, and only while nobody holds the review.
        for item in rows(conn, '''SELECT id,draft_json FROM document_intake WHERE email_id=? AND email_primary=1
                AND state IN ('waiting','attention') AND document_id IS NULL AND claimed_by IS NULL''', (email['id'],)):
            draft = json.loads(item['draft_json'] or '{}')
            if draft.get('type', '') in ('', 'Unclassified'):
                draft['type'] = record['type']['value']
                conn.execute('UPDATE document_intake SET draft_json=?,revision=revision+1 WHERE id=?', (json.dumps(draft), item['id']))
    conn.commit()


def _ask(conn, user, feature, subject, source, units, full, record):
    text_prompt, text = prompt(subject, source, units, full)
    try:
        result, interaction = ai_core.ask(conn, user, feature, text_prompt,
                                          system=SYSTEM, response_schema=schema(full), max_output_tokens=1200 if full else 600,
                                          timeout=20.0 if full else 10.0)
        record.update(validate(result.get('parsed'), subject, text, units, full), state='done', model=result.get('model', ''),
                      interaction_id=interaction)
    except ai_core.AIError as exc:
        record.update(state='failed', reason=type(exc).__name__)
    return record


def read(conn, email, user=None):
    """Ask AI about one email when the rules left gaps. Returns the stored result, or None if not needed."""
    labels = json.loads(email.get('labels_json') or '{}')
    body = email.get('body_text') or ''
    subject = email.get('subject') or ''
    suggestion = routing.suggest(conn, subject, body, (labels.get('type') or {}).get('value', ''))
    wanted, unsure = needs(labels, suggestion)
    if not wanted:
        return None
    full = (ai_core.ai_available(conn, 'intake_read') and ai_core.feature_enabled(conn, 'intake_read')
            and (len(body) > SIMPLE_CHARS or unsure))
    record = _ask(conn, user, 'intake_read' if full else 'intake_label', subject, body, routing.units(conn), full,
                  {'at': tz.now_iso(), 'tier': 'full' if full else 'quick'})
    _store(conn, email, record)
    return record


def attachment_available(conn):
    return (ai_core.mode_at_least(conn, 'router') and ai_core.ai_available(conn, 'intake_attach')
            and ai_core.feature_enabled(conn, 'intake_attach'))


def read_attachment(conn, email, item, text, user=None, force=False):
    """Read the email body with one attachment's OCR text (`intake_attach`), after a reviewer ran OCR on it.

    The OCR text is used for this one request and never stored; only the checked reading is kept,
    replacing an earlier reading. A repeat OCR of the same file content does not ask again unless forced.
    Returns the stored reading, or None when the feature is off or there is no text."""
    text = str(text or '').strip()
    if not text or not attachment_available(conn):
        return None
    previous = json.loads(email.get('ai_json') or '{}')
    if not force and previous.get('attachment_key') == item['content_key'] and previous.get('state') == 'done':
        return previous
    body = (email.get('body_text') or '')[:SIMPLE_CHARS]
    name = ' '.join(str(item.get('current_name') or 'attachment').split())[:200]
    source = (body + '\n\n' if body else '') + 'Attachment "' + name + '":\n' + text
    record = _ask(conn, user, 'intake_attach', email.get('subject') or '', source, routing.units(conn), True,
                  {'at': tz.now_iso(), 'tier': 'full', 'source': 'attachment', 'attachment': name,
                   'attachment_key': item['content_key']})
    _store(conn, email, record)
    return record


def available(conn):
    return ai_core.mode_at_least(conn, 'router') and (
        (ai_core.feature_enabled(conn, 'intake_label') and ai_core.ai_available(conn, 'intake_label'))
        or (ai_core.feature_enabled(conn, 'intake_read') and ai_core.ai_available(conn, 'intake_read')))


def pending(conn, limit=2):
    """Open first emails (not noise, not grouped) never read by AI, or whose last try failed a day ago."""
    retry = tz.now_iso()[:10]
    return rows(conn, '''SELECT e.* FROM document_intake_email e JOIN document_intake i ON i.id=e.primary_intake_id
        WHERE i.state IN ('waiting','attention') AND i.document_id IS NULL AND e.thread_head_id IS NULL
          AND (e.ai_json='' OR (json_extract(e.ai_json,'$.state')='failed' AND substr(json_extract(e.ai_json,'$.at'),1,10)<?
               AND COALESCE(json_extract(e.ai_json,'$.source'),'')<>'attachment'))
        ORDER BY e.id DESC LIMIT ?''', (retry, limit))


def run_pending(conn, limit=2):
    """Background step: a few emails per tick, so the daily budgets are spread over the day."""
    if not available(conn):
        return 0
    done = 0
    for email in pending(conn, limit):
        if read(conn, email) is None:
            conn.execute('UPDATE document_intake_email SET ai_json=? WHERE id=?',
                         (json.dumps({'at': tz.now_iso(), 'state': 'not_needed'}), email['id']))
            conn.commit()
        done += 1
    return done

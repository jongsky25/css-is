"""Intake sorting, stage 2 (docs/DOCUMENT_INTAKE_AGENT_PLAN.md): read and label emails by rules.

Suggestions only, no AI and no network calls. Each label keeps the text it came from and a
confidence level, so a reviewer can check it at a glance. Labels prefill only empty review
fields; registering still needs the reviewer's confirmation.
"""
import re
from datetime import date, datetime, timedelta

import documents_understanding as understanding

# Order matters: the first matching type wins. Subject wording is stronger evidence than the body.
TYPES = (
    ('Report', r'\bminutes of\b'),
    ('FOI request', r'\b(?:e-?)?foi\b|\bfreedom of information\b'),
    ('Invitation or notice of meeting', r'\binvit(?:ation|e|ing)\b|\bnotice of (?:the )?meeting\b|\bsave the date\b|'
     r'\brequest for attendance\b|\bcall for participants\b|\bannouncement of venue\b|\bresched(?:uling|uled)\b|'
     r'\b(?:meeting|orientation|workshop|webinar|forum|summit|consultation|conference|briefing|training)\s+(?:on|of|for|with)\b'),
    ('Order or circular', r'\b(?:administrative|department|personnel)\s+order\b|\b(?:department|memorandum)\s+circular\b|'
     r'\bdraft (?:administrative|department) order\b|\b(?:AO|DO|DC|DPO)\s*(?:no\.?\s*)?\d{4}-\d'),
    ('Request for inputs or comments', r'\brequest(?:ing)? for (?:\w+ )?(?:comments?|inputs?|review|feedback)\b|'
     r'\bfor (?:review,? )?(?:comments?|inputs?)\b|\bcomments? on the\b'),
    ('Advisory', r'\badvisory\b|\balert\b'),
    ('Memorandum', r'\bmemo(?:randum)?\b'),
    ('Report', r'\breport\b|\bminutes of\b'),
    ('Request', r'\brequest for\b|\bsubmission of\b|\bfollow[- ]?up\b'),
    ('For information', r'\bfyi\b|\bfor (?:your )?(?:information|reference)\b|\bdissemination of\b|\bannouncement\b'),
)

ACTIONS = (
    ('for comments', r'\b(?:request(?:ing)? for|provide|submit|send|share)\s+(?:\w+\s+){0,3}?(?:comments?|inputs?|feedback)\b|'
     r'\bfor (?:review,? )?(?:comments?|inputs?)\b'),
    ('for attendance', r'\b(?:attend(?:ance)?|participat(?:e|ion)|resource (?:person|speaker)|panel(?:ist)?|save the date|invit(?:ation|e))\b'),
    ('for action', r'\bfor (?:appropriate |immediate |your )?action\b|\b(?:please|kindly)\s+(?:\w+\s+){0,3}?'
     r'(?:submit|provide|send|prepare|accomplish|complete|confirm|nominate|designate|furnish)\b|\brequest(?:ed)? to (?:submit|provide)\b'),
    ('for information', r'\bfyi\b|\bfor (?:your )?(?:information|reference|guidance)\b|\bdissemination\b'),
)
# A type that already says what is needed, when the wording names no action.
TYPE_ACTION = {'FOI request': 'for action', 'Invitation or notice of meeting': 'for attendance',
               'Request for inputs or comments': 'for comments', 'Request': 'for action',
               'For information': 'for information'}

_NUMBERED = re.compile(
    r'\b(?:Department\s+Memorandum|Memorandum\s+Circular|Department\s+Circular|Department\s+Order|Administrative\s+Order|'
    r'Personnel\s+Order|Memorandum|Memo|Advisory|Circular|Order|DM|DC|DO|AO|DPO)\s*(?:No\.?|Number|#)?\s*'
    r'(\d{4}-\d{2,5}(?:-[A-Z0-9]{1,6})?)\b', re.I)
_FOI = re.compile(r'#\s?([A-Z]{2,8}-\d{6,})\b|\b(FOI-REQ-\d{4}-\d{3,})\b|\b(DOH-\d{9,})\b', re.I)
_DTRAK = re.compile(r'\bDTRAK\b[^\n\d]{0,30}(\d{6,})', re.I)
_URGENT = re.compile(r'\[\s*urgent\s*\]|\burgent\b|\bimmediate(?:ly)?\b|\brush\b', re.I)
_MONTH = understanding._MONTH
_NO_YEAR = re.compile(rf'(?:(?:on or before|not later than|no later than|by|until|deadline\s*:)\s+)'
                      rf'(?:(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,?\s+)?({_MONTH})\s+(\d{{1,2}})(?!\d|,?\s*\d{{4}})', re.I)
_EVENT = re.compile(rf'\b(?:on|scheduled (?:on|for)|will be (?:held|conducted) on)\s+(?:(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,?\s+)?'
                    rf'({understanding._DATE})', re.I)


def _snippet(text, start, end, pad=60):
    a, b = max(0, start - pad), min(len(text), end + pad)
    return ('…' if a else '') + ' '.join(text[a:b].split()) + ('…' if b < len(text) else '')


def _first(patterns, sources):
    """First (value, evidence, source) found, checking each source in order of strength."""
    for value, pattern in patterns:
        for name, text in sources:
            m = re.search(pattern, text, re.I)
            if m:
                return value, _snippet(text, m.start(), m.end()), name
    return None


def working_days_between(start, end):
    days, d = 0, start
    while d < end:
        d += timedelta(days=1)
        if d.weekday() < 5:
            days += 1
    return days


def _deadline(sources, received):
    found = []
    for name, text in sources:
        for page in [text[:20000]]:
            for marker in understanding._DUE.finditer(page):
                m = understanding._DATE_AT_START.match(page[marker.end():])
                if m:
                    value = understanding._explicit_date(m[1])
                    if value:
                        found.append((value, _snippet(page, marker.start(), marker.end() + m.end()), name, 'high'))
            for m in _NO_YEAR.finditer(page):
                month = understanding._MONTH_NUMBER.get(m[1].casefold().rstrip('.'))
                try:
                    value = date(received.year, month, int(m[2]))
                except (TypeError, ValueError):
                    continue
                if value < received - timedelta(days=60):
                    value = value.replace(year=value.year + 1)
                found.append((value.isoformat(), _snippet(page, m.start(), m.end()), name, 'medium'))
    future = sorted({f for f in found if f[0] >= received.isoformat()}, key=lambda f: f[0])
    return future[0] if future else None


def label(subject, body='', received_at=''):
    """Suggested labels for one email. Each is {value, evidence, source, confidence}."""
    subject, body = str(subject or ''), str(body or '')[:100000]
    try:
        received = datetime.fromisoformat(str(received_at).replace('Z', '+00:00')).date()
    except ValueError:
        received = date.today()
    sources = [('subject', subject), ('email body', body)]
    out = {}
    found = _first(TYPES, sources)
    if found:
        out['type'] = {'value': found[0], 'evidence': found[1], 'source': found[2],
                       'confidence': 'high' if found[2] == 'subject' else 'medium'}
    # Subject wording first, then what the type implies, then the opening of the body.
    found = _first(ACTIONS, [('subject', subject)])
    if found:
        out['action'] = {'value': found[0], 'evidence': found[1], 'source': found[2], 'confidence': 'high'}
    elif out.get('type', {}).get('value') in TYPE_ACTION:
        t = out['type']
        out['action'] = {'value': TYPE_ACTION[t['value']], 'evidence': t['evidence'], 'source': t['source'], 'confidence': 'medium'}
    else:
        found = _first(ACTIONS, [('email body', body[:3000])])
        if found:
            out['action'] = {'value': found[0], 'evidence': found[1], 'source': found[2], 'confidence': 'medium'}
    refs, seen = [], set()
    for name, text in sources:
        for pattern, kind in ((_FOI, 'FOI request'), (_DTRAK, 'DTRAK'), (_NUMBERED, None)):
            for m in pattern.finditer(text):
                if kind == 'FOI request':
                    value = next(g for g in m.groups() if g).upper()
                    value = value if value.startswith('FOI') else 'FOI ' + value
                else:
                    value = 'DTRAK ' + m[1] if kind == 'DTRAK' else ' '.join(m[0].split())
                if value.casefold() not in seen and len(refs) < 8:
                    seen.add(value.casefold())
                    refs.append({'value': value, 'evidence': _snippet(text, m.start(), m.end(), 40), 'source': name})
    if refs:
        out['references'] = {'value': '\n'.join(r['value'] for r in refs), 'items': refs, 'source': refs[0]['source'],
                             'evidence': refs[0]['evidence'], 'confidence': 'high'}
    due = _deadline(sources, received)
    if due:
        out['due_date'] = {'value': due[0], 'evidence': due[1], 'source': due[2], 'confidence': due[3]}
    if out.get('type', {}).get('value') == 'Invitation or notice of meeting':
        for name, text in sources:
            m = _EVENT.search(text[:20000])
            value = understanding._explicit_date(m[1]) if m else ''
            if value:
                out['event_date'] = {'value': value, 'evidence': _snippet(text, m.start(), m.end()), 'source': name, 'confidence': 'medium'}
                break
    m = _URGENT.search(subject)
    if m:
        out['priority'] = {'value': 'urgent', 'evidence': _snippet(subject, m.start(), m.end()), 'source': 'subject', 'confidence': 'high'}
    elif due and working_days_between(received, date.fromisoformat(due[0])) <= 3:
        out['priority'] = {'value': 'urgent', 'evidence': 'Deadline ' + due[0] + ' is within 3 working days of receipt.',
                           'source': due[2], 'confidence': 'medium'}
    return out


def prefill(draft, labels):
    """Fill only empty or default review fields; never overwrite what a person entered."""
    values = dict(draft)
    if labels.get('type') and values.get('type', '') in ('', 'Unclassified'):
        values['type'] = labels['type']['value']
    for key in ('due_date', 'references'):
        if labels.get(key) and not values.get(key):
            values[key] = labels[key]['value']
    if labels.get('priority') and not values.get('priority'):
        values['priority'] = labels['priority']['value']
    return values


def body_requests(body):
    """Request finder on the email text itself (same rules as for scanned documents)."""
    if not str(body or '').strip():
        return None
    result = understanding.suggest([str(body)], ['Email body'])
    return result if result['requests'] or result['focus'] or result['status'] != 'unclear' else None

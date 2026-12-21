"""Intake sorting, stage 6 (docs/DOCUMENT_INTAKE_AGENT_PLAN.md, items 16-17): learn and measure.

A monthly report compares what the intake suggested with what people kept:
1. Sorting out: emails each noise rule dismissed, and how many a person returned to the queue.
2. Labels: the rules' type, priority and deadline against the registered document.
3. AI: the AI's type and unit against the registered document.
4. Routing: the suggested lead unit against the unit the Director chose. The suggestion is
   recorded when the email is registered; earlier documents are scored with today's keywords.
5. Speed: hours from the email's arrival to its registration.
6. Queue at day end: open emails, recorded by the background worker each day.

Suggestions are read from what the intake already stores (labels_json, ai_json, routing_json);
final values are read from the document as it stands, so later corrections count.
"""
import json
from datetime import datetime
from statistics import median

import documents as d
import documents_permissions as p
import documents_routing as routing
import tzutil as tz
from documents_storage import rows

FIELDS = (('type', 'Type'), ('priority', 'Priority'), ('due_date', 'Deadline'))
OPEN_SQL = """SELECT COUNT(*) FROM document_intake i WHERE i.email_primary=1 AND i.state IN ('waiting','attention')
    AND i.document_id IS NULL AND NOT EXISTS(SELECT 1 FROM document_intake_email reply
        JOIN document_intake_email head ON head.id=reply.thread_head_id JOIN document_intake hi ON hi.id=head.primary_intake_id
        WHERE reply.id=i.email_id AND hi.state IN ('waiting','attention') AND hi.document_id IS NULL)"""


def viewer(conn, user):
    user = p.actor(conn, user)
    d.require(p.has_role(conn, user, 'records') or p.has_role(conn, user, 'workflow_admin'),
              'The learning report needs a records or workflow administrator grant.')
    return user


def month_of(value):
    value = str(value or '')[:7]
    try:
        year, mon = int(value[:4]), int(value[5:7])
    except ValueError:
        return tz.now_iso()[:7]
    return value if len(value) == 7 and value[4] == '-' and 2000 <= year <= 2100 and 1 <= mon <= 12 else tz.now_iso()[:7]


def months(conn):
    """Months with intake email, newest first (at most 24), always including this month."""
    found = [r[0] for r in conn.execute("SELECT DISTINCT substr(received_at,1,7) FROM document_intake_email ORDER BY 1 DESC LIMIT 24")]
    now = tz.now_iso()[:7]
    return sorted({now, *[m for m in found if m]}, reverse=True)[:24]


def record_queue(conn):
    """Keep today's open count; the last value written on a day is its day-end size. Writes only on change."""
    day, count = tz.now_iso()[:10], conn.execute(OPEN_SQL).fetchone()[0]
    row = conn.execute('SELECT open_count FROM document_intake_daily WHERE day=?', (day,)).fetchone()
    if row and row[0] == count:
        return count
    conn.execute('''INSERT INTO document_intake_daily(day,open_count,recorded_at) VALUES (?,?,?)
        ON CONFLICT(day) DO UPDATE SET open_count=excluded.open_count,recorded_at=excluded.recorded_at''',
                 (day, count, tz.now_iso()))
    conn.commit()
    return count


def remember_routing(conn, email_id, subject, body, doc_type):
    """Called inside the registration transaction: keep the routing suggestion as it stood."""
    s = routing.suggest(conn, subject or '', body or '', doc_type or '')
    record = {'at': tz.now_iso(), 'unit_id': None, 'keywords': []}
    if s and s.get('unit'):
        record.update(unit_id=s['unit']['id'], confidence=s.get('confidence', ''),
                      keywords=[m['keyword'] for m in s.get('matches', []) if m.get('keyword')][:10])
    conn.execute('UPDATE document_intake_email SET routing_json=? WHERE id=?', (json.dumps(record), email_id))


def _json(text):
    try:
        value = json.loads(text or '{}')
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def _same(field, suggested, final):
    suggested, final = str(suggested or '').strip(), str(final or '').strip()
    if field == 'priority':
        return (suggested == 'urgent') == (final == 'urgent')
    return suggested.casefold() == final.casefold()


def _tally():
    return {'suggested': 0, 'kept': 0, 'changed': 0, 'none': 0}


def _share(kept, total):
    return round(100 * kept / total) if total else None


def _hours(start, end):
    try:
        a = datetime.fromisoformat(str(start).replace('Z', '+00:00'))
        b = datetime.fromisoformat(str(end).replace('Z', '+00:00'))
    except ValueError:
        return None
    # Stored stamps are local wall-clock; an email time with an offset is converted to it first.
    a, b = (x.astimezone(tz.LOCAL_TZ).replace(tzinfo=None) if x.tzinfo else x for x in (a, b))
    return max(0.0, (b - a).total_seconds() / 3600)


def _percentile(values, share):
    values = sorted(values)
    return values[min(len(values) - 1, int(share * len(values)))] if values else None


def report(conn, month):
    month = month_of(month)
    units = {u['id']: u['name'] for u in routing.units(conn)}
    out = {'month': month}

    # 1. Sorting out.
    rules = {}
    events = rows(conn, """SELECT detail_json FROM document_event WHERE action='intake_auto_dismissed' AND substr(occurred_at,1,7)=?""", (month,))
    restored = {json.loads(r['detail_json']).get('intake_id') for r in rows(conn,
                "SELECT detail_json FROM document_event WHERE action='intake_restored'")}
    import documents_intake_sort as sorting
    labels = {key: label for key, label, *_ in sorting.NOISE_RULES}
    for e in events:
        detail = json.loads(e['detail_json'])
        t = rules.setdefault(detail.get('rule', ''), {'rule': labels.get(detail.get('rule', ''), detail.get('rule', '') or 'Unknown'),
                                                       'dismissed': 0, 'returned': 0})
        t['dismissed'] += 1
        t['returned'] += detail.get('intake_id') in restored
    noise = sorted(rules.values(), key=lambda t: (-t['returned'], -t['dismissed'], t['rule']))
    dismissed = sum(t['dismissed'] for t in noise)
    returned = sum(t['returned'] for t in noise)
    manual = conn.execute("""SELECT COUNT(*) FROM document_event ev JOIN document_intake i ON i.id=json_extract(ev.detail_json,'$.intake_id')
        WHERE ev.action='intake_dismiss' AND i.email_id IS NOT NULL AND i.email_primary=1 AND substr(ev.occurred_at,1,7)=?""", (month,)).fetchone()[0]
    out['noise'] = {'rules': noise, 'dismissed': dismissed, 'returned': returned, 'kept_share': _share(dismissed - returned, dismissed),
                    'manual': manual}

    # 2-4. Suggestions against registered documents (registered this month, from email).
    docs = rows(conn, """SELECT e.id AS email_id,e.subject,e.body_text,e.received_at,e.labels_json,e.ai_json,e.routing_json,
            doc.id AS document_id,doc.type,doc.priority,COALESCE(doc.original_due_date,doc.due_date) AS due,doc.unit_id,
            doc.created_at,doc.direction
        FROM document_intake_email e JOIN document doc ON doc.id=e.document_id
        WHERE substr(doc.created_at,1,7)=? AND doc.canonical_id IS NULL ORDER BY doc.id""", (month,))
    fields = {key: _tally() for key, _ in FIELDS}
    corrections = {}
    ai = {'type': _tally(), 'unit': _tally()}
    route = {**_tally(), 'pending': 0, 'estimated': 0}
    keyword_misses = {}
    hours = []
    compiled = None
    for doc in docs:
        final = {'type': doc['type'], 'priority': doc['priority'], 'due_date': doc['due']}
        lab = _json(doc['labels_json'])
        for key, _ in FIELDS:
            t = fields[key]
            value = (lab.get(key) or {}).get('value')
            if not value:
                t['none'] += 1
                continue
            t['suggested'] += 1
            if _same(key, value, final[key]):
                t['kept'] += 1
            else:
                t['changed'] += 1
                shown = final[key] if key != 'priority' else (final[key] or 'normal')
                pair = (key, str(value), str(shown or 'none'))
                corrections[pair] = corrections.get(pair, 0) + 1
        reading = _json(doc['ai_json'])
        if reading.get('state') == 'done':
            for key in ('type', 'unit'):
                t, value = ai[key], (reading.get(key) or {})
                if not value:
                    t['none'] += 1
                    continue
                if key == 'unit' and not doc['unit_id']:
                    continue
                t['suggested'] += 1
                kept = value.get('unit_id') == doc['unit_id'] if key == 'unit' else _same('type', value.get('value'), doc['type'])
                t['kept' if kept else 'changed'] += 1
        if doc['direction'] == 'IN':
            snap = _json(doc['routing_json'])
            if not snap:
                compiled = compiled or routing.compile_rules(conn)
                s = routing.suggest(conn, doc['subject'] or '', (doc['body_text'] or '')[:5000], doc['type'] or '', compiled=compiled)
                snap = {'unit_id': s['unit']['id'] if s and s.get('unit') else None,
                        'keywords': [m['keyword'] for m in (s or {}).get('matches', []) if m.get('keyword')], 'estimated': True}
            if not doc['unit_id']:
                route['pending'] += 1
            elif not snap.get('unit_id'):
                route['none'] += 1
            else:
                route['suggested'] += 1
                route['estimated'] += bool(snap.get('estimated'))
                if snap['unit_id'] == doc['unit_id']:
                    route['kept'] += 1
                else:
                    route['changed'] += 1
                    for k in snap.get('keywords') or []:
                        miss = keyword_misses.setdefault((k, snap['unit_id']), {'keyword': k, 'suggested': units.get(snap['unit_id'], '?'),
                                                                                'count': 0, 'chosen': {}})
                        miss['count'] += 1
                        chosen = units.get(doc['unit_id'], 'another unit')
                        miss['chosen'][chosen] = miss['chosen'].get(chosen, 0) + 1
        h = _hours(doc['received_at'], doc['created_at'])
        if h is not None:
            hours.append(h)
    label_names = dict(FIELDS)
    out['registered'] = len(docs)
    out['fields'] = [{'key': key, 'label': label_names[key], **t, 'share': _share(t['kept'], t['suggested'])} for key, t in fields.items()]
    out['corrections'] = [{'field': label_names[k], 'suggested': s, 'final': f, 'count': n}
                          for (k, s, f), n in sorted(corrections.items(), key=lambda item: (-item[1], item[0]))[:15]]
    out['ai'] = [{'label': label, **ai[key], 'share': _share(ai[key]['kept'], ai[key]['suggested'])}
                 for key, label in (('type', 'Type'), ('unit', 'Lead unit'))]
    out['routing'] = {**route, 'share': _share(route['kept'], route['suggested'])}
    out['keyword_misses'] = sorted(({**m, 'chosen': ', '.join(f'{name} ({n})' for name, n in sorted(m['chosen'].items(), key=lambda x: -x[1]))}
                                    for m in keyword_misses.values()), key=lambda m: (-m['count'], m['keyword']))[:15]
    out['speed'] = {'count': len(hours),
                    'median': round(median(hours), 1) if hours else None,
                    'p90': round(_percentile(hours, 0.9), 1) if hours else None,
                    'within_day': sum(h <= 24 for h in hours)}

    # 6. Queue at day end.
    days = rows(conn, 'SELECT day,open_count FROM document_intake_daily WHERE substr(day,1,7)=? ORDER BY day', (month,))
    counts = [r['open_count'] for r in days]
    out['queue'] = {'days': days, 'average': round(sum(counts) / len(counts)) if counts else None,
                    'highest': max(counts) if counts else None, 'last': counts[-1] if counts else None}
    return out

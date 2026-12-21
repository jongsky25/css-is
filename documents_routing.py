"""Intake sorting, stage 4 (docs/DOCUMENT_INTAKE_AGENT_PLAN.md): suggest where a document goes.

Rules only: keywords per directory unit, kept in the app and edited by workflow administrators on
the routing keywords page. Every change is a document event and can be undone. FOI requests go
first to the FOI focal person (an account chosen in the app), then to the unit whose topic matches.
A suggestion never routes anything by itself: the Director still sends the instruction.
"""
import json
import os
import re

import documents as d
import documents_permissions as p
import storage as st
import tzutil as tz
from documents_storage import event, rows, transaction

DRAFT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs', 'org', 'intake_routing_draft_2026.json')
# Draft unit names → directory paths of the interim structure (docs/org/blhsd_interim_structure_2026.json).
DRAFT_PATHS = {'Section 1': 'BLHSD/OD4/HSIDD/S1', 'Section 2': 'BLHSD/OD4/HSIDD/S2', 'Section 3': 'BLHSD/OD4/HSGPAD/S3',
               'Section 4': 'BLHSD/OD4/HSGPAD/S4', 'Section 5': 'BLHSD/OD4/LHSIID/S5', 'Section 6': 'BLHSD/OD4/LHSIID/S6',
               'Section 7': 'BLHSD/OD3/LHPFD/S7', 'Section 8': 'BLHSD/OD3/LHPFD/S8', 'Section 9': 'BLHSD/OD3/LHSSD/S9',
               'Section 10': 'BLHSD/OD3/LHSSD/S10', 'MSU': 'BLHSD/OD3/MSU', 'AU': 'BLHSD/ADMIN'}
FOI_WORDS = re.compile(r'\b(?:e-?)?foi\b|\bfreedom of information\b|\bFOI-REQ', re.I)
FOCAL_SETTING = 'documents.foi_focal_id'
SEEDED_SETTING = 'documents.routing_seeded'
UNIT_LEVELS = ('section', 'division', 'office')


def _pattern(keyword):
    """Whole words, case-insensitive; short all-capital acronyms (such as IPs, GAD, PCW) match their case."""
    flags = 0 if (len(keyword) <= 6 and ' ' not in keyword and sum(c.isupper() for c in keyword) >= 2) else re.I
    return re.compile(r'(?<![A-Za-z0-9])' + re.escape(keyword) + r'(?![A-Za-z0-9])', flags)


def _snippet(text, start, end, pad=50):
    a, b = max(0, start - pad), min(len(text), end + pad)
    return ('…' if a else '') + ' '.join(text[a:b].split()) + ('…' if b < len(text) else '')


def seed(conn):
    """Load the owner-reviewed draft once, for the units that exist in the directory."""
    if st.get_setting(conn, SEEDED_SETTING, '') == '1' or conn.in_transaction:
        return 0
    with open(DRAFT, encoding='utf-8') as f:
        draft = json.load(f)
    paths = {path: uid for uid, path in conn.execute('SELECT id,path FROM org_unit WHERE retired_at IS NULL')}
    targets = [(paths[DRAFT_PATHS[u['unit']]], u['keywords']) for u in draft['units'] if DRAFT_PATHS.get(u['unit']) in paths]
    if not targets:
        return 0
    count, now = 0, tz.now_iso()
    with transaction(conn):
        if st.get_setting(conn, SEEDED_SETTING, '') == '1':
            return 0
        for unit_id, words in targets:
            for word in words:
                conn.execute('INSERT INTO document_routing_keyword(unit_id,keyword,created_at) VALUES (?,?,?)', (unit_id, word, now))
                count += 1
        conn.execute("INSERT INTO app_setting(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (SEEDED_SETTING, '1'))
    return count


def keywords(conn):
    return rows(conn, '''SELECT k.id,k.unit_id,k.keyword,o.name AS unit_name,o.path FROM document_routing_keyword k
        JOIN org_unit o ON o.id=k.unit_id WHERE k.removed_at IS NULL AND o.retired_at IS NULL ORDER BY o.path,k.id''')


def units(conn):
    return rows(conn, "SELECT id,name,path,level FROM org_unit WHERE retired_at IS NULL AND level IN ('section','division','office') ORDER BY path")


def focal(conn):
    uid = st.get_setting(conn, FOCAL_SETTING, '')
    if not uid.isdigit():
        return None
    found = rows(conn, '''SELECT u.id,COALESCE(NULLIF(r.name,''),u.username) AS name FROM admin_user u
        LEFT JOIN resource_person r ON r.id=u.rp_id WHERE u.id=? AND u.active=1''', (int(uid),))
    return found[0] if found else None


def _lead(conn, unit_id):
    oic = conn.execute('SELECT admin_user_id FROM section_oic WHERE org_unit_id=?', (unit_id,)).fetchone()
    chiefs = st.org_unit_chiefs(conn, unit_id)
    uid = oic[0] if oic else (chiefs[0] if len(chiefs) == 1 else None)
    if not uid:
        return None
    found = rows(conn, '''SELECT u.id,COALESCE(NULLIF(r.name,''),u.username) AS name FROM admin_user u
        LEFT JOIN resource_person r ON r.id=u.rp_id WHERE u.id=? AND u.active=1''', (uid,))
    return found[0] if found else None


def compile_rules(conn):
    return [(k, _pattern(k['keyword'])) for k in keywords(conn)]


def suggest(conn, subject, body='', doc_type='', compiled=None):
    """Suggested unit (and lead) with the keywords that matched; None when nothing matched.

    A subject match counts 2, a body match 1, each keyword once. The unit with the highest score
    wins; on a tie the first in directory order is suggested and the others are listed."""
    seed(conn)
    compiled = compile_rules(conn) if compiled is None else compiled
    subject, body = str(subject or ''), str(body or '')[:20000]
    scores, matches = {}, {}
    for k, pattern in compiled:
        for source, text, weight in (('subject', subject, 2), ('email body', body, 1)):
            m = pattern.search(text)
            if m:
                scores[k['unit_id']] = scores.get(k['unit_id'], 0) + weight
                matches.setdefault(k['unit_id'], []).append(
                    {'keyword': k['keyword'], 'source': source, 'evidence': _snippet(text, m.start(), m.end())})
                break
    foi = doc_type == 'FOI request' or bool(FOI_WORDS.search(subject) or FOI_WORDS.search(body[:3000]))
    if not scores and not foi:
        return None
    order = {}
    for i, (k, _) in enumerate(compiled):
        order.setdefault(k['unit_id'], i)
    ranked = sorted(scores, key=lambda u: (-scores[u], order.get(u, 0)))
    out = {'unit': None, 'score': 0, 'matches': [], 'others': [], 'confidence': '', 'foi': foi,
           'focal': focal(conn) if foi else None, 'lead': None}
    if ranked:
        top = ranked[0]
        unit = rows(conn, 'SELECT id,name,path FROM org_unit WHERE id=?', (top,))[0]
        out.update(unit=unit, score=scores[top], matches=matches[top],
                   confidence='high' if any(m['source'] == 'subject' for m in matches[top]) or scores[top] >= 3 else 'medium',
                   others=[{'name': rows(conn, 'SELECT name FROM org_unit WHERE id=?', (u,))[0]['name'], 'score': scores[u]}
                           for u in ranked[1:3]],
                   lead=_lead(conn, top))
    return out


def for_document(conn, doc):
    """Suggestion for a registered document, from its subject, type and source email text."""
    found = conn.execute("SELECT body_text,ai_json FROM document_intake_email WHERE document_id=? LIMIT 1", (doc['id'],)).fetchone()
    out = suggest(conn, doc['subject'], found[0] if found else '', doc.get('type', ''))
    ai = json.loads(found[1]) if found and found[1] else {}
    unit = (ai.get('unit') or {}) if ai.get('state') == 'done' else {}
    if unit and st.unit_is_active(conn, unit.get('unit_id'), UNIT_LEVELS) and not (out and out['unit']):
        # Stage 5: the AI reading names a unit (with a quote) where the keywords found none.
        out = out or {'foi': False, 'focal': None, 'others': [], 'score': 0}
        out.update(unit=rows(conn, 'SELECT id,name,path FROM org_unit WHERE id=?', (unit['unit_id'],))[0], confidence='AI',
                   matches=[{'keyword': 'AI reading', 'source': 'email', 'evidence': unit.get('quote', ''), 'ai': True}],
                   lead=_lead(conn, unit['unit_id']))
    return out


# Routing keywords page (workflow administrators). Every change is an event that can be undone.
CHANGE_ACTIONS = ('routing_keyword_added', 'routing_keyword_removed', 'routing_keyword_moved', 'routing_focal_set')


def administrator(conn, user):
    user = p.actor(conn, user)
    d.require(p.has_role(conn, user, 'workflow_admin'), 'Routing keywords need workflow administrator access.')
    return user


def _unit(conn, unit_id):
    try:
        unit_id = int(unit_id)
    except (TypeError, ValueError):
        raise ValueError('Choose a unit.') from None
    if not st.unit_is_active(conn, unit_id, UNIT_LEVELS):
        raise ValueError('Choose an active section, division or office.')
    return unit_id


def _live_keyword(conn, keyword_id):
    found = rows(conn, 'SELECT * FROM document_routing_keyword WHERE id=?', (int(keyword_id),))
    if not found:
        raise ValueError('Keyword not found.')
    return found[0]


def add(conn, user, unit_id, keyword):
    user = administrator(conn, user); d.writable(conn)
    keyword = ' '.join(str(keyword or '').split())
    if not 2 <= len(keyword) <= 80:
        raise ValueError('Enter a keyword of 2 to 80 characters.')
    with transaction(conn):
        unit_id = _unit(conn, unit_id)
        if conn.execute('SELECT 1 FROM document_routing_keyword WHERE unit_id=? AND lower(keyword)=lower(?) AND removed_at IS NULL',
                        (unit_id, keyword)).fetchone():
            raise ValueError('That unit already has this keyword.')
        kid = conn.execute('INSERT INTO document_routing_keyword(unit_id,keyword,created_by,created_at) VALUES (?,?,?,?)',
                           (unit_id, keyword, user['id'], tz.now_iso())).lastrowid
        event(conn, None, user, 'routing_keyword_added', {'keyword_id': kid, 'keyword': keyword, 'unit_id': unit_id})
    return kid


def remove(conn, user, keyword_id):
    user = administrator(conn, user); d.writable(conn)
    with transaction(conn):
        k = _live_keyword(conn, keyword_id)
        if k['removed_at']:
            raise d.Conflict('This keyword was already removed.')
        conn.execute('UPDATE document_routing_keyword SET removed_at=? WHERE id=?', (tz.now_iso(), k['id']))
        event(conn, None, user, 'routing_keyword_removed', {'keyword_id': k['id'], 'keyword': k['keyword'], 'unit_id': k['unit_id']})


def move(conn, user, keyword_id, unit_id):
    user = administrator(conn, user); d.writable(conn)
    with transaction(conn):
        k = _live_keyword(conn, keyword_id)
        unit_id = _unit(conn, unit_id)
        if k['removed_at'] or k['unit_id'] == unit_id:
            raise d.Conflict('Nothing to move.')
        conn.execute('UPDATE document_routing_keyword SET unit_id=? WHERE id=?', (unit_id, k['id']))
        event(conn, None, user, 'routing_keyword_moved',
              {'keyword_id': k['id'], 'keyword': k['keyword'], 'from_unit_id': k['unit_id'], 'unit_id': unit_id})


def set_focal(conn, user, account_id):
    user = administrator(conn, user); d.writable(conn)
    account_id = str(account_id or '').strip()
    if account_id and not (account_id.isdigit() and conn.execute('SELECT 1 FROM admin_user WHERE id=? AND active=1', (int(account_id),)).fetchone()):
        raise ValueError('Choose an active account.')
    with transaction(conn):
        before = st.get_setting(conn, FOCAL_SETTING, '')
        if before == account_id:
            raise d.Conflict('The FOI focal person is unchanged.')
        conn.execute("INSERT INTO app_setting(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (FOCAL_SETTING, account_id))
        event(conn, None, user, 'routing_focal_set', {'from': before, 'to': account_id})


def changes(conn, limit=20):
    out = rows(conn, f'''SELECT e.id,e.action,e.detail_json,e.occurred_at,COALESCE(NULLIF(r.name,''),u.username) AS actor
        FROM document_event e LEFT JOIN admin_user u ON u.id=e.actor_id LEFT JOIN resource_person r ON r.id=u.rp_id
        WHERE e.document_id IS NULL AND e.action IN ({','.join('?' * (len(CHANGE_ACTIONS) + 1))})
        ORDER BY e.id DESC LIMIT ?''', (*CHANGE_ACTIONS, 'routing_change_undone', limit))
    undone = {json.loads(r['detail_json']).get('event_id') for r in out if r['action'] == 'routing_change_undone'}
    names = {r['id']: r['name'] for r in rows(conn, 'SELECT id,name FROM org_unit')}
    for r in out:
        r['detail'] = json.loads(r['detail_json'])
        r['undone'] = r['id'] in undone or bool(conn.execute(
            "SELECT 1 FROM document_event WHERE document_id IS NULL AND action='routing_change_undone' AND json_extract(detail_json,'$.event_id')=?",
            (r['id'],)).fetchone())
        r['unit'] = names.get(r['detail'].get('unit_id'), '')
        r['from_unit'] = names.get(r['detail'].get('from_unit_id'), '')
    return out


def undo(conn, user, event_id):
    """Reverse one change if nothing has changed that keyword or setting since."""
    user = administrator(conn, user); d.writable(conn)
    with transaction(conn):
        found = rows(conn, f"SELECT * FROM document_event WHERE id=? AND document_id IS NULL AND action IN ({','.join('?' * len(CHANGE_ACTIONS))})",
                     (int(event_id), *CHANGE_ACTIONS))
        if not found:
            raise ValueError('Change not found.')
        e = found[0]; detail = json.loads(e['detail_json'])
        if conn.execute("SELECT 1 FROM document_event WHERE document_id IS NULL AND action='routing_change_undone' AND json_extract(detail_json,'$.event_id')=?",
                        (e['id'],)).fetchone():
            raise d.Conflict('This change was already undone.')
        if e['action'] == 'routing_focal_set':
            if st.get_setting(conn, FOCAL_SETTING, '') != detail['to']:
                raise d.Conflict('The FOI focal person changed again since. Undo the later change first.')
            conn.execute('UPDATE app_setting SET value=? WHERE key=?', (detail['from'], FOCAL_SETTING))
        else:
            k = _live_keyword(conn, detail['keyword_id'])
            if e['action'] == 'routing_keyword_added':
                if k['removed_at'] or k['unit_id'] != detail['unit_id']:
                    raise d.Conflict('This keyword changed again since. Undo the later change first.')
                conn.execute('UPDATE document_routing_keyword SET removed_at=? WHERE id=?', (tz.now_iso(), k['id']))
            elif e['action'] == 'routing_keyword_removed':
                if not k['removed_at']:
                    raise d.Conflict('This keyword is already back.')
                conn.execute('UPDATE document_routing_keyword SET removed_at=NULL WHERE id=?', (k['id'],))
            else:
                if k['removed_at'] or k['unit_id'] != detail['unit_id']:
                    raise d.Conflict('This keyword changed again since. Undo the later change first.')
                if not st.unit_is_active(conn, detail['from_unit_id'], UNIT_LEVELS):
                    raise d.Conflict('The original unit is no longer active.')
                conn.execute('UPDATE document_routing_keyword SET unit_id=? WHERE id=?', (detail['from_unit_id'], k['id']))
        event(conn, None, user, 'routing_change_undone', {'event_id': e['id'], 'action': e['action']})


def usage(conn, limit=500):
    """How often each keyword matched recent intake email, and how often people chose another unit.

    Reads the latest `limit` emails that were not sorted out as noise. "Changed" counts registered
    documents whose suggested unit differs from the lead unit the Director chose."""
    compiled = compile_rules(conn)
    matched, suggested, changed = {}, {}, {}
    mail = rows(conn, '''SELECT e.subject,e.body_text,e.document_id,doc.unit_id AS chosen,doc.type FROM document_intake_email e
        JOIN document_intake i ON i.id=e.primary_intake_id LEFT JOIN document doc ON doc.id=e.document_id
        WHERE i.error NOT LIKE 'Sorted out:%' ORDER BY e.id DESC LIMIT ?''', (limit,))
    for m in mail:
        subject, body = m['subject'] or '', (m['body_text'] or '')[:5000]
        for k, pattern in compiled:
            if pattern.search(subject) or pattern.search(body):
                matched[k['id']] = matched.get(k['id'], 0) + 1
        if m['chosen']:
            s = suggest(conn, subject, body, m['type'] or '', compiled=compiled)
            if s and s['unit']:
                uid = s['unit']['id']
                suggested[uid] = suggested.get(uid, 0) + 1
                if uid != m['chosen']:
                    changed[uid] = changed.get(uid, 0) + 1
    return {'emails': len(mail), 'matched': matched, 'suggested': suggested, 'changed': changed}

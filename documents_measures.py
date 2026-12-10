"""Phase 5 measures for Documents (docs/DOCUMENTS_SIMPLIFICATION_PLAN.md).

Counts only what the module already records: registration events, Inbox arrival
times and Inbox states. Nothing here tracks a person; results are office totals.

* registrations by route: Inbox one tap, Inbox review, New document;
* time from arrival in the Inbox to its registration;
* Inbox items still waiting at the end of each day.

All timestamps are naive Asia/Manila strings (tzutil), so they compare as text.
"""
import json
from datetime import datetime, timedelta

# A reply kept under its first email is reviewed with it, not as its own Inbox item.
_OWN_ITEM = """i.email_primary=1 AND NOT EXISTS(SELECT 1 FROM document_intake_email m
    WHERE m.id=i.email_id AND m.thread_head_id IS NOT NULL AND m.thread_head_id<>m.id)"""


def _hours(start, end):
    try:
        return max(0.0, (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds() / 3600)
    except (TypeError, ValueError):
        return None


def _median(values):
    values = sorted(values)
    if not values:
        return None
    mid = len(values) // 2
    return values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2


def _p90(values):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(0.9 * (len(values) - 1))))] if values else None


def _inbox_registrations(conn, since=''):
    """(document_id, registered_at, one_tap, arrived_at) for each Inbox registration."""
    found = []
    for doc_id, at, detail in conn.execute(
            "SELECT document_id,occurred_at,detail_json FROM document_event WHERE action='intake_confirmed' AND occurred_at>=? ORDER BY id",
            (since,)):
        try:
            detail = json.loads(detail)
        except ValueError:
            continue
        ids = [int(i) for i in detail.get('intake_ids') or [] if str(i).isdigit()]
        if not ids:
            continue  # New document's guided registration writes the same action without Inbox items
        arrived = conn.execute('SELECT MIN(discovered_at) FROM document_intake WHERE id IN (%s)' % ','.join('?' * len(ids)), ids).fetchone()[0]
        found.append((doc_id, at, bool(detail.get('one_tap')), arrived))
    return found


def summary(conn, now, days=30, backlog_days=14):
    """Office totals for the last `days` days, and the end-of-day Inbox backlog."""
    since = (now - timedelta(days=days)).isoformat(timespec='seconds')
    inbox = _inbox_registrations(conn, since)
    from_inbox = {doc_id for doc_id, *_ in _inbox_registrations(conn)}
    manual = {'IN': 0, 'OUT': 0}
    for doc_id, direction in conn.execute(
            "SELECT e.document_id,d.direction FROM document_event e JOIN document d ON d.id=e.document_id "
            "WHERE e.action='registered' AND e.occurred_at>=?", (since,)):
        if doc_id not in from_inbox and direction in manual:
            manual[direction] += 1
    routes = []
    for key, label in (('one_tap', 'Inbox, one tap'), ('review', 'Inbox, full review')):
        hours = [h for _, at, one, arrived in inbox if one == (key == 'one_tap')
                 for h in [_hours(arrived, at)] if h is not None]
        routes.append({'key': key, 'label': label, 'count': len(hours),
                       'median_hours': _median(hours), 'p90_hours': _p90(hours),
                       'same_day': sum(1 for _, at, one, arrived in inbox
                                       if one == (key == 'one_tap') and arrived and at[:10] == arrived[:10])})
    return {'days': days, 'routes': routes, 'manual_in': manual['IN'], 'manual_out': manual['OUT'],
            'backlog': backlog(conn, now.date(), backlog_days)}


def backlog(conn, today, days=14):
    """Inbox items still waiting at the end of each of the last `days` days, oldest first.

    An item counts from its arrival until it is registered (its Inbox registration
    event) or dismissed (its last update). An item returned to the queue after a
    dismissal counts as waiting from its arrival, since the dismissal time is not kept."""
    items = conn.execute(f"""SELECT i.id,i.discovered_at,i.state,i.updated_at,
        (SELECT MIN(e.occurred_at) FROM document_event e WHERE e.document_id=i.document_id AND e.action='intake_confirmed')
        FROM document_intake i WHERE {_OWN_ITEM}""").fetchall()
    out = []
    for offset in range(days, 0, -1):
        day = today - timedelta(days=offset - 1)
        end = (day + timedelta(days=1)).isoformat() + 'T00:00:00'
        waiting = 0
        for _, arrived, state, updated, registered in items:
            if not arrived or arrived >= end:
                continue
            closed = registered if state == 'registered' else updated if state == 'dismissed' else None
            if state == 'registered' and not closed:
                closed = updated
            if closed is None or closed >= end:
                waiting += 1
        out.append({'day': day.isoformat(), 'waiting': waiting})
    return out

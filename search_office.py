"""Read-only metadata for Office search. Filter at the source before matching.

Each iterator returns only displayable fields, plus optional local keywords.
The adapter never sends those extra keywords or the source objects to the browser.
"""
from datetime import date, timedelta
from urllib.parse import quote, urlencode

import documents
import documents_actions
import documents_intake
import documents_permissions
import documents_registry
import meals
import rooms
import rooms_meals
import storage as st
import supplies
import supplies_permissions
import supplies_requests
import supplies_shop
import travel
import work
import work_tasks


def _join(*parts):
    return " · ".join(str(p) for p in parts if p)


def _hit(title, hint, url, ref="", extra=""):
    return title, hint, url, ref, extra


def source(key, section, provider, window):
    section_words = set(section.casefold().split())

    def run(conn, user, terms, ctx):
        words = [t.casefold() for t in terms]

        def matches():
            for title, hint, url, ref, extra in provider(conn, user, words, ctx):
                text = " ".join((title, hint, extra or "")).casefold()
                if all(word in text or word in section_words for word in words):
                    row = {"title": title, "hint": hint, "url": url, "kw": "", "section": section}
                    if ref:
                        row["reference"] = ref
                    yield row

        # My desk seeks in deadline order, with workflow guidance loaded per
        # batch. Catalog codes and titles are ranked directly in SQL.
        rank_terms = () if key in ("for_me", "catalog") else terms
        return window(matches(), rank_terms, ctx)

    return {"key": key, "section": section, "scopes": {"all"}, "run": run}


def inbox(conn, user, words, ctx):
    if not documents.enabled(conn) or not documents_intake.can_review(conn, user):
        return
    # Same primary-message, thread and restricted-document rules as the Inbox.
    sql = """SELECT i.id, i.original_name, e.subject, i.state
        FROM document_intake i LEFT JOIN document_intake_email e ON e.id=i.email_id
        LEFT JOIN document d ON d.id=i.document_id
        WHERE i.state IN ('waiting','attention') AND """ + documents_intake.QUEUE_VISIBLE + " ORDER BY i.id"
    for rid, name, subject, state in conn.execute(sql, {"viewer": user["id"]}):
        yield _hit(subject or name, _join(name if subject else "", state.title()),
                   f"/documents/intake/{rid}", extra="documents inbox")


def _due_label(due, today):
    day = date.fromisoformat(due)
    label = "Overdue" if day < today else "Due"
    if day == today:
        label = "Due today,"
    elif day == today + timedelta(days=1):
        label = "Due tomorrow,"
    year = f", {day.year}" if day.year != today.year else ""
    return f"{label} {day:%b} {day.day}{year}"


def for_me(conn, user, words, ctx):
    if not documents.enabled(conn):
        return
    rule = ctx.get("rule")
    for card in documents_actions.search_steps(conn, user, words, ctx["today"], dates=rule.dates if rule else None):
        due = _due_label(card["due"], ctx["today"]) if rule else ""
        hint = _join(due, card["number"], card["action"], card["state_label"], "" if rule else card["due"])
        # Leave exact number priority with the canonical registry result.
        yield _hit(card["subject"], hint, card["url"], extra="my desk for me")


def shared_work(conn, user, words, ctx):
    if not work.enabled(conn):
        return
    # The same source-document restrictions as the detail screen apply to
    # both case and task titles, including after a linked document changes.
    scope = documents_permissions.RegistryScope(conn, user)
    if ctx.get("rule"):
        yield from _work_deadlines(conn, scope, ctx["rule"], ctx["today"])
        return
    visible = scope.work_view_sql("wc")
    for case_id, task_id, title, state, due in conn.execute(f"""
        SELECT wc.id,t.id,t.title,t.status,t.due_date
        FROM work_task t JOIN work_case wc ON wc.id=t.case_id
        WHERE t.owner_id=:registry_actor AND {visible} ORDER BY t.id DESC""", scope.params):
        yield _hit(title, _join("Task", work_tasks.LABELS.get(state, state), due and "Due " + due),
                   f"/work/{case_id}#task-{task_id}", extra="my tasks assigned")
    for case_id, title, due in conn.execute(f"""
        SELECT wc.id,wc.title,wc.due_date FROM work_case wc
        WHERE {visible} ORDER BY wc.id DESC""", scope.params):
        yield _hit(title, _join("Work item", due and "Due " + due), f"/work/{case_id}")


def _work_deadlines(conn, scope, rule, today):
    # Rank owned tasks and lead targets together before the live result cap.
    # Until a lead is confirmed the creator is responsible for the work item.
    start, end = rule.dates
    params = {**scope.params, "start": start, "end": end, "include_cases": rule.subject != "tasks"}
    sql = f"""
        WITH active AS (
            SELECT wc.id,wc.title,wc.lead_id,wc.creator_id,wc.due_date
            FROM work_case wc WHERE wc.status='open' AND {scope.work_view_sql('wc')}
              AND NOT EXISTS (SELECT 1 FROM work_legacy_document l JOIN document d ON d.id=l.document_id
                  WHERE l.case_id=wc.id AND (d.status IN ('closed','cancelled') OR d.canonical_id IS NOT NULL))
        )
        SELECT wc.id AS cid,t.id AS tid,t.title,t.status,t.due_date AS due
        FROM work_task t JOIN active wc ON wc.id=t.case_id
        WHERE t.owner_id=:registry_actor AND t.status NOT IN ('done','cancelled')
          AND t.due_date BETWEEN :start AND :end
        UNION ALL
        SELECT id,NULL,title,NULL,due_date FROM active
        WHERE :include_cases AND COALESCE(lead_id,creator_id)=:registry_actor
          AND due_date BETWEEN :start AND :end
        ORDER BY due,cid DESC,tid DESC"""
    for cid, tid, title, state, due in conn.execute(sql, params):
        label = _due_label(due, today)
        if tid is None:
            yield _hit(title, _join(label, "Work item"), f"/work/{cid}")
        else:
            yield _hit(title, _join(label, "Task", work_tasks.LABELS.get(state, state)), f"/work/{cid}#task-{tid}")


def claims(conn, user, words, ctx):
    if not travel.enabled(conn):
        return
    rule = ctx.get("rule")
    sql = """SELECT ref_code,act_title,act_venue,act_start,kind,status,deadline_date
             FROM travel_filing WHERE user_id=? AND ref_code IS NOT NULL"""
    params = [user["id"]]
    if rule:
        # Use the filing deadline and active states from travel_notify.
        sql += """ AND status IN ('open','ready') AND deadline_date BETWEEN ? AND ?
                   ORDER BY deadline_date, id DESC"""
        params.extend(rule.dates)
    else:
        sql += " ORDER BY (status='withdrawn'), act_end DESC, id DESC"
    for ref, title, venue, start, kind, status, deadline in conn.execute(sql, params):
        due = _due_label(deadline, ctx["today"]) if rule else ""
        hint = _join(due, ref, travel.KIND_LABELS[kind], travel.STATUS_LABELS[status], venue, "" if rule else start)
        yield _hit(title or travel.KIND_LABELS[kind], hint, "/travel/f/" + quote(ref, safe=""),
                   ref, f"claim {kind} {status}")


def catalog(conn, user, words, ctx):
    if not supplies.enabled(conn):
        return
    try:
        supplies_requests.requester(conn, user)
    except supplies_requests.Denied:
        return
    for code, name, unit in conn.execute("""
        SELECT code,description,unit FROM supply_item WHERE active=1
        ORDER BY code=:q COLLATE NOCASE DESC, lower(description)=:q DESC,
            instr(lower(description),:q)=1 DESC, instr(lower(description),:q)>0 DESC,
            description COLLATE NOCASE,code""", {"q": " ".join(words)}):
        yield _hit(name, _join(code, unit), "/supplies/requests/new?" + urlencode({"q": code}),
                   code, supplies_shop.search_text(name, code))


def my_supplies(conn, user, words, ctx):
    if not supplies.enabled(conn):
        return
    for rid, number, status, needed, purpose in conn.execute("""
        SELECT id,control_number,approval_status,date_needed,purpose FROM supply_request
        WHERE requester_id=? ORDER BY id DESC""", (user["id"],)):
        yield _hit(number or f"Supply request #{rid}", _join(status.title(), needed),
                   f"/supplies/requests/{rid}", number, purpose)


def meal_orders(conn, user, words, ctx):
    # Project only the owner's order metadata and meal states, without
    # fetching special requests, delivery notes, guest details or addresses.
    sql = """
        SELECT r.id, r.ref_code, r.title, r.day, r.status, 0 AS linked,
            (SELECT group_concat(i.status) FROM meal_request_item i WHERE i.request_id=r.id)
        FROM meal_request r WHERE r.requester_user_id=:uid
        UNION ALL
        SELECT r.id, r.ref_code, r.title, r.day, r.status, 1,
            (SELECT group_concat(i.status) FROM room_meal_item i WHERE i.reservation_id=r.id AND i.wanted=1)
        FROM room_reservation r JOIN room_meal m ON m.reservation_id=r.id
        WHERE r.requester_user_id=:uid
        ORDER BY 4 DESC, 1 DESC, 6"""
    for rid, ref, title, day, state, linked, raw in conn.execute(sql, {"uid": user["id"]}):
        states = raw.split(",") if raw else []
        if linked:
            status = rooms_meals.overall({"items": [{"wanted": True, "status": s} for s in states]})
            label = rooms_meals.STATUS_LABEL.get(status, status.title())
            url = f"/rooms/meals/{rid}"
        else:
            label = ("Withdrawn" if state == "withdrawn" else
                     meals.STATUS_LABEL[states[0]] if len(set(states)) == 1 else "Mixed")
            url = f"/meals/{rid}"
        yield _hit(title, _join(ref, day, label), url, ref, "meal request")


def approvals(conn, user, words, ctx):
    # Use the inbox's actual chain checks. Never process or mark items read.
    for _, kind, rid, day, name in st.pending_approval_headers(conn, user):
        hint = (_join("Wellness break", day) if kind == "wellness" else
                _join("Work arrangement", st.work_arrangement_period_label(day)))
        yield _hit(name, hint, f"/approvals#{kind}-{rid}", extra="pending " + kind)
    if rooms.is_room_admin(conn, user):
        for rid, title, ref, day in conn.execute("""
                SELECT id,title,ref_code,day FROM room_reservation
                WHERE status='requested' ORDER BY day,id"""):
            yield _hit(title, _join("Conference room", ref, day), f"/approvals#room-{rid}", ref, "pending")
    if documents.enabled(conn):
        review = documents_registry.Selection(conn, user, "", "review")
        sql = review.read_ctes() + """
            SELECT d.id,d.number,d.subject FROM registry_selected r
            JOIN document d ON d.id=r.id ORDER BY r.sort_id DESC"""
        for rid, number, subject in conn.execute(sql, review.params):
            yield _hit(subject, _join("Document review", number), f"/documents/{rid}", number, "pending")
    if supplies.enabled(conn):
        # Only the submitted revision is visible to the current unit approver.
        sql = """SELECT q.id,q.control_number,v.requester_snapshot FROM supply_request q
            JOIN supply_request_revision v ON v.request_id=q.id AND v.revision=q.current_revision
            WHERE q.approval_status='submitted' AND q.requester_id<>? AND """ + supplies_permissions.request_scope_clause()
        for rid, number, name in conn.execute(sql + " ORDER BY q.id", (user["id"], user["id"])):
            yield _hit(number, _join("Supply request", name), f"/supplies/requests/{rid}", number, "pending")


def sources(window):
    return [
        source("inbox", "Document inbox", inbox, window),
        source("for_me", "For me", for_me, window),
        source("shared_work", "My work", shared_work, window),
        source("travel", "Travel claims", claims, window),
        source("catalog", "Supply catalog", catalog, window),
        source("supply_requests", "Supply requests", my_supplies, window),
        source("meals", "Meals", meal_orders, window),
        source("approvals", "Approvals", approvals, window),
    ]

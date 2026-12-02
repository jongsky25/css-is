"""Travel filing pages (T2): access, ownership, the new-filing guards, checklist saving, ready /
submit / withdraw, the calendar chip and the enable switch."""
from __future__ import annotations
import re
from datetime import timedelta
from urllib.parse import urlencode

import pytest

import office_calendar as oc
import storage as st
import travel
import tzutil as tz
from conftest import join_admin_section
from travel_requests import operation_id

FORM = {"Content-Type": "application/x-www-form-urlencoded"}


def post(client, path, **data):
    if path == '/travel/new' and 'operation_id' not in data:
        data['operation_id'] = operation_id(client)
    return client.post(path, content=urlencode(data), headers=FORM, follow_redirects=False)


@pytest.fixture()
def conn(app_mod):
    c = st.connect(app_mod.DB); st.init_db(c)
    yield c
    for t in ("travel_flag", "travel_item", "travel_filing"):
        c.execute(f"DELETE FROM {t}")
    c.execute("DELETE FROM calendar_entry WHERE title LIKE 'TRAVELTEST%'")
    st.set_setting(c, "travel.enabled", "1")
    c.commit(); c.close()


def uid(conn, username):
    return st.get_admin_user(conn, username)["id"]


def days(n):
    return (tz.today_local() + timedelta(days=n)).isoformat()


def blank(client, kind="liquidation", start=None, end=None, **over):
    f = {"kind": kind, "title": "TRAVELTEST Visit", "start": start or days(-10), "end": end or days(-8),
         "role": "secretariat", "advance_amount": "5000", "mc114_format": "none", "dpo_no": "2026-100"}
    f.update(over)
    return post(client, "/travel/new", **f)


def ref_of(resp):
    return re.search(r"/travel/f/(TF-\d{4}-\d+)", resp.headers["location"]).group(1)


# ---------------------------------------------------------------- access ---

def test_pages_need_a_login(client):
    for path in ("/travel", "/travel/new", "/travel/f/TF-2610-0001"):
        assert client.get(path, follow_redirects=False).status_code in (302, 303, 401)


def test_index_and_nav(viewer, conn):
    r = viewer.get("/travel")
    assert r.status_code == 200 and "Travel claims" in r.text
    assert "My travel claims" in viewer.get("/").text or "/travel" in viewer.get("/").text


def test_switch_off_shows_a_friendly_page(viewer, admin, conn):
    assert post(admin, "/admin/travel").status_code == 303                 # unchecked box = off
    r = viewer.get("/travel")
    assert r.status_code == 200 and "not switched on" in r.text
    assert "not switched on" in viewer.get("/travel/new").text
    assert blank(viewer).status_code == 200                               # the off page, nothing created
    assert conn.execute("SELECT COUNT(*) FROM travel_filing").fetchone()[0] == 0
    post(admin, "/admin/travel", enabled="1")
    assert "not switched on" not in viewer.get("/travel").text


def test_admin_switch_is_for_app_admins_only(viewer, manager):
    assert viewer.get("/admin/travel").status_code in (302, 303, 403)
    assert manager.get("/admin/travel").status_code in (302, 303, 403)


# ----------------------------------------------------------- new filings ---

def test_blank_liquidation_opens_a_filing_with_a_checklist(viewer, conn):
    r = blank(viewer)
    assert r.status_code == 303
    ref = ref_of(r)
    page = viewer.get(f"/travel/f/{ref}")
    assert page.status_code == 200
    for text in ("Liquidation", "Appendix B", "Post Travel Report", "Certificate of Appearance", "Deadline"):
        assert text in page.text
    f = travel.get_by_ref(conn, ref)
    assert f["status"] == "open" and f["advance_amount"] == 5000
    assert f["deadline_rule"] == "plotted" and f["user_id"] == uid(conn, "viewer@test.local")
    assert conn.execute("SELECT COUNT(*) FROM travel_item WHERE filing_id=?", (f["id"],)).fetchone()[0] >= 6
    assert conn.execute("SELECT COUNT(*) FROM audit_log WHERE action='travel_open'").fetchone()[0] >= 1


def test_the_filing_page_walks_through_the_claim_in_steps(viewer, conn):
    ref = ref_of(blank(viewer))
    html = viewer.get(f"/travel/f/{ref}").text
    pos = {k: html.index(k) for k in ('id="step-claim"', 'id="step-attach"', 'id="step-make"', 'id="step-fmis"')}
    assert list(pos.values()) == sorted(pos.values())                          # the four steps come in order
    where = lambda code: html.index(f'id="item-{code}"')                       # noqa: E731
    assert pos['id="step-attach"'] < where("dpo") < pos['id="step-make"']       # an external document is attached in step 2
    assert pos['id="step-make"'] < where("appendix_b") < pos['id="step-fmis"']  # a made form is in step 3
    assert pos['id="step-fmis"'] < where("fms_routing_slip")                    # an FMIS reminder is in step 4
    assert "Your claim" in html and "Make the forms" in html and "Enter these in FMIS" in html
    assert "0 of" in html                                                      # progress is counted per step
    assert html.count('id="item-dpo"') == 1                                    # each item appears once, not once per view


def test_cash_advance_needs_more_than_a_week(viewer, conn):
    r = blank(viewer, "ca", start=days(5), end=days(7))
    assert r.status_code == 400 and "more than a week" in r.text
    r = blank(viewer, "ca", start=days(7), end=days(9))
    assert r.status_code == 400
    r = blank(viewer, "ca", start=days(8), end=days(10))
    assert r.status_code == 303
    f = travel.get_by_ref(conn, ref_of(r))
    assert f["deadline_date"] is None and f["deadline_rule"] == "none"


def test_urgent_travel_allows_a_cash_advance_inside_the_week(viewer, conn):
    """DM 2026-0521 expedited window (owner decision 3): inside the week only as urgent travel, with a justification."""
    r = blank(viewer, "ca", start=days(3), end=days(4), urgent_travel="1")
    assert r.status_code == 303
    f = travel.get_by_ref(conn, ref_of(r))
    codes = {it["code"]: it for it in travel.view_items(conn, f)}
    assert codes["urgent_justification"]["requirement"] == "required"
    page = viewer.get(f"/travel/f/{f['ref_code']}").text
    assert "Urgent travel: hand in to FMS as soon as possible" in page
    r = blank(viewer, "ca", start=days(0), end=days(1), urgent_travel="1", title="TRAVELTEST Started")
    assert r.status_code == 400 and "before the activity starts" in r.text


def test_an_ordinary_cash_advance_has_no_urgent_justification(viewer, conn):
    f = travel.get_by_ref(conn, ref_of(blank(viewer, "ca", start=days(20), end=days(21))))
    assert "urgent_justification" not in {it["code"] for it in travel.view_items(conn, f)}


def test_liquidation_needs_a_cash_advance_or_an_amount(viewer, conn):
    r = blank(viewer, advance_amount="")
    assert r.status_code == 400 and "cash advance" in r.text


def test_role_and_dates_are_required(viewer, conn):
    assert blank(viewer, role="").status_code == 400
    assert blank(viewer, start=days(-5), end=days(-9)).status_code == 400
    assert blank(viewer, title="").status_code == 400


def test_unrelated_answers_are_dropped_and_unticked_boxes_count(viewer, conn):
    ref = ref_of(blank(viewer, flew="1", refund="1", official_gasoline="1"))
    ans = travel.answers_of(travel.get_by_ref(conn, ref))
    assert ans["flew"] == 1 and ans["refund"] == 1 and "official_gasoline" not in ans
    assert ans["cert_of_appearance_available"] == 0                       # unticked = not available
    page = viewer.get(f"/travel/f/{ref}").text
    assert 'id="item-plane_ticket"' in page and 'id="item-bto_report"' in page and 'id="item-cert_appearance"' not in page


def test_every_filing_needs_a_dpo_number(viewer, conn):
    """Spot Feedback #116/#118: the DPO number is required for cash advances, liquidations and reimbursements alike."""
    for kind, start, end in (("liquidation", days(-10), days(-8)), ("reimbursement", days(-10), days(-8)),
                             ("ca", days(10), days(12))):
        r = blank(viewer, kind, start=start, end=end, dpo_no="  ")
        assert r.status_code == 400 and "DPO" in r.text, kind
    assert blank(viewer, dpo_no="2026-555").status_code == 303


def test_the_dpo_number_cannot_be_cleared_later(viewer, conn):
    ref = ref_of(blank(viewer, dpo_no="2026-556"))
    filing = travel.get_by_ref(conn, ref)
    with pytest.raises(travel.TravelError):
        travel.update_answers(conn, filing, {}, role="secretariat", dpo_no=" ")
    assert travel.get_by_ref(conn, ref)["dpo_no"] == "2026-556"
    assert travel.update_answers(conn, filing, {}, role="secretariat", dpo_no="2026-557")["dpo_no"] == "2026-557"


def test_the_form_marks_the_dpo_number_required_and_explains_lodging(viewer, conn):
    page = viewer.get("/travel/new").text
    assert 'name="dpo_no" maxlength="60" value="" required' in page and "(optional)</span></label><input id=\"dpo_no\"" not in page
    assert "Lodging is the room cost of your trip" in page


def test_same_origin_check(viewer, conn):
    f = {"kind": "liquidation", "title": "TRAVELTEST X", "start": days(-10), "end": days(-8), "role": "secretariat",
         "advance_amount": "100", "dpo_no": "2026-100"}
    f['operation_id'] = operation_id(viewer)
    bad = viewer.post("/travel/new", content=urlencode(f), headers={**FORM, "Origin": "https://evil.example"},
                      follow_redirects=False)
    assert bad.status_code == 403
    bad = viewer.post("/travel/new", content=urlencode(f), headers={**FORM, "Referer": "https://evil.example/x"},
                      follow_redirects=False)
    assert bad.status_code == 403
    ok = viewer.post("/travel/new", content=urlencode(f), headers={**FORM, "Origin": "http://testserver"},
                     follow_redirects=False)
    assert ok.status_code == 303


def test_unliquidated_cash_advance_warns_before_a_new_one(viewer, conn):
    u = uid(conn, "viewer@test.local")
    old = travel.create_filing(conn, {"id": u, "username": "viewer@test.local"}, kind="ca",
                               source={"source_kind": "blank", "title": "TRAVELTEST Old", "start": days(-20),
                                       "end": days(-18), "venue": ""},
                               answers={}, role="secretariat", dpo_no="2026-100",
                               today=tz.today_local() - timedelta(days=40))
    conn.execute("UPDATE travel_filing SET status='submitted' WHERE id=?", (old["id"],)); conn.commit()
    r = blank(viewer, "ca", start=days(20), end=days(22))
    assert r.status_code == 200 and "not been liquidated" in r.text and 'name="ack"' in r.text
    assert conn.execute("SELECT COUNT(*) FROM travel_filing WHERE kind='ca'").fetchone()[0] == 1
    assert blank(viewer, "ca", start=days(20), end=days(22), ack="1").status_code == 303
    assert "no liquidation yet" in viewer.get("/travel").text


def test_liquidating_a_platform_cash_advance_links_it(viewer, conn):
    u = {"id": uid(conn, "viewer@test.local"), "username": "viewer@test.local"}
    ca = travel.create_filing(conn, u, kind="ca", source={"source_kind": "blank", "title": "TRAVELTEST CA",
                              "start": days(10), "end": days(12), "venue": ""}, answers={}, role="participant", dpo_no="2026-100",
                              advance_amount="2500", today=tz.today_local())
    r = blank(viewer, advance_amount="", ca=str(ca["id"]))
    assert r.status_code == 400 and "Mark that cash advance as submitted" in r.text
    conn.execute("UPDATE travel_filing SET status='submitted' WHERE id=?", (ca["id"],)); conn.commit()
    r = blank(viewer, advance_amount="", ca=str(ca["id"]))
    assert r.status_code == 303
    lq = travel.get_by_ref(conn, ref_of(r))
    assert lq["ca_filing_id"] == ca["id"] and lq["advance_amount"] == 2500
    # the cash advance cannot be withdrawn while a liquidation uses it, and it cannot be liquidated twice
    assert travel.liquidations_of(conn, ca["id"])
    with pytest.raises(travel.TravelError):
        travel.withdraw(conn, travel.get_filing(conn, ca["id"]))


# ------------------------------------------------------------- ownership ---

def test_a_stranger_cannot_see_or_change_a_filing(viewer, encoder, conn):
    ref = ref_of(blank(viewer))
    assert encoder.get(f"/travel/f/{ref}").status_code == 404
    assert encoder.get(f"/travel/f/{ref}/ready").status_code == 404
    for path, data in ((f"/travel/f/{ref}/item/dpo", {"drive_url": "https://drive.google.com/file/d/abc/view"}),
                       (f"/travel/f/{ref}/answers", {"role": "participant"}),
                       (f"/travel/f/{ref}/ready", {}), (f"/travel/f/{ref}/withdraw", {})):
        assert post(encoder, path, **data).status_code == 404
    assert travel.get_by_ref(conn, ref)["status"] == "open"
    assert ref not in encoder.get("/travel").text


def test_admin_unit_can_look_but_not_edit(viewer, encoder, conn):
    ref = ref_of(blank(viewer))
    join_admin_section(conn, uid(conn, "encoder@test.local"))
    try:
        assert encoder.get(f"/travel/f/{ref}").status_code == 200
        assert post(encoder, f"/travel/f/{ref}/item/dpo", drive_url="https://drive.google.com/file/d/abc/view").status_code == 403
        assert post(encoder, f"/travel/f/{ref}/withdraw").status_code == 403
    finally:
        conn.execute("UPDATE admin_user SET rp_id=NULL WHERE username='encoder@test.local'"); conn.commit()


def test_bad_references_are_404(viewer):
    assert viewer.get("/travel/f/nonsense").status_code == 404
    assert viewer.get("/travel/f/TF-9999-9999").status_code == 404


# ------------------------------------------------- checklist and lifecycle ---

LINK = "https://drive.google.com/file/d/1abcDEF/view"


def fill(client, conn, ref):
    """Give every required, non-FMIS row a link / note."""
    f = travel.get_by_ref(conn, ref)
    for it in travel.view_items(conn, f):
        if it["requirement"] != "required" or it["handling"] == "fmis":
            continue
        assert post(client, f"/travel/f/{ref}/item/{it['code']}", drive_url=LINK).status_code == 303


def test_links_must_be_google_drive(viewer, conn):
    ref = ref_of(blank(viewer))
    r = post(viewer, f"/travel/f/{ref}/item/dpo", drive_url="https://evil.example/x")
    assert r.status_code == 400 and "Google Drive" in r.text and 'value="https://evil.example/x"' in r.text
    assert post(viewer, f"/travel/f/{ref}/item/dpo", drive_url="javascript:alert(1)").status_code == 400
    f = travel.get_by_ref(conn, ref)
    assert next(i for i in travel.view_items(conn, f) if i["code"] == "dpo")["drive_url"] is None
    post(viewer, f"/travel/f/{ref}/item/dpo", drive_url=LINK)
    assert next(i for i in travel.view_items(conn, f) if i["code"] == "dpo")["drive_url"] == LINK
    assert LINK in viewer.get(f"/travel/f/{ref}").text


def test_unknown_rows_and_wrong_kinds_of_input_are_refused(viewer, conn):
    ref = ref_of(blank(viewer))
    for path, data in ((f"/travel/f/{ref}/item/nope", {"drive_url": LINK}),
                       (f"/travel/f/{ref}/item/ors", {"drive_url": LINK}),           # FMIS rows take a reference
                       (f"/travel/f/{ref}/item/dpo", {"fmis_ref": "x"}),
                       (f"/travel/f/{ref}/item/travel_report", {"na": "1"})):          # a generated form cannot be N/A
        response = post(viewer, path, **data)
        assert response.status_code == 400 and "Not saved." in response.text, path


def test_ready_needs_everything_then_submit_then_calendar_label(viewer, conn):
    ref = ref_of(blank(viewer))
    r = post(viewer, f"/travel/f/{ref}/ready", attest="1")
    assert "err=" in r.headers["location"] and travel.get_by_ref(conn, ref)["status"] == "open"
    fill(viewer, conn, ref)
    assert travel.missing_for(conn, travel.get_by_ref(conn, ref)) == []
    assert "err=" in post(viewer, f"/travel/f/{ref}/submit").headers["location"]       # not ready yet
    assert "ok=" in post(viewer, f"/travel/f/{ref}/ready", attest="1").headers["location"]
    page = viewer.get(f"/travel/f/{ref}/ready").text
    assert "Mark submitted" in page and "sign in ink" in page.lower() or "✎" in page
    assert "ok=" in post(viewer, f"/travel/f/{ref}/submit").headers["location"]
    f = travel.get_by_ref(conn, ref)
    assert f["status"] == "submitted" and f["submitted_at"]
    assert travel.filing_summaries(conn, f["user_id"], [], [])  == {}
    # no further edits, no withdrawal after submission
    assert post(viewer, f"/travel/f/{ref}/item/dpo", drive_url=LINK).status_code == 409
    assert "err=" in post(viewer, f"/travel/f/{ref}/withdraw").headers["location"]
    acts = {r_[0] for r_ in conn.execute("SELECT action FROM audit_log")}
    assert {"travel_ready", "travel_submit"} <= acts


def test_mark_ready_needs_the_dm_2026_0521_confirmation(viewer, conn):
    ref = ref_of(blank(viewer))
    fill(viewer, conn, ref)
    assert 'name="attest"' in viewer.get(f"/travel/f/{ref}/ready").text
    r = post(viewer, f"/travel/f/{ref}/ready")
    assert "err=" in r.headers["location"] and travel.get_by_ref(conn, ref)["status"] == "open"
    assert "ok=" in post(viewer, f"/travel/f/{ref}/ready", attest="1").headers["location"]
    assert travel.get_by_ref(conn, ref)["status"] == "ready"


def test_editing_a_ready_filing_sends_it_back_to_open(viewer, conn):
    ref = ref_of(blank(viewer))
    fill(viewer, conn, ref)
    post(viewer, f"/travel/f/{ref}/ready", attest="1")
    assert travel.get_by_ref(conn, ref)["status"] == "ready"
    post(viewer, f"/travel/f/{ref}/answers", role="secretariat", flew="1", cert_of_appearance_available="1")
    f = travel.get_by_ref(conn, ref)
    assert f["status"] == "open" and f["ready_at"] is None
    assert any(i["code"] == "plane_ticket" for i in travel.view_items(conn, f))


def test_changing_answers_keeps_existing_links(viewer, conn):
    ref = ref_of(blank(viewer, flew="1", cert_of_appearance_available="1"))
    post(viewer, f"/travel/f/{ref}/item/plane_ticket", drive_url=LINK)
    post(viewer, f"/travel/f/{ref}/answers", role="secretariat", cert_of_appearance_available="1")   # flew off
    f = travel.get_by_ref(conn, ref)
    assert "plane_ticket" not in {i["code"] for i in travel.view_items(conn, f)}
    post(viewer, f"/travel/f/{ref}/answers", role="secretariat", flew="1", cert_of_appearance_available="1")
    f = travel.get_by_ref(conn, ref)
    assert next(i for i in travel.view_items(conn, f) if i["code"] == "plane_ticket")["drive_url"] == LINK


def test_not_applicable_and_fmis_reference(viewer, conn):
    ref = ref_of(blank(viewer, flew="1", cert_of_appearance_available="1"))
    post(viewer, f"/travel/f/{ref}/item/boarding_pass", na="1")
    post(viewer, f"/travel/f/{ref}/item/liquidation_report", fmis_ref="LR-2026-114")
    f = travel.get_by_ref(conn, ref)
    items = {i["code"]: i for i in travel.view_items(conn, f)}
    assert items["boarding_pass"]["state"] == "na" and items["liquidation_report"]["fmis_ref"] == "LR-2026-114"
    assert not any("Boarding pass" in m for m in travel.missing_for(conn, f))
    post(viewer, f"/travel/f/{ref}/item/boarding_pass", na="0")
    assert any("Boarding pass" in m for m in travel.missing_for(conn, travel.get_by_ref(conn, ref)))


def test_withdraw_frees_the_activity_for_a_new_cash_advance(viewer, conn):
    u = {"id": uid(conn, "viewer@test.local"), "username": "viewer@test.local"}
    eid = st.cal_create(conn, "TRAVELTEST Trip", days(20), end_date=days(22), kind="travel", audience="bureau",
                        people=[(u["id"], "attending")], by="x@x")
    src = travel.resolve_source(conn, u, tz.today_local(), entry_id=eid)
    a = travel.create_filing(conn, u, kind="ca", source=src, answers={}, role="participant", dpo_no="2026-100", today=tz.today_local())
    with pytest.raises(travel.TravelError):
        travel.create_filing(conn, u, kind="ca", source=src, answers={}, role="participant", dpo_no="2026-100", today=tz.today_local())
    with pytest.raises(travel.TravelError):                      # reimbursement hidden while a live CA exists
        travel.create_filing(conn, u, kind="reimbursement", source=src, answers={}, role="participant", dpo_no="2026-100",
                             today=tz.today_local())
    r = post(viewer, f"/travel/f/{a['ref_code']}/withdraw")
    assert r.headers["location"].startswith("/travel?ok=")
    assert travel.get_by_ref(conn, a["ref_code"])["status"] == "withdrawn"
    travel.create_filing(conn, u, kind="ca", source=src, answers={}, role="participant", dpo_no="2026-100", today=tz.today_local())


# ------------------------------------------------------------- calendar ---

def test_calendar_chip_labels_and_new_page(viewer, conn):
    u = {"id": uid(conn, "viewer@test.local"), "username": "viewer@test.local"}
    eid = st.cal_create(conn, "TRAVELTEST Field visit", days(20), end_date=days(22), kind="travel",
                        audience="bureau", people=[(u["id"], "attending")], by="x@x")
    today = tz.today_local()
    items = oc.items_between(conn, u, today, today + timedelta(days=40), scope="mine", layers=["entries"])
    it = next(i for i in items if i["title"] == "TRAVELTEST Field visit")
    assert it["filing"]["label"] == "Not filed" and f"entry={eid}" in it["filing"]["url"]
    page = viewer.get(f"/travel/new?entry={eid}")
    assert page.status_code == 200 and "TRAVELTEST Field visit" in page.text
    src = travel.resolve_source(conn, u, today, entry_id=eid)
    f = travel.create_filing(conn, u, kind="ca", source=src, answers={}, role="participant", dpo_no="2026-100", today=today)
    items = oc.items_between(conn, u, today, today + timedelta(days=40), scope="mine", layers=["entries"])
    it = next(i for i in items if i["title"] == "TRAVELTEST Field visit")
    assert it["filing"]["label"] == "In progress" and it["filing"]["url"] == f"/travel/f/{f['ref_code']}"
    assert "In progress" in viewer.get(f"/calendar/entries/{eid}").text
    # the JSON API whitelist does not leak the key
    item = next(i for i in viewer.get(f"/api/calendar?start={days(18)}&end={days(25)}").json()["items"] if i["title"] == "TRAVELTEST Field visit")
    assert "filing" not in item and "Not filed" not in str(item) and "In progress" not in str(item)


def test_online_activities_cannot_start_travel_claims(viewer, conn):
    user = {"id": uid(conn, "viewer@test.local"), "username": "viewer@test.local"}
    entry_id = st.cal_create(conn, "TRAVELTEST Online training", days(10), kind="training",
                             modality="online", audience="bureau", people=[(user["id"], "attending")], by="x@x")
    event = st.create_event(conn, "TRAVELTEST Online event", days(12), modality="online",
                            created_by=user["username"])
    try:
        index = viewer.get("/travel").text
        assert "TRAVELTEST Online training" not in index
        assert "TRAVELTEST Online event" not in index
        assert all(c["title"] not in ("TRAVELTEST Online training", "TRAVELTEST Online event")
                   for c in travel.activity_choices(conn, user, tz.today_local()))
        for source in (f"entry={entry_id}", f"event={event['id']}"):
            response = viewer.get(f"/travel/new?{source}", follow_redirects=False)
            assert response.status_code == 303 and "err=" in response.headers["location"]
            response = post(viewer, "/travel/new", **dict([source.split("=")], kind="reimbursement",
                                                        role="participant", dpo_no="2026-100"))
            assert response.status_code == 303 and "err=" in response.headers["location"]
        assert travel.event_url_for(conn, user, event["id"]) is None
        items = oc.items_between(conn, user, tz.today_local(), tz.today_local() + timedelta(days=20),
                                 scope="mine", layers=["entries", "activities"])
        assert all(i["filing"] is None for i in items if i["title"] in
                   ("TRAVELTEST Online training", "TRAVELTEST Online event"))
        assert conn.execute("SELECT COUNT(*) FROM travel_filing WHERE user_id=?", (user["id"],)).fetchone()[0] == 0
    finally:
        conn.execute("DELETE FROM calendar_entry WHERE id=?", (entry_id,))
        conn.execute("DELETE FROM event WHERE id=?", (event["id"],))
        conn.commit()


def test_activity_deadline_chip_links_to_its_filing(admin, conn):
    user = {"id": uid(conn, "admin@test.local"), "username": "admin@test.local", "role": "admin"}
    event = st.create_event(conn, "TRAVELTEST Pilot visit", days(-2), modality="f2f",
                            created_by=user["username"])
    try:
        source = travel.resolve_source(conn, user, tz.today_local(), event_id=event["id"])
        filing = travel.create_filing(conn, user, kind="reimbursement", source=source,
                                      answers={}, role="participant", dpo_no="2026-100", today=tz.today_local())
        conn.execute("UPDATE travel_filing SET deadline_date=? WHERE id=?", (days(5), filing["id"]))
        conn.commit()

        page = admin.get(f"/calendar?scope=bureau&day={days(-2)}")
        assert page.status_code == 200
        assert 'href="/monitor/' + event["event_token"] + '"' in page.text
        assert 'href="/travel/f/' + filing["ref_code"] + '"' in page.text
        assert "Due in 5 days" in page.text
        claim = admin.get(f"/travel/f/{filing['ref_code']}")
        assert claim.status_code == 200 and "Attach the documents" in claim.text
    finally:
        conn.execute("DELETE FROM event WHERE id=?", (event["id"],))
        conn.commit()


def test_summary_labels(conn):
    u = {"id": 0, "username": "x"}
    today = tz.today_local()
    uid_ = st.create_admin_user(conn, "lbl@test.local", "x", "y", "viewer")
    u = {"id": uid_, "username": "lbl@test.local"}
    def mk(kind, start, end, status="open", **kw):
        f = travel.create_filing(conn, u, kind=kind, source={"source_kind": "blank", "title": "T" + start,
                                 "start": start, "end": end, "venue": ""}, answers={}, role="participant", dpo_no="2026-100",
                                 advance_amount="100", today=today - timedelta(days=60 if kind != "ca" else 0), **kw)
        conn.execute("UPDATE travel_filing SET status=?, entry_id=? WHERE id=?", (status, 900 + f["id"], f["id"]))
        conn.commit()
        return 900 + f["id"]
    s = lambda e: travel.filing_summaries(conn, uid_, [e], [], today)[("entry", e)]["label"]
    e = mk("reimbursement", days(-50), days(-45)); conn.execute("UPDATE travel_filing SET deadline_date=? WHERE entry_id=?", (days(-1), e)); conn.commit()
    assert s(e) == "Overdue"
    conn.execute("UPDATE travel_filing SET deadline_date=? WHERE entry_id=?", (days(3), e)); conn.commit()
    assert s(e) == "Due in 3 days"
    conn.execute("UPDATE travel_filing SET status='ready' WHERE entry_id=?", (e,)); conn.commit()
    assert s(e) == "Ready to sign"
    conn.execute("UPDATE travel_filing SET status='submitted' WHERE entry_id=?", (e,)); conn.commit()
    assert s(e) == "Filed"
    c = mk("ca", days(20), days(22), "submitted")
    assert s(c).startswith("CA filed, liquidation due ")
    w = mk("ca", days(30), days(32), "withdrawn")
    assert ("entry", w) not in travel.filing_summaries(conn, uid_, [w], [], today)


def test_filing_summaries_is_one_batched_query_per_chunk(conn):
    seen = []
    conn.set_trace_callback(seen.append)
    travel.filing_summaries(conn, 1, list(range(1200)), [])
    conn.set_trace_callback(None)
    assert len([q for q in seen if "FROM travel_filing" in q]) == 3


def test_activity_staff_actions_stay_off_the_public_page(viewer, encoder, conn):
    me = uid(conn, "viewer@test.local")
    eid = conn.execute("INSERT INTO event(event_token, title, event_date, end_date, created_by) VALUES (?,?,?,?,?)",
                       ("tvtesttok", "TRAVELTEST Activity", days(15), days(16), "viewer@test.local")).lastrowid
    conn.commit()
    try:
        user = {"id": me, "username": "viewer@test.local"}
        other = {"id": uid(conn, "encoder@test.local"), "username": "encoder@test.local"}
        assert travel.event_url_for(conn, user, eid) == f"/travel/new?event={eid}"
        assert travel.event_url_for(conn, other, eid) is None
        # the overlay's people count too
        st.cal_create(conn, "TRAVELTEST overlay", days(15), end_date=days(16), event_id=eid, audience="bureau",
                      people=[(other["id"], "attending")], by="x@x")
        assert travel.event_url_for(conn, other, eid) == f"/travel/new?event={eid}"
        public = viewer.get("/e/tvtesttok").text
        assert "File a travel claim" not in public
        assert "Manage this activity" not in public
        manage = viewer.get("/activities/tvtesttok/manage").text
        assert "File a travel claim" in manage
        assert "File a travel claim" not in viewer.get("/monitor/tvtesttok").text
        st.set_setting(conn, "travel.enabled", "0")
        assert travel.event_url_for(conn, user, eid) is None
        st.set_setting(conn, "travel.enabled", "1")
        # and the same person can open the filing page for it; a stranger cannot
        assert viewer.get(f"/travel/new?event={eid}").status_code == 200
        r = encoder.get("/travel/new?event=%d" % (eid + 999), follow_redirects=False)
        assert r.status_code == 303 and "err=" in r.headers["location"]
    finally:
        conn.execute("DELETE FROM calendar_entry WHERE title='TRAVELTEST overlay'")
        conn.execute("DELETE FROM event WHERE id=?", (eid,)); conn.commit()


def test_next_action_follows_missing_documents_then_review(viewer, conn):
    ref = ref_of(blank(viewer, kind='reimbursement'))
    url = f'/travel/f/{ref}'
    page = viewer.get(url).text
    assert f'href="{url}#item-dpo">Add Department Personnel Order (DPO)</a>' in page
    assert 'href="' + url + '/ready">Review and mark ready</a>' not in page
    post(viewer, url + '/item/dpo', drive_url='https://drive.google.com/file/d/dpo/view')
    page = viewer.get(url).text
    assert f'href="{url}#item-bto_report">Add Back-to-office report</a>' in page
    post(viewer, url + '/item/bto_report', drive_url='https://drive.google.com/file/d/report/view')
    page = viewer.get(url).text
    assert f'href="{url}/prepare">Prepare the missing forms</a>' in page
    # Completed attachments are collapsed; the missing forms stay expanded.
    assert '<details >' in page.split('id="item-dpo"', 1)[1].split('</li>', 1)[0]
    assert '<details open>' in page.split('id="item-appendix_a"', 1)[1].split('</li>', 1)[0]
    f = travel.get_by_ref(conn, ref)
    for item in travel.view_items(conn, f):
        if item['handling'] == 'generate':
            post(viewer, url + '/item/' + item['code'], drive_url='https://docs.google.com/document/d/form/edit')
        elif item['handling'] in ('carry', 'upload'):
            post(viewer, url + '/item/' + item['code'], drive_url='https://drive.google.com/file/d/evidence/view')
    assert f'href="{url}/ready">Review and mark ready</a>' in viewer.get(url).text


def test_apply_na_to_everyone_on_the_same_dpo(viewer, conn):
    """Spot Feedback #126/#128: the button appears only when someone else is on the DPO, and copies the answer."""
    ref = ref_of(blank(viewer, "ca", start=days(8), end=days(10), title="TRAVELTEST Joint"))
    me = travel.get_by_ref(conn, ref)
    page = viewer.get(f"/travel/f/{ref}").text
    assert 'name="everyone"' not in page                       # nobody else on this DPO yet
    # a blank (typed-in) activity links nobody, so make this a calendar-linked filing with a colleague
    other = st.create_admin_user(conn, "tvcolleague@test.local", "x", "y", "viewer")
    conn.execute("UPDATE travel_filing SET source_kind='entry', entry_id=991 WHERE id=?", (me["id"],))
    cols = "user_id, ref_code, kind, source_kind, entry_id, act_title, act_start, act_end, dpo_no, status"
    conn.execute(f"INSERT INTO travel_filing({cols}) VALUES (?,?,?,?,?,?,?,?,?,?)",
                 (other, "TF-9999-0001", "ca", "entry", 991, "TRAVELTEST Joint", me["act_start"], me["act_end"],
                  me["dpo_no"], "open")); conn.commit()
    page = viewer.get(f"/travel/f/{ref}").text
    assert 'name="everyone"' in page and "Does not apply to everyone on this DPO" in page
    r = post(viewer, f"/travel/f/{ref}/item/dpo", na="1", everyone="1")
    assert r.status_code == 303 and "other%20traveller" in r.headers["location"].replace("+", "%20")
    states = dict(conn.execute("SELECT f.ref_code, i.state FROM travel_item i JOIN travel_filing f ON f.id=i.filing_id "
                               "WHERE i.item_code='dpo'").fetchall())
    assert states == {ref: "na", "TF-9999-0001": "na"}
    for t in ("travel_item", "travel_filing"):
        conn.execute(f"DELETE FROM {t}")
    conn.execute("DELETE FROM admin_user WHERE id=?", (other,)); conn.commit()


def test_saving_a_row_redirects_with_the_message_before_the_fragment(viewer, conn):
    """The "Saved." message travelled after the #fragment, so the browser never sent it and it never showed."""
    ref = ref_of(blank(viewer))
    r = viewer.post(f"/travel/f/{ref}/item/dpo", content="na=1", headers={"Content-Type": "application/x-www-form-urlencoded"},
                    follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == f"/travel/f/{ref}?ok=Saved.#item-dpo"
    assert "Saved." in viewer.get(r.headers["location"].split("#")[0]).text


def test_an_activity_can_be_marked_no_claim_needed_and_put_back(viewer, manager, conn):
    """Spot feedback #228: an activity that needs no travel claim can be hidden from the waiting list."""
    u = {"id": uid(conn, "viewer@test.local"), "username": "viewer@test.local"}
    eid = st.cal_create(conn, "TRAVELTEST Courtesy call", days(5), kind="travel",
                        audience="bureau", people=[(u["id"], "attending")], by="x@x")
    key = f"entry:{eid}:{days(5)}"
    try:
        assert "TRAVELTEST Courtesy call" in viewer.get("/travel").text.split("Marked")[0]
        r = post(viewer, "/travel/not-needed", key=key)
        assert r.status_code == 303 and "ok=" in r.headers["location"]
        page = viewer.get("/travel").text
        waiting, _, marked = page.partition('Marked "no claim needed"')
        assert "TRAVELTEST Courtesy call" not in waiting and "TRAVELTEST Courtesy call" in marked
        assert travel.not_needed(conn, uid(conn, "manager@test.local")) == []          # only this person's list
        assert "err=" in post(viewer, "/travel/not-needed", key="entry:1; DROP").headers["location"]
        post(viewer, "/travel/not-needed", key=key, on="0")
        assert 'Marked "no claim needed"' not in viewer.get("/travel").text
    finally:
        conn.execute("DELETE FROM calendar_entry WHERE id=?", (eid,))
        st.set_setting(conn, f"travel.not_needed.{u['id']}", "[]"); conn.commit()

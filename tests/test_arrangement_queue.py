"""Reviewing a change, decision receipts and competing saves."""
from contextlib import closing

import pytest

import storage as st
from tests.test_notifications import sent
from tests.test_work_arrangement import _approved, _client_for_id, _open, _u, wa_org


def test_change_review_and_denial_receipt(app_mod, wa_org, sent):
    conn, emp = wa_org["conn"], wa_org["staff"][0]
    original = _approved(wa_org, emp, "CWW", 0)
    wid = st.request_work_arrangement_change(conn, original, emp, "WFH", 4, "Reporting day")
    chief = _client_for_id(app_mod, wa_org["chief"])
    html = chief.get("/approvals").text
    assert html.count("Reporting day") == 1
    assert "Current · CWW · Monday off" in html and "Keeps the approved CWW schedule" in html
    assert "Replaces the approved CWW schedule" in html
    decision = chief.post(f"/work-arrangement/{wid}/decide",
                          data={"action": "deny", "note": "Please choose Tuesday."},
                          follow_redirects=False)
    location = decision.headers["location"]
    assert location.endswith("#awa") and "Tuesday" not in location
    html = chief.get(location).text
    section = html.split('id="awa"', 1)[1].split("</section>", 1)[0]
    assert "denied." in section and "No work arrangement requests need you" in section
    for link in ("schedule", "annex-c.pdf", "annex-c.xlsx"):
        assert f'/work-arrangement/{link}?period={_open()}' in section
    assert st.get_work_arrangement(conn, original)["status"] == "approved"
    assert st.get_work_arrangement(conn, wid)["status"] == "denied"
    assert len(sent) == 1 and "Please choose Tuesday." in sent[0]["body"]


def test_change_withdrawn_during_approval_keeps_original(app_mod, wa_org, monkeypatch, sent):
    conn, emp = wa_org["conn"], wa_org["staff"][0]
    original = _approved(wa_org, emp, "WFH", 2)
    wid = st.request_work_arrangement_change(conn, original, emp, "CWW", 0)
    chief = _client_for_id(app_mod, wa_org["chief"])
    check = st.is_approver_for

    def withdraw_before_write(db, user, subject):
        with closing(st.connect(app_mod.DB)) as other:
            st.cancel_work_arrangement(other, wid, emp)
        return check(db, user, subject)

    with monkeypatch.context() as patch:
        patch.setattr(st, "is_approver_for", withdraw_before_write)
        response = chief.post(f"/work-arrangement/{wid}/decide", data={"action": "approve"},
                              follow_redirects=False)
    html = chief.get(response.headers["location"]).text
    assert html.index('id="awa"') < html.index("no longer pending")
    assert st.get_work_arrangement(conn, original)["status"] == "approved"
    assert st.get_work_arrangement(conn, wid)["status"] == "cancelled"
    assert not sent


def test_decision_during_withdrawal_stays_approved(app_mod, wa_org, monkeypatch):
    conn, emp = wa_org["conn"], wa_org["staff"][0]
    wid = st.create_work_arrangement(conn, emp, _open(), "REG")
    read = st.get_work_arrangement

    def decide_after_read(db, key):
        pending = read(db, key)
        monkeypatch.setattr(st, "get_work_arrangement", read)
        with closing(st.connect(app_mod.DB)) as other:
            st.decide_work_arrangement(other, key, _u(wa_org["chief"], "section_manager"), "approve")
        return pending

    monkeypatch.setattr(st, "get_work_arrangement", decide_after_read)
    with pytest.raises(ValueError, match="no longer pending"):
        st.cancel_work_arrangement(conn, wid, emp)
    assert read(conn, wid)["status"] == "approved"


def test_older_page_reports_withdrawal_in_work_arrangements(app_mod, wa_org, sent):
    conn, emp = wa_org["conn"], wa_org["staff"][0]
    wid = st.create_work_arrangement(conn, emp, _open(), "REG")
    chief = _client_for_id(app_mod, wa_org["chief"])
    assert f'id="awa-{wid}"' in chief.get("/approvals").text
    st.cancel_work_arrangement(conn, wid, emp)
    response = chief.post(f"/work-arrangement/{wid}/decide", data={"action": "deny"})
    section = response.text.split('id="awa"', 1)[1].split("</section>", 1)[0]
    assert "withdrew this request" in section and 'role="alert"' in section
    assert not sent and st.get_work_arrangement(conn, wid)["status"] == "cancelled"

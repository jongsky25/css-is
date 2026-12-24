"""Wellness request details, decision feedback and concurrent withdrawals."""
from unittest.mock import Mock

import storage as st
from tests.test_wellness import _client_for_id, wellness_org


def test_employee_week_total_and_exact_end_time(app_mod, wellness_org, future_weekday):
    conn, emp = wellness_org["conn"], wellness_org["emp"]
    chief = _client_for_id(app_mod, wellness_org["chief"])
    first = st.create_wellness_claim(conn, emp, future_weekday, "08:00", "exercise")
    second = st.create_wellness_claim(conn, emp, future_weekday, "11:15", "hobby")
    st.create_wellness_claim(conn, wellness_org["loner"], future_weekday, "08:00", "exercise",
                             note="Unrouted request")
    html = chief.get("/approvals").text
    assert "11:15 AM – 12:15 PM" in html
    assert html.count("2 of 2 h claimed") == 2
    assert "Unrouted request" not in html
    conn.execute("UPDATE wellness_claim SET status='completed' WHERE id=?", (first,))
    conn.commit()
    assert chief.get("/approvals").text.count("2 of 2 h claimed") == 1
    conn.execute("UPDATE wellness_claim SET status='denied' WHERE id=?", (first,))
    conn.commit()
    assert "1 of 2 h claimed" in chief.get("/approvals").text

    response = chief.post(f"/wellness/claims/{second}/decide",
                          data={"action": "deny", "note": "Reschedule"}, follow_redirects=False)
    location = response.headers["location"]
    assert "Reschedule" not in location and "Employee" not in location
    html = chief.get(location).text
    assert html.count("Denied the break") == 1
    assert html.index('id="wellness"') < html.index("Denied the break") < html.index("No pending break")


def test_withdrawal_during_decision_keeps_claim_cancelled(app_mod, wellness_org, future_weekday, monkeypatch):
    conn, emp = wellness_org["conn"], wellness_org["emp"]
    chief = _client_for_id(app_mod, wellness_org["chief"])
    cid = st.create_wellness_claim(conn, emp, future_weekday, "13:15", "exercise")
    check = st.is_approver_for
    mail = Mock()

    def withdraw_during_check(db, user, subject):
        allowed = check(db, user, subject)
        other = st.connect(app_mod.DB)
        try:
            st.cancel_wellness_claim(other, cid, emp)
        finally:
            other.close()
        return allowed

    with monkeypatch.context() as patch:
        patch.setattr(app_mod, "_mail_after_response", mail)
        patch.setattr(st, "is_approver_for", withdraw_during_check)
        response = chief.post(f"/wellness/claims/{cid}/decide", data={"action": "approve"},
                              follow_redirects=False)
    mail.assert_not_called()
    claim = st.get_wellness_claim(conn, cid)
    assert claim["status"] == "cancelled" and claim["decided_by"] is None
    html = chief.get(response.headers["location"]).text
    assert html.index('id="wellness"') < html.index("no longer pending")

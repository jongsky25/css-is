"""Only a current approver sees a break, and only the first decision counts."""
from contextlib import closing

import auth
import storage as st
from tests.test_notifications import sent
from tests.test_wellness import wellness_org


def assert_private(response):
    assert "no-store" in response.headers["cache-control"]
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "noindex" in response.headers["x-robots-tag"]
    assert 'rel="manifest"' not in response.text


def test_preview_receipt_and_repeat_submission(client, wellness_org, sent, future_weekday):
    conn, emp = wellness_org["conn"], wellness_org["emp"]
    cid = st.create_wellness_claim(conn, emp, future_weekday, "11:15", "exercise",
                                   hours=2, note="Walk <outside>")
    token = auth.make_wellness_decide_token(cid, wellness_org["chief"])
    path = f"/wellness/decide/{cid}"
    preview = client.get(path, params={"token": token, "action": "deny"})
    assert_private(preview)
    assert preview.text.count(token) == 1
    assert "11:15 AM – 1:15 PM" in preview.text and "2 hours" in preview.text
    assert "Walk &lt;outside&gt;" in preview.text and "W-Test Chief" in preview.text
    assert st.get_wellness_claim(conn, cid)["status"] == "pending" and not sent
    saved = client.post(path, data={"token": token, "action": "deny", "note": "Team briefing"})
    assert "Break denied" in saved.text and "notified by email" not in saved.text
    repeat = client.post(path, data={"token": token, "action": "approve"})
    assert "already denied by W-Test Chief" in repeat.text
    assert "didn’t change" in repeat.text
    for page in (saved, repeat):
        assert_private(page)
        assert page.status_code == 200 and token not in page.text
        assert "outside" not in page.text and "Team briefing" not in page.text
        assert 'name="action"' not in page.text
    assert st.get_wellness_claim(conn, cid)["status"] == "denied"
    assert len(sent) == 1 and "Team briefing" in sent[0]["body"]


def test_expiry_and_reassignment_hide_details(client, wellness_org, future_weekday, sent, monkeypatch):
    conn, chief = wellness_org["conn"], wellness_org["chief"]
    cid = st.create_wellness_claim(conn, wellness_org["emp"], future_weekday, "13:15", "exercise")
    path = f"/wellness/decide/{cid}"
    expired = auth.make_wellness_decide_token(cid, chief, issued_at=1)
    valid = auth.make_wellness_decide_token(cid, chief)
    pages = [client.get(path, params={"token": expired}),
             client.post(path, data={"token": expired, "action": "approve"})]
    assert client.get(path, params={"token": valid}).status_code == 200
    monkeypatch.setattr(st, "is_approver_for", lambda *args: False)
    pages.append(client.post(path, data={"token": valid, "action": "deny"}))
    assert st.get_wellness_claim(conn, cid)["status"] == "pending"
    st.cancel_wellness_claim(conn, cid, wellness_org["emp"])
    pages.append(client.get(path, params={"token": valid}))
    pages.append(client.post(path, data={"token": valid, "action": "approve"}))
    for page in pages:
        assert_private(page)
        assert page.status_code == 400 and "This link isn't valid" in page.text
        assert "W-Test" not in page.text and 'name="token"' not in page.text
        assert valid not in page.text and expired not in page.text
        assert '/login?next=%2Fapprovals%23wellness' in page.text
    assert not sent


def test_withdrawal_during_confirmation(app_mod, client, wellness_org, future_weekday, sent, monkeypatch):
    conn, emp = wellness_org["conn"], wellness_org["emp"]
    cid = st.create_wellness_claim(conn, emp, future_weekday, "15:00", "hobby")
    token = auth.make_wellness_decide_token(cid, wellness_org["chief"])
    check = st.is_approver_for

    def withdraw_before_update(db, user, subject):
        monkeypatch.setattr(st, "is_approver_for", check)
        with closing(st.connect(app_mod.DB)) as other:
            st.cancel_wellness_claim(other, cid, emp)
        return check(db, user, subject)

    monkeypatch.setattr(st, "is_approver_for", withdraw_before_update)
    response = client.post(f"/wellness/decide/{cid}", data={"token": token, "action": "approve"})
    assert response.status_code == 200 and "withdrew this request" in response.text
    assert "didn’t change" in response.text and token not in response.text
    assert st.get_wellness_claim(conn, cid)["status"] == "cancelled"
    assert not sent

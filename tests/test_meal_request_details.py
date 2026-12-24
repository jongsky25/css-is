"""Standalone meal details use per-meal outcomes and preserve rejected edits."""
from datetime import timedelta

import meals
import tzutil as tz
from tests.test_meals import conn, section, submit


def test_detail_shows_requester_order_and_escapes_activity_text(viewer, section):
    url = submit(viewer, title="Training <b>Day 1</b>", special="Rice & beans",
                 want_am_snack="1", time_am_snack="09:30").headers["location"]
    section.post(url + "/tag", data={"meal": "lunch", "status": "requested", "note": "18 <confirmed>"})
    text = viewer.get(url).text
    assert "Training &lt;b&gt;Day 1&lt;/b&gt;" in text
    assert "Rice &amp; beans" in text and "18 &lt;confirmed&gt;" in text
    assert "1 awaiting order · 1 ordered" in text
    assert text.index("9:30 AM") < text.index("12:15 PM")
    assert "Withdraw this meal request" in text and 'name="status"' not in text
    assert "Withdraw this meal request" not in section.get(url).text


def test_rejected_update_restores_only_the_affected_meal(viewer, section, conn):
    url = submit(viewer, want_am_snack="1", time_am_snack="09:30").headers["location"]
    rid = int(url.split("/")[-1])
    section.post(url + "/tag", data={"meal": "lunch", "status": "requested"})
    response = section.post(url + "/tag", data={"meal": "lunch", "status": "delivered", "note": "Check <date>"})
    assert response.status_code == 400 and "on or after" in response.text
    assert response.text.count('class="md-edit" open') == 1
    assert response.text.count('value="Check &lt;date&gt;"') == 1
    assert 'value="delivered" disabled' in response.text
    assert 'value="delivered" selected' not in response.text
    assert "Check &lt;date&gt;" not in viewer.get(url).text
    note = "x" * 201
    response = section.post(url + "/tag", data={"meal": "lunch", "status": "cancelled", "note": note})
    assert response.status_code == 400 and note in response.text
    assert 'value="cancelled" selected' in response.text
    assert [i["status"] for i in meals.get(conn, rid)["items"]] == ["pending", "requested"]


def test_withdrawal_keeps_delivery_and_closes_staff_controls(viewer, section, monkeypatch):
    url = submit(viewer, want_am_snack="1", time_am_snack="09:30").headers["location"]
    day = tz.today_local() + timedelta(days=2)
    monkeypatch.setattr(tz, "today_local", lambda: day)
    for meal in ("am_snack", "lunch"):
        section.post(url + "/tag", data={"meal": meal, "status": "requested"})
    section.post(url + "/tag", data={"meal": "am_snack", "status": "delivered", "note": "Received"})
    review = viewer.get(url).text.split("Withdraw this meal request")[-1]
    assert "Lunch at 12:15 PM" in review and "AM snack" not in review
    assert "supplier" in review
    viewer.post(url + "/withdraw")
    text = section.get(url).text
    assert "1 delivered · 1 cancelled" in text and "Received" in text
    assert "cancel with the supplier" in text and 'name="status"' not in text
    assert "Withdraw this meal request" not in viewer.get(url).text
    retry = section.post(url + "/tag", data={"meal": "lunch", "status": "pending", "note": "Stale draft"})
    assert retry.status_code == 400 and "Stale draft" not in retry.text

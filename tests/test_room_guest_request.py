"""Guest availability and recovery on the permanent public request page."""
import rooms
import storage as st
from tests.test_rooms_guest_pages import conn, day, form, sid


def test_change_day_preserves_details_without_filing_or_spending_submission_limit(client, conn, monkeypatch):
    monkeypatch.setenv("CSS_RL_ROOM", "1/3600")
    later = day(conn, 24).isoformat()
    fields = form(conn, purpose="Budget & travel", attendees="20", meals="1", modality="hybrid")
    result = client.post("/room", data=dict(fields, change_day=later))
    assert result.status_code == 200 and "no-store" in result.headers["cache-control"]
    assert result.context["picked"]["day"] == later
    assert "from_slot" not in result.context["f"] and "to_slot" not in result.context["f"]
    for key in ("title", "purpose", "attendees", "name", "org", "email", "consent", "meals", "modality"):
        assert result.context["f"][key] == fields[key]
    assert "Budget &amp; travel" in result.text and "Day changed" in result.text
    assert not conn.execute("SELECT id FROM room_reservation").fetchall()
    saved = client.post("/room", data=dict(fields, day=later), follow_redirects=False)
    assert saved.status_code == 303 and saved.headers["location"].startswith("/room/t/")


def test_full_day_and_stale_hours_keep_booking_details_private(client, conn):
    d = day(conn)
    fields = form(conn)
    assert 'id="rp-from"' in client.get(f"/room?date={d}").text
    rooms.add_block(conn, "admin", d, [sid(conn, 10)], "Internal reason")
    changed = client.post("/room", data=fields)
    assert changed.status_code == 400 and changed.context["field"] == "from"
    assert "Internal reason" not in changed.text and 'value="Site visit"' in changed.text
    assert not conn.execute("SELECT id FROM room_reservation").fetchall()
    rooms.add_block(conn, "admin", d, None, "Maintenance details")
    full = client.get(f"/room?date={d}")
    assert "No hours are open" in full.text and "Send my request" not in full.text
    assert "Maintenance details" not in full.text and "Internal reason" not in full.text
    stale = client.post("/room", data=fields)
    assert "No hours are open" in stale.text and "Send my request" not in stale.text
    assert 'name="title" value="Site visit"' in stale.text and 'name="change_day"' in stale.text


def test_guest_cannot_reverse_hours_or_cross_a_booking(client, conn):
    d = day(conn)
    fields = form(conn, from_slot=sid(conn, 12), to_slot=sid(conn, 10))
    res = client.post("/room", data=fields)
    assert res.status_code == 400 and "later than the start" in res.text
    assert res.context["field"] == "to" and 'value="Site visit"' in res.text
    user = st.get_admin_user(conn, "encoder@test.local")["id"]
    meeting = rooms.request(conn, title="Private review", requester_user_id=user, day=d, slot_ids=[sid(conn, 11)])
    rooms.approve(conn, meeting["id"], "admin")
    res = client.post("/room", data=form(conn, from_slot=sid(conn, 10), to_slot=sid(conn, 12)))
    assert res.status_code == 400 and "booked" in res.text and "Private review" not in res.text
    assert conn.execute("SELECT count(*) FROM room_reservation").fetchone()[0] == 1


def test_contact_error_and_day_lookup_limit_are_separate(client, conn, monkeypatch):
    fields = form(conn, email="", phone="123")
    result = client.post("/room", data=fields)
    assert result.status_code == 400 and result.context["field"] == "phone"
    assert 'aria-describedby="gr-error"' in result.text
    monkeypatch.setenv("CSS_RL_ROOM_VIEW", "1/60")
    fields["change_day"] = day(conn, 6).isoformat()
    assert client.post("/room", data=fields).status_code == 200
    assert client.post("/room", data=fields).status_code == 429
    assert not conn.execute("SELECT id FROM room_reservation").fetchall()

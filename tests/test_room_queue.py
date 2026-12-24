"""The scope of a decision stays limited to what the approver reviewed."""
import rooms
from tests.test_rooms_approval import _admin_account_is_in_the_section, ask, conn, day, sid, uid


def test_approval_rechecks_competitors_and_never_applies_to_a_whole_series(admin, conn):
    chosen = ask(conn, "encoder@test.local", title="Planning", n=2)
    rival = ask(conn, "viewer@test.local", title="Training")
    path = f"/rooms/{chosen['id']}/decide"
    page = admin.get("/approvals")
    assert f'name="reviewed" value="{rival["id"]}"' in page.text
    later = ask(conn, "encoder@test.local", 10, title="Orientation")
    for reviewed in ("", str(rival["id"])):
        response = admin.post(path, data={"action": "approve", "decline_rivals": "1", "reviewed": reviewed})
        assert "overlapping requests changed" in response.text
        assert len(rooms.list_pending(conn)) == 3
    assert "one date at a time" in admin.post(path, data={"action": "approve_series", "decline_rivals": "1"}).text
    assert len(rooms.list_pending(conn)) == 3
    admin.post(path, data={"action": "approve", "reviewed": rival["id"]})
    assert {r["id"] for r in rooms.list_pending(conn)} == {rival["id"], later["id"]}


def test_replacement_booking_requires_fresh_standby_review(admin, conn):
    early = ask(conn, "encoder@test.local", title="Morning session")
    late = ask(conn, "viewer@test.local", 10, title="Budget review")
    for r in (early, late):
        rooms.approve(conn, r["id"], "admin@test.local")
    urgent = rooms.request(conn, title="Emergency", day=day(conn), slot_ids=[sid(conn, 9), sid(conn, 10)],
                           requester_user_id=uid(conn, "viewer@test.local"), standby=True)
    path = f"/rooms/{urgent['id']}/decide"
    page = admin.get("/approvals")
    assert "Morning session" in page.text and "Budget review" in page.text
    ids = f"{early['id']},{late['id']}"
    assert f'name="reviewed" value="{ids}"' in page.text
    rooms.withdraw(conn, late["id"], late["requester_user_id"])
    changed = ask(conn, "viewer@test.local", 10, title="New meeting")
    rooms.approve(conn, changed["id"], "admin@test.local")
    form = {"action": "confirm_standby", "note": "Urgent"}
    for reviewed in ("", ids):
        page = admin.post(path, data={**form, "reviewed": reviewed})
        assert "overlapping requests changed" in page.text and "New meeting" in page.text
        assert rooms.get_reservation(conn, urgent["id"])["status"] == "requested"
        for r in (early, changed):
            assert rooms.get_reservation(conn, r["id"])["status"] == "approved"
    admin.post(path, data={**form, "reviewed": f"{early['id']},{changed['id']}"})
    assert rooms.get_reservation(conn, urgent["id"])["status"] == "approved"
    for r in (early, changed):
        assert rooms.get_reservation(conn, r["id"])["status"] == "cancelled"


def test_ordinary_request_cannot_displace_a_booking(admin, conn):
    a = ask(conn, "encoder@test.local")
    b = ask(conn, "viewer@test.local")
    rooms.approve(conn, a["id"], "admin@test.local")
    response = admin.post(f"/rooms/{b['id']}/decide",
                          data={"action": "confirm_standby", "note": "Urgent", "reviewed": a["id"]})
    assert "Only a standby request" in response.text
    assert rooms.get_reservation(conn, a["id"])["status"] == "approved"
    assert rooms.get_reservation(conn, b["id"])["status"] == "requested"

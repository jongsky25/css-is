"""Room closure review, recovery and separation of independently closed hours."""
import rooms
from tests.test_rooms_bump_pages import booked, conn, day, sid, _admin_account_is_in_the_section


def test_disjoint_intervals_and_whole_day_have_separate_reopen_actions(admin, conn):
    d = day(conn)
    for hours in ((8, 9), (14, 15), ()):
        rooms.add_block(conn, "admin", d, [sid(conn, h) for h in hours], "Maintenance")
    page = admin.get("/rooms/blocks")
    blocks = page.context["blocks"]
    assert [b["hours"] for b in blocks] == ["Whole day", "8 AM – 10 AM", "2 PM – 4 PM"]
    for block in blocks[:2]:
        response = admin.post("/rooms/blocks/reopen", data={
            "ids": ",".join(map(str, block["ids"])), "day": block["day"],
            "hours": block["hours"], "reason": block["reason"]})
        assert "Closure removed" in response.text
    assert rooms.list_blocks(conn) == [blocks[2]]
    states = rooms.slot_states(conn, d)
    assert states[sid(conn, 8)]["state"] == "free"
    assert states[sid(conn, 14)]["state"] == "blocked"


def test_stale_reopen_does_not_remove_a_replacement(admin, conn):
    d = day(conn)
    old = rooms.add_block(conn, "admin", d, None, "Floor repair")
    rooms.remove_block(conn, "admin", old["ids"])
    rooms.add_block(conn, "admin", d, None, "Staff assembly")
    response = admin.post("/rooms/blocks/reopen", data={
        "ids": str(old["ids"][0]), "day": d.isoformat(), "hours": "Whole day", "reason": "Floor repair"})
    assert response.status_code == 409 and "This closure changed" in response.text
    assert rooms.list_blocks(conn)[0]["reason"] == "Staff assembly"


def test_review_must_match_current_bookings_and_edit_never_cancels(admin, conn):
    first = booked(conn, "encoder@test.local", hour=9, n=2, title="Training <day>")
    fields = {"day": day(conn).isoformat(), "from_slot": sid(conn, 10),
              "to_slot": sid(conn, 14), "reason": "Equipment & repairs"}
    review = admin.post("/rooms/blocks", data=fields)
    assert review.status_code == 409 and "Training &lt;day&gt;" in review.text
    assert "10 AM – 3 PM" in review.text and "9 AM – 11 AM" in review.text
    assert 'id="b-day"' not in review.text and "Alternative times" in review.text
    assert admin.post("/rooms/blocks", data=dict(fields, confirm="1")).status_code == 409
    second = booked(conn, "viewer@test.local", hour=14, n=2, title="Second meeting")
    response = admin.post("/rooms/blocks", data=dict(fields, confirm="1", reviewed=first["id"]))
    assert response.status_code == 409 and "The bookings changed" in response.text
    assert "Second meeting" in response.text
    ids = f"{first['id']},{second['id']}"
    edit = admin.post("/rooms/blocks", data=dict(fields, edit="1", reviewed=ids))
    assert edit.status_code == 200 and 'id="b-day"' in edit.text and 'name="confirm"' not in edit.text
    assert not rooms.list_blocks(conn)
    for meeting in (first, second):
        assert rooms.get_reservation(conn, meeting["id"])["status"] == "approved"
    saved = admin.post("/rooms/blocks", data=dict(fields, confirm="1", reviewed=ids))
    assert saved.status_code == 200 and "2 bookings cancelled" in saved.text
    assert rooms.list_blocks(conn)[0]["hours"] == "10 AM – 3 PM"
    for meeting in (first, second):
        assert rooms.get_reservation(conn, meeting["id"])["status"] == "cancelled"


def test_reversed_range_keeps_input_and_does_not_close_any_hours(admin, conn):
    fields = {"day": day(conn).isoformat(), "from_slot": sid(conn, 12), "to_slot": sid(conn, 9), "reason": "Repair"}
    response = admin.post("/rooms/blocks", data=fields)
    assert response.status_code == 400 and "later than the start time" in response.text
    assert response.context["field"] == "to" and response.context["f"]["reason"] == "Repair"
    assert not rooms.list_blocks(conn)
    page = admin.post("/rooms/blocks", data=dict(fields, to_slot=sid(conn, 12)))
    assert "Room closed." in page.text and "12 PM – 1 PM" in page.text


def test_reopening_requires_section_membership(viewer, conn):
    block = rooms.add_block(conn, "admin", day(conn), None, "Repair")
    assert viewer.post("/rooms/blocks/reopen", data={"ids": block["ids"][0]}).status_code == 403
    assert rooms.list_blocks(conn)

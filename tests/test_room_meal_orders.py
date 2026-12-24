"""Ordering filters, group review and feedback on conference room meals."""
import rooms
import rooms_meals as rm
from tests.test_rooms_meals_pages import book, conn, _admin_account_is_in_the_section


def test_waiting_filter_shows_pending_forms_in_action_view_but_cannot_order(admin, conn):
    waiting = book(conn, approve=False, title="Training")
    rid = waiting["id"]
    empty = book(conn, hours=(15,), approve=False, title="No meals")
    rm.save_form(conn, empty["id"], "encoder", wanted=set(), times={}, pax=None, special_request="")
    page = admin.get("/rooms/meals")
    assert page.context["waiting"] == 1 and not page.context["forms"]
    visible = admin.get("/rooms/meals?waiting=1")
    assert [f["reservation_id"] for f in visible.context["forms"]] == [rid]
    assert "Awaiting room approval" in visible.text
    assert 'value="requested" disabled' in visible.text and "/tag-all" not in visible.text
    denied = admin.post(f"/rooms/meals/{rid}/tag-all", data={"waiting": "1"})
    assert "only once the room booking is approved" in denied.text
    assert all(i["status"] == "pending" for i in rm.get_form(conn, rid)["wanted"])


def test_review_is_invalidated_by_edits_and_changes_to_the_pending_set(admin, conn):
    rid = book(conn)["id"]
    url = f"/rooms/meals/{rid}/tag-all"
    reviewed = admin.get("/rooms/meals").context["forms"][0]["reviewed"]
    rm.save_form(conn, rid, "encoder", pax=32, special_request="Vegetarian",
                 wanted={"am_snack", "lunch"}, times={"am_snack": "09:30", "lunch": "12:30"})
    response = admin.post(url, data={"reviewed": reviewed})
    assert "Review the pending meals again" in response.text
    assert all(i["status"] == "pending" for i in rm.get_form(conn, rid)["wanted"])
    reviewed = response.context["forms"][0]["reviewed"]
    rm.tag(conn, rid, "am_snack", "requested", "admin")
    response = admin.post(url, data={"reviewed": reviewed})
    assert "Review the pending meals again" in response.text
    assert [i["status"] for i in rm.get_form(conn, rid)["wanted"]] == ["requested", "pending"]


def test_bulk_review_excludes_already_ordered_meals_and_preserves_dates(admin, conn):
    room = book(conn, hours=tuple(range(7, 16)))
    rid = room["id"]
    rm.tag(conn, rid, "breakfast", "requested", "admin", "Previous order")
    query = {"from": room["day"], "to": room["day"], "show": "all", "waiting": "1"}
    page = admin.get("/rooms/meals", params=query)
    form = page.context["forms"][0]
    assert [i["meal"] for i in form["pending"]] == ["am_snack", "lunch", "pm_snack"]
    assert "Breakfast" not in page.text.split('class="ro-batch"')[1].split("</form>")[0]
    saved = admin.post(f"/rooms/meals/{rid}/tag-all", data=dict(query, reviewed=form["reviewed"]))
    assert "Marked as requested" in saved.text
    assert all(saved.url.params[key] == value for key, value in query.items())
    items = rm.get_form(conn, rid)["wanted"]
    assert all(i["status"] == "requested" for i in items) and items[0]["status_note"] == "Previous order"


def test_closed_form_keeps_history_and_no_order_actions(admin, conn):
    room = book(conn, hours=(12,), title="Cancelled <activity>")
    rooms.withdraw(conn, room["id"], room["requester_user_id"])
    page = admin.get("/rooms/meals?show=all")
    assert "Cancelled &lt;activity&gt;" in page.text and "This booking is closed" in page.text
    assert f'/rooms/meals/{room["id"]}/tag' not in page.text
    assert f'/rooms/meals/{room["id"]}/form.pdf' in page.text

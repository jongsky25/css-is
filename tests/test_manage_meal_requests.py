"""Staff triage for standalone meal requests and conference room orders."""
from datetime import timedelta

import meals
import rooms
import rooms_meals as rm
import storage as st
import tzutil as tz
from tests.test_rooms_meals_pages import book, conn, _admin_account_is_in_the_section


def make_request(c, title, offset=3, **times):
    times = times or {"lunch": "12:15"}
    today = tz.today_local()
    return meals.create(c, st.get_admin_user(c, "encoder@test.local"), title=title,
                        day=(today + timedelta(days=offset)).isoformat(), venue="Training hall", pax=18,
                        special_request="No nuts", wanted=set(times), times=times, today=today - timedelta(days=10))


def titles(response):
    assert response.status_code == 200
    return [card["title"] for card in response.context["cards"]]


def test_mixed_order_counts_once_per_relevant_filter_and_keeps_history(admin, conn):
    staff = st.get_admin_user(conn, "admin@test.local")
    briefing = make_request(conn, "Briefing", 0, am_snack="09:30", lunch="12:15", pm_snack="15:00")
    meals.tag(conn, briefing["id"], "am_snack", "requested", staff)
    future = make_request(conn, "Tomorrow", 1)
    meals.tag(conn, future["id"], "lunch", "requested", staff)
    overdue = make_request(conn, "Missed update", -2)
    meals.tag(conn, overdue["id"], "lunch", "requested", staff)
    make_request(conn, "Last week", -5)
    page = admin.get("/meals")
    assert titles(page) == ["Briefing", "Tomorrow", "Missed update", "Last week"]
    assert page.context["counts"] == dict(all=4, order=1, delivery=2, withdrawn=0)
    assert page.text.index("9:30 AM") < page.text.index("12:15 PM")
    assert titles(admin.get("/meals?status=order")) == ["Briefing"]
    assert titles(admin.get("/meals?status=delivery")) == ["Briefing", "Missed update"]
    meals.tag(conn, overdue["id"], "lunch", "not_delivered", staff)
    assert titles(admin.get("/meals?status=delivery")) == ["Briefing"]
    assert "Not delivered" in admin.get("/meals").text


def test_room_only_queue_waits_for_approval_and_links_to_exact_order(admin, conn):
    assert "No meal requests yet" in admin.get("/meals").text
    room = book(conn, approve=False, title="Planning")
    rid = room["id"]
    page = admin.get("/meals")
    assert titles(page) == ["Planning"]
    assert "No meal requests yet" not in page.text and "Waiting for room approval" in page.text
    assert f'href="/rooms/meals/{rid}"' in page.text and "Manage room order" not in page.text
    assert not titles(admin.get("/meals?status=order"))
    rooms.approve(conn, rid, "admin@test.local")
    page = admin.get("/meals?status=order")
    assert titles(page) == ["Planning"]
    day = room["day"]
    url = f"/rooms/meals?from={day}&to={day}&show=all#r{rid}"
    assert url.replace("&", "&amp;") in page.text
    assert f'id="r{rid}"' in admin.get(url).text
    for item in rm.get_form(conn, rid)["wanted"]:
        rm.tag(conn, rid, item["meal"], "requested", "admin")
    assert not titles(admin.get("/meals?status=order"))
    assert not titles(admin.get("/meals?status=delivery"))


def test_only_withdrawn_orders_get_supplier_reminder(admin, conn):
    owner = st.get_admin_user(conn, "encoder@test.local")
    staff = st.get_admin_user(conn, "admin@test.local")
    request = make_request(conn, "Field day", breakfast="07:30", lunch="12:00", pm_snack="15:00")
    meals.tag(conn, request["id"], "pm_snack", "cancelled", staff, "No supplier needed")
    meals.tag(conn, request["id"], "lunch", "requested", staff)
    meals.withdraw(conn, request["id"], owner)
    room = book(conn, approve=False, title="Room day")
    rooms.withdraw(conn, room["id"], owner["id"])
    page = admin.get("/meals?status=withdrawn")
    assert set(titles(page)) == {"Field day", "Room day"}
    assert page.context["counts"] == dict(all=2, order=0, delivery=0, withdrawn=2)
    assert [card["supplier"] for card in page.context["cards"]] == [["Lunch"], []]
    assert "Cancel Lunch with the supplier" in page.text and "Manage room order" not in page.text


def test_search_is_scoped_to_section_and_preserves_filtered_counts(viewer, admin, conn):
    request = make_request(conn, "Budget <review> & planning")
    make_request(conn, "Orientation")
    assert viewer.get("/meals?status=order&q=budget").status_code == 403
    for q in ("BUDGET hall", "encoder review", request["ref_code"], "review & planning"):
        page = admin.get("/meals", params={"status": "unexpected", "q": q})
        assert page.context["selected"] == "all" and page.context["counts"]["all"] == 1
        assert "Budget &lt;review&gt; &amp; planning" in page.text and "Orientation" not in page.text
    page = admin.get("/meals?status=withdrawn&q=budget")
    assert not titles(page) and "No matching requests" in page.text
    assert page.context["counts"]["order"] == 1
    assert not titles(admin.get("/meals?q=nuts"))

"""A guest's private status page and the actions it offers."""
from datetime import timedelta

import rooms
import rooms_meals
import tzutil as tz
from tests.test_rooms_guest_pages import conn, submit


def test_review_changed_before_withdrawal(client, conn):
    path = submit(client, conn).split("?")[0]
    initial = client.get(path)
    rid = initial.context["r"]["id"]
    pending = initial.context["review"]
    assert client.post(path + "/withdraw").status_code == 409
    rooms.approve(conn, rid, "admin@test.local")
    changed = client.post(path + "/withdraw", data={"reviewed": pending})
    assert changed.status_code == 409 and "Nothing was withdrawn" in changed.text
    assert "Withdraw booking" in changed.text and "admin@test.local" not in changed.text
    approved = changed.context["review"]
    rooms_meals.save_form(conn, rid, "guest", pax=5, special_request="", wanted={"lunch"}, times={"lunch": "12:00"})
    changed = client.post(path + "/withdraw", data={"reviewed": approved})
    assert changed.status_code == 409 and "meal request" in changed.text
    assert rooms.get_reservation(conn, rid)["status"] == "approved"
    reviewed = changed.context["review"]
    done = client.post(path + "/withdraw", data={"reviewed": reviewed, "reason": "Private comment"})
    assert done.status_code == 200 and "Reservation withdrawn" in done.text
    assert "Private comment" not in done.text and "admin@test.local" not in done.text
    assert "by the Administrative Section → Withdrawn" in done.context["timeline"]
    assert " by " not in done.context["timeline"].split("Withdrawn ")[1]
    assert not conn.execute("SELECT 1 FROM room_reservation_slot WHERE is_approved=1").fetchone()
    assert [i["status"] for i in rooms_meals.get_form(conn, rid)["items"] if i["wanted"]] == ["cancelled"]
    assert client.post(path + "/withdraw", data={"reviewed": reviewed}).status_code == 409


def test_past_date_is_read_only_even_with_an_old_form(client, conn):
    path = submit(client, conn).split("?")[0]
    page = client.get(path)
    rid = page.context["r"]["id"]
    conn.execute("UPDATE room_reservation SET day=? WHERE id=?", ((tz.today_local() - timedelta(days=1)).isoformat(), rid))
    conn.commit()
    result = client.post(path + "/withdraw", data={"reviewed": page.context["review"]})
    assert result.status_code == 409 and "This date has passed" in result.text
    assert "/withdraw" not in result.text and "/meals" not in result.text
    assert rooms.get_reservation(conn, rid)["status"] == "requested"


def test_old_confirmation_links_and_invalid_suggestions(client, conn):
    path = submit(client, conn, email="", phone="09171234567").split("?")[0]
    page = client.get(path + "?done=withdrawn&err=untrusted")
    assert "manifest.webmanifest" not in page.text
    assert "manifest.webmanifest" not in client.get("/room/t/invalid").text
    assert "untrusted" not in page.text and "was withdrawn" not in page.text
    assert "no-store" in page.headers["cache-control"] and "noindex" in page.headers["x-robots-tag"]
    rid = page.context["r"]["id"]
    assert rooms.get_reservation(conn, rid)["ext_email_verified_at"] is None
    rooms.decline(conn, rid, "admin@test.local", "Unavailable")
    stale = client.post(path + "/withdraw", data={"reviewed": page.context["review"]})
    assert stale.status_code == 409 and "admin@test.local" not in stale.text
    page = client.get(path + "?new=1")
    assert "Request sent." not in page.text and "Request declined" in page.text
    offer = page.context["offers"][0]
    ids = ",".join(map(str, offer["slot_ids"]))
    for slots in (ids + ",oops", "9" * 5000, "99999"):
        response = client.post(path + "/take", data={"day": offer["day"], "slots": slots})
        assert response.status_code == 409 and 'role="alert"' in response.text
    assert conn.execute("SELECT count(*) FROM room_reservation").fetchone()[0] == 1

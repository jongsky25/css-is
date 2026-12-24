"""Review, privacy and stale-state handling on a room approver's email link."""
import pytest
import rooms
from tests.test_rooms_notify_pages import _admin_account_is_in_the_section, ask, conn, day, link, sid, uid


def preview(client, conn, res, action="approve"):
    page = client.get(link(res["id"], uid(conn, "admin@test.local"), action))
    assert page.status_code == 200
    return page, {key: page.context[key] for key in ("token", "action", "reviewed")}


def test_link_is_private_and_never_reappears_after_a_decision(client, conn):
    res = ask(conn)
    page, form = preview(client, conn, res)
    result = client.post(f"/rooms/decide/{res['id']}", data=form)
    assert result.status_code == 200 and res["ref_code"] in result.text
    again = client.get(link(res["id"], uid(conn, "admin@test.local")))
    invalid = client.get(f"/rooms/decide/{res['id']}?token=wrong")
    assert res["title"] not in invalid.text and res["ref_code"] not in invalid.text
    for response in (page, result, again, invalid):
        assert "no-store" in response.headers["cache-control"]
        assert response.headers["referrer-policy"] == "no-referrer"
        assert "noindex" in response.headers["x-robots-tag"]
        assert "manifest.webmanifest" not in response.text
        if response is not page:
            assert form["token"] not in response.text and 'id="rd-form"' not in response.text


@pytest.mark.parametrize("action", ["approve", "decline"])
def test_moved_request_needs_fresh_review(client, conn, action):
    res = ask(conn)
    _, form = preview(client, conn, res, action)
    path = f"/rooms/decide/{res['id']}"
    rooms.request_move(conn, res["id"], day(conn, 4), {"id": res["requester_user_id"], "username": "encoder@test.local"})
    for reviewed in ("", form["reviewed"]):
        result = client.post(path, data={**form, "note": "Please check", "reviewed": reviewed})
        assert result.status_code == 400 and "Nothing was saved" in result.text
        assert "Please check" in result.text and result.context["reviewed"] != form["reviewed"]
        assert rooms.get_reservation(conn, res["id"])["status"] == "requested"
    assert client.post(path, data={**form, "reviewed": result.context["reviewed"], "note": "Checked"}).status_code == 200
    assert rooms.get_reservation(conn, res["id"])["status"] == ("approved" if action == "approve" else "declined")


def test_conflict_does_not_offer_approval_or_disclose_the_other_meeting(client, conn):
    res = ask(conn)
    other = ask(conn, "viewer@test.local", title="Confidential review")
    page, form = preview(client, conn, res)
    assert "1 other request overlaps" in page.text
    rooms.approve(conn, other["id"], "admin@test.local")
    path = f"/rooms/decide/{res['id']}"
    conflict = client.post(path, data={**form, "note": "Approved"})
    assert conflict.status_code == 400
    for response in (conflict, client.get(link(res["id"], uid(conn, "admin@test.local")))):
        assert "Another booking holds these hours" in response.text
        assert 'value="approve"' not in response.text and 'value="decline"' in response.text
        assert other["title"] not in response.text and other["ref_code"] not in response.text
        assert "Approved" not in response.text
    assert rooms.get_reservation(conn, res["id"])["status"] == "requested"


def test_closed_room_and_released_request(client, conn):
    res = ask(conn)
    rooms.add_block(conn, "admin@test.local", day(conn), [sid(conn, 9)], "Private closure details")
    page, form = preview(client, conn, res, "decline")
    assert "room is closed" in page.text and 'value="approve"' not in page.text
    assert "Private closure details" not in page.text
    rooms.withdraw(conn, res["id"], res["requester_user_id"])
    stale = client.post(f"/rooms/decide/{res['id']}", data={**form, "note": "Too late"})
    assert stale.status_code == 200 and "Request withdrawn" in stale.text
    assert "Too late" not in stale.text and 'id="rd-form"' not in stale.text


def test_approving_a_move_releases_only_the_previous_hours(client, conn):
    res = ask(conn)
    rooms.approve(conn, res["id"], "admin@test.local")
    move = rooms.request_move(conn, res["id"], day(conn, 4),
                              {"id": res["requester_user_id"], "username": "encoder@test.local"})
    page, form = preview(client, conn, move)
    assert "Approving releases the original booking" in page.text
    assert rooms.get_reservation(conn, res["id"])["status"] == "approved"
    saved = client.post(f"/rooms/decide/{move['id']}", data=form)
    assert "Approved" in saved.text
    assert rooms.get_reservation(conn, res["id"])["status"] == "withdrawn"
    assert rooms.get_reservation(conn, move["id"])["status"] == "approved"

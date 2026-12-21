"""UX Insights (December 2026): menu destinations nobody opened in 30 days. The owner chose
to keep them under a collapsed "More tools" heading at the end of their group. In the
menu that is Room closures and three travel tools, all for the Administrative Section's
room and travel staff; the other rarely used pages were never menu items."""
from __future__ import annotations


class _RoomStaff:
    role = "viewer"
    room_approver = True


def test_rarely_used_items_sit_under_more_tools_at_the_end(app_mod):
    seen = set()
    for g in app_mod.nav_groups_for(_RoomStaff()):
        more = [sec for sec in g["sections"] if sec.get("more")]
        everyday = {it["key"] for sec in g["sections"] if not sec.get("more") for it in sec["items"]}
        assert len(more) <= 1
        if more:
            assert g["sections"][-1] is more[0] and more[0]["name"] == "More tools"
            assert everyday and not everyday & app_mod.NAV_MORE_TOOLS, g["name"]
            seen |= {it["key"] for it in more[0]["items"]}
    assert seen == {"rooms_blocks", "travel_verify", "travel_receive", "travel_admin"}


def test_more_tools_is_collapsed_except_on_its_own_pages(app_mod, viewer):
    from tests.conftest import in_the_directory
    from tests.test_rooms_approval import ADMIN_UNIT
    with in_the_directory(app_mod, "viewer@test.local", path=ADMIN_UNIT):
        home = viewer.get("/").text
        # Office and Travel, each in the desktop and the phone menu: all closed
        assert home.count('<details class="msec-more" >') == 4
        assert 'href="/rooms/blocks"' in home
        verify = viewer.get("/travel/verify")
        assert verify.status_code == 200
        assert verify.text.count('<details class="msec-more" open>') == 2  # Travel's opens on its own page
        assert verify.text.count('<details class="msec-more" >') == 2      # Office's stays closed
    index = app_mod.search_index_for(_RoomStaff())
    assert any(e["url"] == "/rooms/blocks" for e in index)             # search still finds it

"""The same local roster controls on Office calendar and the Home calendar tab."""
import pytest
from playwright.sync_api import expect

import storage as st
from tests.conftest import in_the_directory
from tests.test_document_guidance_browser import browser  # noqa: F401
from tests.test_rooms_pages import conn  # noqa: F401
from tests.test_rooms_guidance_browser import room_page as calendar_page, room_writes


@pytest.fixture()
def roster(app_mod, calendar_page):
    page, state, db, _ = calendar_page
    with in_the_directory(app_mod, "viewer@test.local", "encoder@test.local"):
        me, other = [st.get_admin_user(db, f"{name}@test.local")["id"] for name in ("viewer", "encoder")]
        entries = []
        try:
            for i in range(5):
                entries.append(st.cal_create(db, f"Roster meeting {i}", "2026-10-21",
                                             people=[me], audience="bureau"))
            entries.append(st.cal_create(db, "Shared briefing", "2026-10-20", audience="bureau"))
            entries.append(st.cal_create(db, "Field visit", "2026-10-20", people=[other], audience="bureau"))
            page.set_viewport_size({"width": 320, "height": 760})
            page.add_init_script("localStorage.theme='contrast'")
            yield page, str(me), str(other)
            assert not room_writes(state)
        finally:
            for eid in entries:
                st.cal_delete(db, eid)


def test_people_focus_keeps_shared_events_and_follows_resize(roster):
    page, me, _ = roster
    page.goto("/calendar?view=week&day=2026-10-20")
    picker = page.locator("[data-roster-filter]")
    picker.select_option(me)
    day = page.locator(".cal-pwd").nth(2)
    day.locator("summary").click()
    expect(day.locator("li:visible")).to_have_count(1)
    expect(day.locator(".cal-more")).to_have_text("+2 more")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({"width": 1366, "height": 900})
    expect(page.locator(".cal-pw-sec .cal-pw-row:visible")).to_have_count(1)
    expect(page.locator(".cal-pw-band")).to_contain_text("Shared briefing")
    overflow = page.locator(".cal-people-week .cal-more")
    expect(overflow).to_have_css("grid-column-start", "4")
    assert "day=2026-10-21" in overflow.get_attribute("href")
    picker.select_option("")
    expect(page.locator(".cal-pw-sec .cal-pw-row:visible")).to_have_count(2)


def test_timeline_week_counts_and_grid_quick_add_on_home(roster):
    page, me, other = roster
    page.goto("/?view=calendar&layout=timeline&day=2026-10-20")
    weeks = page.locator(".cal-weeks")
    expect(weeks).to_be_visible()
    expect(weeks.locator(".cal-week-event:visible")).to_have_count(7)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("[data-roster-filter]").select_option(other)
    expect(weeks.locator("[data-week-count]").first).to_have_text("2 items")
    events = weeks.locator(".cal-week-event:visible")
    expect(events.locator("strong")).to_have_text(["Field visit", "Shared briefing"])
    expect(events.locator("small")).to_have_text(["LF-encoder", "Shared event"])
    page.locator('[data-mode="grid"]').click()
    expect(weeks).to_be_hidden()
    expect(page.locator(".cal-tl-row[data-uid]:visible")).to_have_count(1)
    page.locator('.cal-tl-row:visible [data-date="2026-10-22"].cal-tl-cell').click()
    expect(page.locator("#cal-quick [data-start]")).to_have_value("2026-10-22")
    expect(page.locator(f'#cal-quick input[name="people"][value="{other}"]')).to_have_count(1)
    page.keyboard.press("Escape")
    page.locator("[data-roster-filter]").select_option(me)
    overflow = page.locator(".cal-timeline .cal-more")
    expect(overflow).to_have_css("grid-column-start", "4")
    assert "view=calendar" in overflow.get_attribute("href") and "day=2026-10-21" in overflow.get_attribute("href")
    page.locator('[data-mode="weeks"]').click()
    expect(weeks.locator("[data-week-count]").first).to_have_text("6 items")
    expect(weeks.locator(".cal-week-event:visible")).to_have_count(6)

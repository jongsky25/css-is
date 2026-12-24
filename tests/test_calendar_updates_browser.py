"""Calendar updates are a single read. Filter them locally without losing the other rows."""
from datetime import timedelta

from playwright.sync_api import expect

import storage as st
import tzutil as tz
from tests.test_calendar_entry_pages import conn  # noqa: F401
from tests.test_document_guidance_browser import browser  # noqa: F401
from tests.test_rooms_guidance_browser import room_page  # noqa: F401


def populate(c):
    uid = st.get_admin_user(c, "viewer@test.local")["id"]
    st.cal_mark_seen(c, uid)
    day = (tz.today_local() + timedelta(days=1)).isoformat()

    def create(title, start):
        return st.cal_create(c, title, day, start_time=start, audience="bureau",
                             people=[(uid, "attending")], by="editor@sample.test")

    moved = create("Planning", "08:30")
    st.cal_mark_seen(c, uid)
    st.cal_update(c, moved, start_time="14:00")
    create("Orientation", "09:00")
    st.cal_cancel(c, create("Field visit", "15:00"))
    return uid, moved


def test_filter_by_kind_without_another_read(room_page):
    page, state, c, context = room_page
    uid, moved = populate(c)
    reads = []
    page.on("request", lambda req: reads.append(req.url) if req.url.endswith("/calendar/updates") else None)
    page.set_viewport_size({"width": 320, "height": 690})
    page.goto("/calendar/updates", timeout=90000)
    page.evaluate("""() => {
        document.documentElement.dataset.textscale = 'lg';
        document.documentElement.dataset.theme = 'contrast';
    }""")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not st.cal_unseen_for_user(c, uid)
    rows = page.locator(".cu-list a:visible")
    expect(rows).to_have_count(3)
    expect(rows.first).to_contain_text("Orientation")
    for kind, title in [("cancelled", "Field visit"), ("new", "Orientation"), ("changed", "Planning")]:
        button = page.locator(f'[data-filter="{kind}"]')
        button.press("Enter")
        expect(button).to_have_attribute("aria-pressed", "true")
        expect(rows).to_have_count(1)
        expect(rows).to_contain_text(title)
        expect(page.locator("#cu-count")).to_have_text("Showing 1 of 3 updates.")
    expect(rows).to_have_attribute("href", f"/calendar/entries/{moved}")
    expect(rows).to_contain_text("Previously 08:30")
    assert "14:00" in rows.inner_text()
    page.locator('[data-filter="all"]').click()
    expect(rows).to_have_count(3)
    assert len(reads) == 1
    page.reload()
    expect(page.get_by_role("heading", name="You're all caught up.")).to_be_visible()
    expect(page.get_by_role("link", name="Open my calendar")).to_have_attribute("href", "/calendar?scope=mine")


def test_all_events_stay_available_without_script(room_page):
    page, state, c, context = room_page
    populate(c)
    context.new_cdp_session(page).send("Emulation.setScriptExecutionDisabled", {"value": True})
    page.goto("/calendar/updates", timeout=90000)
    expect(page.locator(".cu-list a:visible")).to_have_count(3)
    expect(page.locator(".cu-filters")).to_be_hidden()

"""Door display setup with real HTTP redirects and synthetic accounts."""
from playwright.sync_api import expect

import rooms
from conftest import in_the_directory
from tests.test_rooms_display import conn
from tests.test_rooms_guidance_browser import browser, room_page, room_writes


def test_preview_before_saving_and_copy_fallback(room_page, app_mod):
    page, state, c, context = room_page
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    page.set_viewport_size({"width": 320, "height": 690})
    with in_the_directory(app_mod, "viewer@test.local", path="DISPLAY/ADMIN"):
        page.goto("/rooms/display-setup")
        address = page.locator("#ds-url")
        expect(address).to_be_hidden()
        expect(page.locator(".ds-address img")).to_be_hidden()
        expect(page.locator(".ds-header a").first).to_have_attribute("href", "/rooms/display")
        expect(page.locator(".ds-titled")).to_be_visible()
        page.get_by_role("radio", name="Show meeting titles").press("ArrowDown")
        expect(page.locator(".ds-titled")).to_be_hidden()
        expect(page.locator(".ds-reserved")).to_be_visible()
        expect(page.locator(".ds-unsaved")).to_be_visible()
        assert rooms.display_titles_on(c) and not room_writes(state)
        page.get_by_role("button", name="Save privacy").press("Enter")
        expect(page.locator(".ds-page .flash")).to_contain_text("Privacy saved")
        expect(page.locator("#ds-private")).to_be_checked()
        expect(page.locator(".ds-unsaved")).to_be_hidden()
        assert not rooms.display_titles_on(c)
        page.locator(".ds-address summary").press("Enter")
        expect(address).to_be_visible()
        expect(page.locator(".ds-address img")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert address.input_value().endswith("/rooms/display/" + rooms.display_token(c))
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value: {
            writeText: async value => { window.copied = value; }
        }})""")
        copy = page.get_by_role("button", name="Copy address")
        copy.click()
        expect(page.locator("#ds-result")).to_contain_text("Address copied")
        assert page.evaluate("window.copied") == address.input_value()
        page.evaluate("() => { navigator.clipboard.writeText = async () => { throw new Error('denied'); }; }")
        copy.click()
        expect(page.locator("#ds-result")).to_contain_text("manually")
        expect(address).to_be_focused()
        assert address.evaluate("el => el.selectionStart === 0 && el.selectionEnd === el.value.length")
        assert room_writes(state) == ["/rooms/display-setup"]


def test_replacing_address_requires_explicit_action_without_scripts(room_page, app_mod):
    page, state, c, context = room_page
    page.set_viewport_size({"width": 390, "height": 844})
    context.new_cdp_session(page).send("Emulation.setScriptExecutionDisabled", {"value": True})
    with in_the_directory(app_mod, "viewer@test.local", path="DISPLAY/ADMIN"):
        page.goto("/rooms/display-setup")
        old = rooms.display_token(c, create=False)
        page.locator(".ds-address summary").click()
        expect(page.locator("#ds-url")).to_be_visible()
        expect(page.locator("#ds-copy")).to_be_hidden()
        page.locator("#ds-private").check()
        page.get_by_role("button", name="Save privacy").click()
        expect(page.locator(".ds-page .flash")).to_contain_text("Privacy saved")
        reset = page.locator(".ds-reset")
        expect(reset.locator("button")).to_be_hidden()
        reset.locator("summary").press("Enter")
        expect(reset).to_contain_text("reconnect every screen")
        assert rooms.display_token_ok(c, old) and room_writes(state) == ["/rooms/display-setup"]
        reset.get_by_role("button", name="Make a new address").click()
        expect(page.locator(".ds-page .flash")).to_contain_text("Reconnect each screen")
        expect(page.locator("#ds-url")).to_be_hidden()
        assert not rooms.display_token_ok(c, old)
        assert not rooms.display_titles_on(c)
        assert room_writes(state) == ["/rooms/display-setup"] * 2

"""Guest links and A4 output on the Administrative Section's QR poster."""
from urllib.parse import urlsplit

import pymupdf
from playwright.sync_api import expect

import rooms
from tests.test_appearance_browser import page_for, seasonal_browser
from tests.test_rooms_guest_pages import _admin_account_is_in_the_section, conn

POSTER = "http://testserver/rooms/poster"


def test_keyboard_print_and_copy_the_public_form(seasonal_browser, admin, client, conn, monkeypatch):
    base = "https://office.example.invalid"
    original = rooms.display_token(conn, create=False)
    monkeypatch.setenv("CSS_BASE_URL", base)
    context, page = page_for(seasonal_browser, admin, viewport={"width": 390, "height": 844})
    context.add_init_script("""
        localStorage.css_tour_optout = '1';
        window.print = () => { window.printCalled = true; };
        Object.defineProperty(navigator, 'clipboard', {value: {
          writeText: async text => { window.copied = text; }
        }});
    """)
    try:
        page.goto(POSTER)
        guest = page.get_by_role("link", name="Open guest form")
        expect(guest).to_have_attribute("href", base + "/room")
        assert "Request the conference room" in client.get(urlsplit(guest.get_attribute("href")).path).text
        page.get_by_role("button", name="Print or save PDF").press("Enter")
        assert page.evaluate("window.printCalled")
        copy = page.get_by_role("button", name="Copy guest link")
        copy.press("Enter")
        expect(page.locator(".qp-status")).to_have_text("Guest link copied.")
        assert page.evaluate("window.copied") == base + "/room"
        page.evaluate("() => { navigator.clipboard.writeText = async () => { throw Error('denied'); }; }")
        copy.click()
        expect(page.locator(".qp-status")).to_contain_text("selected address")
        assert page.evaluate("window.getSelection().toString()") == base + "/room"
        assert rooms.display_token(conn, create=False) == original
    finally:
        context.close()


def test_large_text_and_long_address_print_only_the_poster_on_one_a4(seasonal_browser, admin, conn, monkeypatch):
    base = "https://" + "office-" * 8 + "rooms." + "front-desk." * 6 + "example.invalid"
    monkeypatch.setenv("CSS_BASE_URL", base)
    context, page = page_for(seasonal_browser, admin, viewport={"width": 320, "height": 690})
    context.add_init_script("localStorage.css_tour_optout='1';localStorage.textscale='lg';localStorage.theme='contrast'")
    try:
        page.goto(POSTER)
        page.locator(".qp-header summary").press("Enter")
        expect(page.locator(".rm-tabs")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.evaluate("""() => {
          document.documentElement.dataset.season = 'halloween';
          document.querySelector('#maincontent').insertAdjacentHTML('afterbegin', '<aside>Account notice</aside>');
        }""")
        pdf = page.pdf(prefer_css_page_size=True, print_background=True)
        with pymupdf.open(stream=pdf, filetype="pdf") as document:
            assert len(document) == 1
            sheet = document[0]
            assert abs(sheet.rect.width - 595) < 1 and abs(sheet.rect.height - 842) < 1
            text = " ".join(sheet.get_text().split())
            assert "Scan to request the room" in text and "Administrative Section" in text
            assert f"{rooms.MEAL_LEAD_DAYS} calendar days" in text
            for label in ("Account notice", "Copy guest link", "Room links", "Halloween", "@test.local"):
                assert label not in text
            assert {link["uri"] for link in sheet.get_links()} == {base + "/room"}
            assert sheet.get_images()
    finally:
        context.close()


def test_no_scripts_keeps_the_guest_address_and_print_instructions(seasonal_browser, admin, conn):
    context, page = page_for(seasonal_browser, admin, java_script_enabled=False)
    try:
        page.goto(POSTER)
        expect(page.locator("#qp-print")).to_be_hidden()
        expect(page.locator("#qp-copy")).to_be_hidden()
        expect(page.get_by_text("Use your browser’s Print command.")).to_be_visible()
        expect(page.locator(".qp-url a")).to_be_visible()
        expect(page.locator(".qp-code img")).to_be_visible()
    finally:
        context.close()

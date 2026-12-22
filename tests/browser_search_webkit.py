"""Explicit Linux WebKit checks for search. Run with the isolated test launcher."""
import pytest
from playwright.sync_api import sync_playwright

from tests.test_meals import conn
from tests.test_search_journey import (
    test_desktop_native_form_and_category_recovery,
    test_phone_shortcut_to_record_and_back,
)
from tests.test_search_navigation import test_phone_destinations_and_long_document_title
from tests.test_search_outcomes_browser import test_mobile_search_outcomes
from tests.test_search_page_intent import (
    test_mobile_navigation_before_ask,
    test_phone_reports_attendance_and_bookings,
    test_phone_roster_and_room_questions,
    test_phone_tracking_travel_and_schedules,
    test_taglish_home_keeps_original_query_and_ask_option,
)
from tests.test_search_profiles import profiles, test_phone_profile_choices
from tests.test_search_recovery import directory, test_mobile_recovery_does_not_search_ahead
from tests.test_search_rules import deadlines, test_phone_shortcuts_and_inline_question_without_ai


@pytest.fixture(scope="module")
def grid_browser():
    with sync_playwright() as playwright:
        browser = playwright.webkit.launch(executable_path=playwright.webkit.executable_path)
        yield browser
        browser.close()

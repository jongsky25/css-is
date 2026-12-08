"""Run the shared mobile beach journey in the WebKit release job."""
from test_office_floor_browser import check_beach_landmarks_in_mobile_fullscreen, office_server


def test_kayak_remains_visible_offshore(office_server):
    check_beach_landmarks_in_mobile_fullscreen(office_server, "webkit")

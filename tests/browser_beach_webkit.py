"""Run shared Office floor mobile journeys in the WebKit release job."""
from test_office_floor_browser import (check_beach_landmarks_in_mobile_fullscreen, check_character_motion,
                                       check_companion_conversation, check_companion_interests,
                                       check_floor_idle_gestures, check_garden_guide, check_garden_reception,
                                       check_group_meeting, check_office_camera_glide, check_office_desk_work, check_office_machine_visits,
                                       check_office_exercise_mats, check_office_light, check_office_me, check_office_pantry,
                                       check_office_people, check_office_people_keyboard, check_office_places,
                                       check_office_reading, check_office_tv_rally, check_office_window,
                                       check_walker_redirect, office_server)
from test_office_gym import check_gym_phone, gym_server


def test_beach_strolls(office_server, monkeypatch):
    from test_office_floor_browser import check_beach_strolls

    check_beach_strolls(office_server, monkeypatch, "webkit")


def test_beach_stops_and_boarding(office_server, monkeypatch):
    from test_office_floor_browser import check_beach_stops_and_boarding

    check_beach_stops_and_boarding(office_server, monkeypatch, "webkit")


def test_kayak_remains_visible_offshore(office_server):
    check_beach_landmarks_in_mobile_fullscreen(office_server, "webkit")


def test_beach_spacing(office_server, monkeypatch, tmp_path):
    from test_office_floor_browser import check_beach_spacing

    check_beach_spacing(office_server, monkeypatch, tmp_path, "webkit")


def test_gym_stations_on_phone(gym_server):
    check_gym_phone(gym_server, "webkit")


def test_four_floor_spacing(office_server, monkeypatch, tmp_path):
    from test_office_floor_browser import check_four_floor_spacing

    check_four_floor_spacing(office_server, monkeypatch, tmp_path, "webkit")


def test_walking_positions_and_redirect(office_server, monkeypatch):
    check_walker_redirect(office_server, monkeypatch, "webkit")


def test_floor_idle_gestures(office_server, monkeypatch):
    check_floor_idle_gestures(office_server, monkeypatch, "webkit")


def test_character_motion(office_server, monkeypatch):
    check_character_motion(office_server, monkeypatch, "webkit")


def test_office_light(office_server, monkeypatch):
    check_office_light(office_server, monkeypatch, "webkit")


def test_companion_conversation_and_passing_wave(office_server, monkeypatch):
    check_companion_conversation(office_server, monkeypatch, "webkit")


def test_group_meeting(office_server, monkeypatch):
    check_group_meeting(office_server, monkeypatch, "webkit")


def test_office_pantry_breaks(office_server, monkeypatch):
    check_office_pantry(office_server, monkeypatch, "webkit")


def test_office_desk_work(office_server, monkeypatch):
    check_office_desk_work(office_server, monkeypatch, "webkit")


def test_office_machine_visits(office_server, monkeypatch):
    check_office_machine_visits(office_server, monkeypatch, "webkit")


def test_office_camera_glide(office_server, monkeypatch):
    check_office_camera_glide(office_server, monkeypatch, "webkit")


def test_office_me(office_server, monkeypatch):
    check_office_me(office_server, monkeypatch, "webkit")


def test_office_people(office_server, monkeypatch):
    check_office_people(office_server, monkeypatch, "webkit")


def test_office_people_keyboard(office_server, monkeypatch):
    check_office_people_keyboard(office_server, monkeypatch, "webkit")


def test_garden_spacing(office_server, monkeypatch, tmp_path):
    from test_office_floor_browser import check_garden_spacing

    check_garden_spacing(office_server, monkeypatch, tmp_path, "webkit")


def test_garden_studio(office_server, monkeypatch):
    from test_office_floor_browser import check_garden_studio

    check_garden_studio(office_server, monkeypatch, "webkit")


def test_office_places(office_server, monkeypatch):
    check_office_places(office_server, monkeypatch, "webkit")


def test_office_window(office_server, monkeypatch):
    check_office_window(office_server, monkeypatch, "webkit")


def test_office_exercise_mats(office_server, monkeypatch):
    check_office_exercise_mats(office_server, monkeypatch, "webkit")


def test_office_tv_rally(office_server, monkeypatch):
    check_office_tv_rally(office_server, monkeypatch, "webkit")


def test_office_reading(office_server, monkeypatch):
    check_office_reading(office_server, monkeypatch, "webkit")


def test_office_companion_interests(office_server, monkeypatch):
    check_companion_interests(office_server, monkeypatch, "webkit")


def test_garden_guide(office_server, monkeypatch):
    check_garden_guide(office_server, monkeypatch, "webkit")


def test_garden_reception(office_server, monkeypatch):
    check_garden_reception(office_server, monkeypatch, "webkit")

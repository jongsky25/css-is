"""Section calendar colours: chosen by section heads, first come, first served, and
always clearly different from each other (docs/ORG_RESTRUCTURE_ASSESSMENT.md)."""
from __future__ import annotations

import itertools
import pathlib
import re

import pytest

import calendar_tones as ct
import storage as st

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_every_pair_of_colours_looks_clearly_different(theme):
    for a, b in itertools.combinations(ct.TONES, 2):
        d = ct.distance(ct.PALETTE[a][theme], ct.PALETTE[b][theme])
        assert d >= ct.MIN_DISTANCE, (theme, a, b, round(d))


def test_there_is_a_colour_for_the_bureau_and_all_ten_sections():
    assert len(ct.TONES) >= 11


def test_the_default_scheme_gives_every_unit_its_own_colour_with_one_to_spare():
    scheme = ct.DEFAULT_SCHEME
    assert set(scheme) == {"BUREAU", "MSU", "AU"} | {f"S{n}" for n in range(1, 11)}
    assert len(set(scheme.values())) == len(scheme) and set(scheme.values()) < set(ct.TONES)
    for a, b in (("S1", "S2"), ("S3", "S4"), ("S5", "S6"), ("S7", "S8"), ("S9", "S10")):   # the two sections of a division
        for theme in ("light", "dark"):
            assert ct.distance(ct.PALETTE[scheme[a]][theme], ct.PALETTE[scheme[b]][theme]) >= 40, (a, b, theme)


def test_word_marks_of_different_colours_are_never_confused():
    marks = [v["highlight"] for v in ct.PALETTE.values() if v["highlight"]]
    assert len(marks) == len(set(marks))
    for a, b in itertools.combinations(ct.TONES, 2):
        assert ct.distance(ct.PALETTE[a]["ref"], ct.PALETTE[b]["ref"]) > 30, (a, b)
    assert all(ct.nearest_tone(ct.PALETTE[t]["ref"], 20) == t for t in ct.TONES)


def test_the_stylesheets_draw_every_colour_in_every_theme():
    css = (ROOT / "static/css/calendar.css").read_text()
    schedule = (ROOT / "static/css/calendar-schedule.css").read_text()
    themes = re.split(r":root\[data-theme=", css.split(".cal-bar")[0])
    assert len(themes) == 3                                   # light, dark, contrast
    for t in ct.TONES:
        for block in themes:
            assert f"--cal-{t}:" in block and f"--cal-{t}-bg:" in block, t
        assert ct.PALETTE[t]["light"].lower() in themes[0].lower(), t
        assert ct.PALETTE[t]["dark"].lower() in themes[1].lower(), t
        for sel in (".cal-item", ".cal-unit-key", ".cal-unit", ".cal-mdots i"):
            assert f'{sel}[data-tone="{t}"]' in css, (sel, t)
        assert f"[data-tone={t}]" in schedule, t


@pytest.fixture()
def sections(app_mod):
    conn = st.connect(app_mod.DB)
    st.init_db(conn)
    st.set_setting(conn, ct.SETTING, "{}")

    def unit(name, path):
        return conn.execute("INSERT INTO org_unit(name, short_name, level, path) VALUES (?,?,?,?)",
                            (name, path.rsplit("/", 1)[-1], "section", path)).lastrowid

    def head(key, org):
        rp = conn.execute("INSERT INTO resource_person(name, is_internal, org_unit_id, designation) "
                          "VALUES (?,1,?,'Section Head')", (f"CT {key}", org)).lastrowid
        uid = st.create_admin_user(conn, f"ct-{key}@test.local", "x", "y", "section_manager", rp_id=rp)
        return {"id": uid, "username": f"ct-{key}@test.local", "role": "section_manager"}

    s7, s8 = unit("Section 7 Local Health Planning", "CT/S7"), unit("Section 8 Local Health Financing", "CT/S8")
    out = {"conn": conn, "s7": s7, "s8": s8, "head7": head("h7", s7), "head8": head("h8", s8)}
    conn.commit()
    yield out
    conn.close()


def test_first_come_first_served(sections):
    conn = sections["conn"]
    assert ct.choose(conn, sections["head7"], sections["s7"], "pink") == "pink"
    with pytest.raises(ValueError, match="already Section 7"):
        ct.choose(conn, sections["head8"], sections["s8"], "pink")
    ct.choose(conn, sections["head8"], sections["s8"], "lime")
    assert ct.registry(conn)[sections["s7"]] == "pink" and ct.registry(conn)[sections["s8"]] == "lime"


def test_changing_and_releasing_frees_the_old_colour(sections):
    conn = sections["conn"]
    ct.choose(conn, sections["head7"], sections["s7"], "pink")
    ct.choose(conn, sections["head7"], sections["s7"], "red")
    ct.choose(conn, sections["head8"], sections["s8"], "pink")           # pink is free again
    ct.release(conn, sections["head8"], sections["s8"])
    assert sections["s8"] not in ct.registry(conn) and ct.holders(conn)["red"] == sections["s7"]
    assert ct.effective(conn)[sections["s8"]] == "teal"                  # back on Section 8's default


def test_only_that_sections_head_or_an_admin_may_choose(sections):
    conn = sections["conn"]
    with pytest.raises(PermissionError):
        ct.choose(conn, sections["head8"], sections["s7"], "pink")
    with pytest.raises(ValueError):
        ct.choose(conn, sections["head7"], sections["s7"], "beige")
    admin = {"id": 0, "username": "admin@test.local", "role": "admin"}
    ct.choose(conn, admin, sections["s7"], "maroon")
    assert ct.registry(conn)[sections["s7"]] == "maroon"


def test_section_number_mentions_follow_the_chosen_colour(sections):
    conn = sections["conn"]
    ct.choose(conn, sections["head7"], sections["s7"], "pink")
    assert ct.section_number_tones(conn)[7] == "pink"


def test_the_colours_page_lists_every_colour_and_lets_an_admin_choose(admin, sections):
    page = admin.get("/calendar/colours")
    assert page.status_code == 200 and all(ct.PALETTE[t]["label"] in page.text for t in ct.TONES)
    r = admin.post("/calendar/colours", data={"unit_id": str(sections["s7"]), "tone": "lime"})
    assert r.status_code == 200 and "Section 7 Local Health Planning</strong> now uses Lime." in r.text
    r = admin.post("/calendar/colours", data={"unit_id": str(sections["s8"]), "tone": "lime"})
    assert r.status_code == 409 and "already" in r.text


def test_a_viewer_cannot_choose_for_a_section(viewer, sections):
    r = viewer.post("/calendar/colours", data={"unit_id": str(sections["s7"]), "tone": "lime"})
    assert r.status_code == 403


# ---------------------------------------------------------- the default scheme ---

def test_a_unit_has_its_default_colour_before_anyone_chooses(sections, viewer):
    conn = sections["conn"]
    eff = ct.effective(conn)
    assert eff[sections["s7"]] == "magenta" and eff[sections["s8"]] == "teal"
    assert sections["s7"] not in ct.registry(conn)                        # nothing was written
    assert len(set(eff.values())) == len(eff)                            # no two units share a colour
    assert ct.section_number_tones(conn)[7] == "magenta" and ct.holders(conn)["teal"] == sections["s8"]
    st.cal_create(conn, "CALEP Default colour", "2026-10-20", audience="bureau", owner_org_id=sections["s8"])
    try:
        assert 'data-tone="teal"' in viewer.get("/calendar?day=2026-10-20").text
    finally:
        for (i,) in conn.execute("SELECT id FROM calendar_entry WHERE title='CALEP Default colour'").fetchall():
            st.cal_delete(conn, i)
        conn.commit()


def test_a_choice_wins_and_a_displaced_default_moves_to_a_free_colour(sections, admin):
    conn = sections["conn"]
    boss = st.get_admin_user(conn, "admin@test.local")
    with pytest.raises(ValueError, match="already"):                     # a head cannot take another unit's default
        ct.choose(conn, sections["head7"], sections["s7"], "teal")
    ct.choose(conn, boss, sections["s7"], "teal")                        # an administrator can reassign it
    eff = ct.effective(conn)
    assert eff[sections["s7"]] == "teal" and eff[sections["s8"]] not in ("teal", None)
    assert len(set(eff.values())) == len(eff)
    ct.choose(conn, sections["head8"], sections["s8"], "magenta")        # now nobody's default-in-use
    with pytest.raises(ValueError, match="already"):                     # a chosen colour is never taken, even by an admin
        ct.choose(conn, boss, sections["s7"], "magenta")


def test_the_page_marks_defaults_and_offers_a_way_back(admin, sections):
    html = admin.get("/calendar/colours").text
    assert "(default)" in html and "Navy" in html and "Olive" in html and "Teal" in html
    r = admin.post("/calendar/colours", data={"unit_id": str(sections["s7"]), "tone": "lime"})
    assert r.status_code == 200 and "Back to the default colour" in r.text
    r = admin.post("/calendar/colours", data={"unit_id": str(sections["s7"]), "tone": "release"})
    assert r.status_code == 200 and ct.effective(sections["conn"])[sections["s7"]] == "magenta"


def test_word_reference_and_read_only_directory(viewer, sections):
    html = viewer.get("/calendar/colours").text
    assert 'name="tone"' not in html and 'action="/calendar/colours"' not in html
    for mark in ("Turquoise highlight", "Bright Green highlight", "Violet highlight",
                 "Dark Blue highlight", "Dark Yellow highlight", "Pink highlight"):
        assert mark in html
    for tone in ("orange", "pink", "lime"):
        assert "#" + ct.PALETTE[tone]["ref"].upper() in html


def test_section_head_only_gets_their_editor_and_free_colours(client, sections):
    import auth
    from tests.conftest import session_token

    client.cookies.set(auth.COOKIE_NAME, session_token(sections["head7"]))
    html = client.get("/calendar/colours").text
    assert html.count('name="unit_id"') == 1
    assert f'name="unit_id" value="{sections["s7"]}"' in html
    assert 'value="teal"' not in html and 'value="pink"' in html
    assert html.index("Section 7 Local Health Planning") < html.index("Section 8 Local Health Financing")

    # Another section takes the free colour between opening the page and saving.
    ct.choose(sections["conn"], sections["head8"], sections["s8"], "pink")
    response = client.post("/calendar/colours", data={"unit_id": sections["s7"], "tone": "pink"})
    assert response.status_code == 409 and 'role="alert"' in response.text
    assert 'value="pink"' not in response.text and "Review Section 7" in response.text
    assert sections["s7"] not in ct.registry(sections["conn"])

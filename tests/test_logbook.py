"""Monthly scanned logbook (Spot Feedback #230): one Drive folder per month, an Admin Unit member assigned."""
from __future__ import annotations
from datetime import date
from pathlib import Path

import pytest

import gdocs_relay as gr
import logbook
import storage as st
from conftest import join_admin_section

ROOT = Path(__file__).resolve().parents[1]
MEMBER = "encoder@test.local"
FORM = {"Content-Type": "application/x-www-form-urlencoded"}


class FakeRelay(gr.Relay):
    def __init__(self):
        self.calls = []

    def logbook_folder(self, **kw):
        self.calls.append(kw)
        return gr.RelayResult(True, {"ok": True, "folder_id": "F" + kw["month"],
                                     "url": "https://drive.google.com/drive/folders/F" + kw["month"], "count": 0})


@pytest.fixture()
def conn(app_mod):
    c = st.connect(app_mod.DB); st.init_db(c)
    yield c
    c.execute("DELETE FROM logbook_month"); c.commit(); c.close()


@pytest.fixture()
def unit(conn):
    uid = conn.execute("SELECT id FROM admin_user WHERE username=?", (MEMBER,)).fetchone()[0]
    join_admin_section(conn, uid)
    yield uid
    conn.execute("UPDATE admin_user SET rp_id=NULL WHERE id=?", (uid,)); conn.commit()


@pytest.fixture()
def relay(monkeypatch, conn):
    monkeypatch.setenv(gr.ENV_URL, "https://script.google.com/macros/s/x/exec"); monkeypatch.setenv(gr.ENV_SECRET, "s")
    r = FakeRelay()
    monkeypatch.setattr(gr, "get_relay", lambda: r)
    st.set_setting(conn, "travel.relay_version", "5"); conn.commit()
    yield r
    st.set_setting(conn, "travel.relay_version", "0"); conn.commit()


def form(client, path, **data):
    from urllib.parse import urlencode
    return client.post(path, content=urlencode(data), headers=FORM, follow_redirects=False)


def test_months_and_labels():
    assert logbook.shift("2026-12", 1) == "2027-01" and logbook.shift("2027-01", -1) == "2026-12"
    assert logbook.label("2026-12") == "December 2026" and logbook.folder_name("2027-02") == "2027-02 February"
    with pytest.raises(logbook.LogbookError):
        logbook.check_month("2027-06", date(2026, 12, 4))              # more than two months ahead
    with pytest.raises(logbook.LogbookError):
        logbook.check_month("2026-13", date(2026, 12, 4))


def test_everyone_sees_the_months_but_only_the_admin_unit_assigns(viewer, encoder, conn, unit, relay):
    page = viewer.get("/logbook")
    assert page.status_code == 200 and "Logbook" in page.text and "Choose a person" not in page.text
    month = logbook.month_of(date.today())
    assert form(viewer, f"/logbook/{month}/assign", assignee_id=str(unit)).status_code == 403
    r = form(encoder, f"/logbook/{month}/assign", assignee_id=str(unit))
    assert r.status_code == 303 and "ok=" in r.headers["location"]
    row = logbook.get(conn, month)
    assert row["assignee_id"] == unit and row["folder_url"].endswith("F" + month)
    call = relay.calls[-1]
    assert call["month"] == month and call["name"] == logbook.folder_name(month)
    assert "Open folder" in viewer.get("/logbook").text                # every account sees the folder link


def test_only_admin_unit_members_can_be_assigned(encoder, viewer, conn, unit, relay):
    month = logbook.month_of(date.today())
    other = conn.execute("SELECT id FROM admin_user WHERE username<>? LIMIT 1", (MEMBER,)).fetchone()[0]
    r = form(encoder, f"/logbook/{month}/assign", assignee_id=str(other))
    assert "err=" in r.headers["location"] and logbook.get(conn, month) is None
    assert relay.calls == []


def test_without_script_version_5_the_assignment_is_kept_and_the_page_says_so(encoder, conn, unit, relay):
    st.set_setting(conn, "travel.relay_version", "4"); conn.commit()
    month = logbook.month_of(date.today())
    r = form(encoder, f"/logbook/{month}/assign", assignee_id=str(unit))
    assert "err=" in r.headers["location"] and "version 5" in encoder.get(r.headers["location"]).text
    assert logbook.get(conn, month)["assignee_id"] == unit and not logbook.get(conn, month)["folder_url"]
    assert relay.calls == []


def test_the_assignee_marks_it_scanned_and_is_reminded_until_then(viewer, encoder, conn, unit, relay):
    month = logbook.month_of(date.today())
    form(encoder, f"/logbook/{month}/assign", assignee_id=str(unit))
    end = date(int(month[:4]), int(month[5:]), 28)
    assert logbook.bell_rows(conn, unit, end)[0]["text"] == f"Scan the logbook for {logbook.label(month)}"
    assert logbook.bell_rows(conn, unit, end.replace(day=2)) == []          # not before the 25th of the month
    assert form(viewer, f"/logbook/{month}/scanned").status_code == 403      # not theirs to mark
    assert form(encoder, f"/logbook/{month}/scanned").status_code == 303
    assert logbook.get(conn, month)["scanned_by"] == unit and logbook.bell_rows(conn, unit, end) == []
    form(encoder, f"/logbook/{month}/scanned", undo="1")
    assert logbook.get(conn, month)["scanned_at"] is None


def test_the_editors_are_the_assignee_and_the_admin_unit(conn, unit):
    conn.execute("UPDATE resource_person SET email='encoder@doh.gov.ph' WHERE id=(SELECT rp_id FROM admin_user WHERE id=?)",
                 (unit,)); conn.commit()
    editors, readers = logbook.access_lists(conn, unit)
    assert editors[0] == "encoder@doh.gov.ph"
    assert all(a.endswith("@doh.gov.ph") for a in readers)


def test_the_relay_script_has_the_logbook_action():
    src = (ROOT / "apps_script" / "travel_docs.gs").read_text()
    assert "case 'logbook_folder'" in src and "version: 5" in src and "function logbookFolder_" in src
    assert gr.LOGBOOK_VERSION == 5

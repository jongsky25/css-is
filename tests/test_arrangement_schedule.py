"""The on-screen schedule follows the viewer. Annex C covers the bureau."""
from datetime import date
from io import BytesIO
from urllib.parse import parse_qs, urlsplit

from openpyxl import load_workbook
from pypdf import PdfReader

import storage as st
from tests.test_work_arrangement import _approved, _at, _client_for_id, _open, sept, wa_org


SCHEDULE = "/work-arrangement/schedule"


def test_schedule_and_annex_periods(app_mod, sept, monkeypatch):
    conn, staff = sept["conn"], sept["staff"]
    first, second = _open(), _open(1)
    _approved(sept, staff[0])
    st.create_work_arrangement(conn, staff[1], first, "CWW", 2, note="Pending note")
    _approved(sept, staff[2], "REG", None, ps=second)
    _at(monkeypatch, date(2026, 9, 3))
    st.set_work_arrangement_noawa(conn, staff[3], "On study leave", sept["admin"])
    chief = _client_for_id(app_mod, sept["chief"])
    page = chief.get(SCHEDULE).text
    assert "WA-Test DivChief" not in page and "Pending note" in page
    assert "2 of 6" in page and "Bureau-wide" in page
    assert "Fewest on-site" in page and 'class="ws-tag"' not in page
    assert page.index("Selected period") < page.index("Next period") < page.index("Whole month")
    for ext in ("pdf", "xlsx"):
        for query in (f"period={first}", f"period={second}", "month=2026-09"):
            assert f'href="/work-arrangement/annex-c.{ext}?{query}"' in page
    later = chief.get(SCHEDULE, params={"period": second}).text
    assert f"annex-c.pdf?period={first}" not in later
    assert f"annex-c.pdf?period={second}" in later and ">Current</a>" in later

    labels = [st.work_arrangement_period_label(ps) for ps in (first, second)]
    workbook = load_workbook(BytesIO(chief.get("/work-arrangement/annex-c.xlsx?month=2026-09").content))
    assert workbook.sheetnames == labels
    rows = {row[1]: row[4:6] for row in workbook.active.values}
    assert "WA-Test DivChief" in rows
    assert rows["WA-Test Staff0"] == ("WFH", "Friday WFH")
    assert rows["WA-Test Staff1"] == (None, None)
    assert rows["WA-Test Staff3"] == ("No AWA", "On study leave")
    assert any(row[1] == "WA-Test Staff2" and row[4] == "REG" for row in workbook[labels[1]].values)
    pdf = PdfReader(BytesIO(chief.get("/work-arrangement/annex-c.pdf?month=2026-09").content))
    text = "\n".join(page.extract_text() for page in pdf.pages)
    assert all(label in text for label in labels)
    assert "On study leave" in text and "Friday WFH" in text and "Pending note" not in text


def test_reopening_and_period_navigation(app_mod, sept):
    chief = _client_for_id(app_mod, sept["chief"])
    ps = st.work_arrangement_period()
    st.set_work_arrangement_reopen(sept["conn"], ps, sept["admin"]["id"])
    html = chief.get(SCHEDULE, params={"period": ps}).text
    assert "Filing reopened" in html and "Filing closed" not in html
    for key in ("2026-09-13", "9999-12-16", "invalid"):
        response = chief.get(SCHEDULE, params={"period": key}, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"] == SCHEDULE


def test_admin_returns_to_selected_roster_on_success_and_error(app_mod, sept):
    admin = _client_for_id(app_mod, sept["admin"]["id"])
    ps, current = _open(1), st.work_arrangement_period()
    uid = sept["staff"][0]
    past = admin.get(SCHEDULE, params={"period": st.work_arrangement_prev_period(current)}).text
    assert "Manage No AWA" in past and 'class="ws-tag"' not in past

    def post(suffix, remark, feedback):
        response = admin.post("/work-arrangement/no-awa" + suffix, data={
            "user_id": uid, "back": f"{SCHEDULE}?period={ps}", "remark": remark,
        }, follow_redirects=False)
        url = urlsplit(response.headers["location"])
        assert response.status_code == 303 and url.path == SCHEDULE and url.fragment == "ws-roster"
        params = parse_qs(url.query)
        assert params["period"] == [ps] and feedback in params
        html = admin.get(response.headers["location"]).text
        assert st.work_arrangement_period_label(ps) in html
        assert f'class="flash {feedback}"' in html
        return html

    assert "Say why" in post("", " ", "err")
    assert "On leave" in post("", "On leave", "ok")
    assert st.get_work_arrangement_noawa(sept["conn"], uid, current)
    assert "No AWA removed" in post("/remove", "", "ok")
    assert not st.get_work_arrangement_noawa(sept["conn"], uid, ps)

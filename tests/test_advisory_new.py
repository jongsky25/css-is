"""Increment 2 of docs/ADVISORY_SLIDES_PLAN.md: the New advisory flow, with a fake relay (no network)."""
import base64
import json
import re
import uuid
from datetime import date, timedelta
from html import unescape

import pytest

import advisory_new as new_flow
import advisory_workflow as aw
import gdocs_relay
import storage as st
from tests.conftest import ROLE_USERS

def _png():
    from PIL import Image, ImageDraw
    import io
    img = Image.new("RGB", (320, 453), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 320, 70], fill=(20, 60, 140)); d.rectangle([20, 110, 300, 130], fill=(200, 200, 200))
    d.rectangle([20, 150, 260, 165], fill=(220, 220, 220)); d.rectangle([220, 360, 300, 440], fill=(0, 0, 0))
    buf = io.BytesIO(); img.save(buf, "PNG"); return buf.getvalue()


PNG = _png()


class FakeRelay:
    def __init__(self):
        self.calls, self.fail_create = [], None

    def __call__(self, action, **fields):
        self.calls.append((action, fields))
        if action == "advisory_info":
            return gdocs_relay.RelayResult(True, data={"variants": [
                {"variant": n, "slide_id": f"s{n}", "placeholders": ["number", "title"],
                 "png_b64": base64.b64encode(PNG).decode()} for n in (1, 2, 3)]})
        if action == "advisory_create":
            if self.fail_create:
                return gdocs_relay.RelayResult(False, error=self.fail_create)
            n = fields["request_id"].split("-")[1]
            return gdocs_relay.RelayResult(True, data={"id": f"SLIDES{n:0>20}", "url": f"https://docs.google.com/presentation/d/x{n}/edit",
                                                       "name": fields["title"], "version": "2", "unfilled": ["venue"], "qr": "placed"})
        if action == "advisory_access":
            return gdocs_relay.RelayResult(True, data={"changed": []})
        if action == "advisory_fill":
            return gdocs_relay.RelayResult(True, data={"id": fields["file_id"], "body": "placed", "version": "3"})
        return gdocs_relay.RelayResult(False, error="unknown_action")

    def shared(self):
        return [f for a, f in self.calls if a == "advisory_access"]

    def created(self):
        return [f for a, f in self.calls if a == "advisory_create"]


@pytest.fixture
def flow(manager, db_path, monkeypatch):
    c = st.connect(db_path)
    user = st.get_admin_user(c, ROLE_USERS["section_manager"])
    division = st.add_org_unit(c, "Health Systems Division", "division", "NEWADV/HSD", "HSD")
    section = st.add_org_unit(c, "Equity Section", "section", "NEWADV/HSD/EQ", "EQ")
    me = st.add_rp(c, "Mara Manager", True, section, email="mara@doh.gov.ph")
    mate = st.add_rp(c, "Sam Section", True, section, email="sam@doh.gov.ph")
    st.add_rp(c, "Old Staff", True, section, email="gone@doh.gov.ph")
    c.execute("UPDATE resource_person SET archived_at='2026-01-01' WHERE email='gone@doh.gov.ph'")
    st.add_rp(c, "Outside Person", False, section, email="out@example.com")
    c.execute("UPDATE admin_user SET rp_id=? WHERE id=?", (me, user["id"]))
    viewer = st.get_admin_user(c, ROLE_USERS["viewer"])
    c.execute("UPDATE admin_user SET rp_id=? WHERE id=?", (mate, viewer["id"]))
    day = (date.today() + timedelta(days=20)).isoformat()
    ev = st.create_event(c, "JOAS Batch 2", day, venue="Manila", created_by=user["username"], lead_org_id=section)
    st.set_setting(c, "documents.enabled", "1"); st.set_setting(c, "work.enabled", "1"); c.commit()
    relay = FakeRelay()
    monkeypatch.setenv(gdocs_relay.ENV_URL, "https://relay.example.invalid/exec")
    monkeypatch.setenv(gdocs_relay.ENV_SECRET, "test-secret")
    monkeypatch.setattr(gdocs_relay, "call", relay)
    import mailer
    monkeypatch.setattr(mailer, "send", lambda *a, **k: pytest.fail("No email may be sent"))
    yield {"c": c, "user": user, "division": division, "section": section, "ev": ev, "relay": relay, "day": day}
    c.close()


def hidden(page):
    return {n: unescape(v) for n, v in re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)">', page.text)}


def details_form(page, **over):
    data = hidden(page)
    data.update({"title": "JOAS Batch 2 confirmation", "dates": "Dec 15-17, 2026", "venue": "Manila", "message": "",
                 "attention": "LHSD Chiefs", "contact": "June, loc 1308", "link": "", "variant": "2",
                 "audience": "internal", "external": ""})
    data.update(over)
    return data


def test_register_offers_new_advisory_and_explains_the_steps(flow, manager):
    page = manager.get("/advisories")
    assert page.status_code == 200
    assert 'href="/advisories/new"' in page.text and "How advisories work" in page.text
    assert "No advisories yet." in page.text


def test_step_one_shows_three_choices_and_finds_my_activities(flow, manager, encoder):
    page = manager.get("/advisories/new")
    for text in ("An activity already in Office Connect", "A new activity", "Not about an activity"):
        assert text in page.text
    listing = manager.get("/advisories/new?pick=activity&q=joas")
    assert "JOAS Batch 2" in listing.text and f"event={flow['ev']['event_token']}" in listing.text
    assert "No activity you manage" in manager.get("/advisories/new?pick=activity&q=nothing-like-this").text
    assert "JOAS Batch 2" not in encoder.get("/advisories/new?pick=activity").text


def test_activity_advisory_is_created_with_a_slides_file_shared_with_the_section(flow, manager, viewer):
    c, ev = flow["c"], flow["ev"]
    page = manager.get(f"/advisories/new/details?kind=activity&event={ev['event_token']}")
    assert page.status_code == 200
    assert 'value="JOAS Batch 2"' in page.text and "/advisories/designs/1.png" in page.text
    assert f'<option value="{flow["division"]}" selected' in page.text          # owning division guessed from my section
    data = details_form(page)
    st.create_admin_user(c, "pat@doh.gov.ph", "h", "s", "viewer", active=True)
    st.create_admin_user(c, "kim@gmail.com", "h", "s", "viewer", active=True)
    st.create_admin_user(c, "left@doh.gov.ph", "h", "s", "viewer", active=False); c.commit()
    made = manager.post("/advisories/new", data=data, follow_redirects=False)
    assert made.status_code == 303 and made.headers["location"].endswith("?made=1")
    record = aw.for_event(c, ev["id"])
    assert record["kind"] == "activity" and record["section_id"] == flow["section"]
    assert re.fullmatch(r"\d{4}-\d{4}-\d{3}", record["number"])
    sent = flow["relay"].created()[0]
    assert sent["variant"] == 2 and sent["fields"]["number"] == record["number"]
    assert sent["editors"] == ["mara@doh.gov.ph", "sam@doh.gov.ph"]             # no archived or outside people
    assert sent["fields"]["link"].endswith(f"/e/{ev['event_token']}") and "qr_png_b64" in sent
    # Owner decision (Dec 1, 2026): right after it is made, every office account can view the file.
    access = flow["relay"].shared()[-1]
    assert access["editors"] == sent["editors"]
    assert access["readers"] == ["pat@doh.gov.ph"]                              # not gmail, not inactive, not editors twice
    stored = c.execute("SELECT slides_json FROM advisory_record WHERE id=?", (record["id"],)).fetchone()[0]
    assert '"everyone":1' in stored.replace(" ", "")
    home = manager.get(made.headers["location"])
    assert "Open in Google Slides" in home.text and "Advisory created" in home.text
    assert "left empty: venue" in home.text and 'aria-current="step">Draft' in home.text
    # replaying the same form returns the same advisory; no second number or file
    assert manager.post("/advisories/new", data=data, follow_redirects=False).headers["location"].startswith(
        made.headers["location"].split("?")[0])
    assert c.execute("SELECT COUNT(*) FROM advisory_record").fetchone()[0] == 1
    assert len(flow["relay"].created()) == 1
    # a section member can open it; the activity entry and a second start go to the same advisory
    assert viewer.get(made.headers["location"].split("?")[0]).status_code == 200
    assert manager.get(f"/activities/{ev['event_token']}/advisory/draft", follow_redirects=False).headers["location"] == \
        made.headers["location"].split("?")[0]
    again = manager.get(f"/advisories/new/details?kind=activity&event={ev['event_token']}", follow_redirects=False)
    assert again.status_code == 303
    # Dec 2, 2026: everyone involved hears that a draft was started; here that is the section mate (Sam).
    notices = c.execute("SELECT kind,user_id FROM document_notice").fetchall()
    sam = c.execute("SELECT id FROM admin_user WHERE rp_id=(SELECT id FROM resource_person WHERE email='sam@doh.gov.ph')").fetchone()[0]
    assert [tuple(n) for n in notices] == [("advisory_fyi:created", sam)]


def test_general_advisory_needs_no_activity_and_appears_in_the_register(flow, manager, admin, encoder):
    page = manager.get("/advisories/new/details?kind=general")
    assert "A general advisory" in page.text and 'name="dates"' not in page.text
    made = manager.post("/advisories/new", data=details_form(page, title="Office closed on Friday", link=""),
                        follow_redirects=False)
    aid = int(made.headers["location"].split("/")[2].split("?")[0])
    record = flow["c"].execute("SELECT kind,event_id FROM advisory_record WHERE id=?", (aid,)).fetchone()
    assert tuple(record) == ("general", None)
    assert "qr_png_b64" not in flow["relay"].created()[0]                       # no link, no QR
    register = manager.get("/advisories")
    assert "Office closed on Friday" in register.text and "General" in register.text
    # Owner decision (Dec 1, 2026): everyone signed in can view drafts, read-only.
    assert f"/advisories/{aid}" in encoder.get("/advisories").text
    page = encoder.get(f"/advisories/{aid}")
    assert page.status_code == 200 and "Office closed on Friday" in page.text and "Draft details" in page.text
    assert "Open in Google Slides" not in page.text and "Send to Division Chief" not in page.text
    # Viewing grants nothing else: every action is still refused.
    for path, data in ((f"/advisories/{aid}/send", {"operation_key": str(uuid.uuid4())}),
                       (f"/advisories/{aid}/access", {}), (f"/advisories/{aid}/slides", {}),
                       (f"/advisories/{aid}/actions", {"action": "cancel", "reason": "x", "expected_revision": "1",
                                                     "operation_key": str(uuid.uuid4())})):
        assert encoder.post(path, data=data, follow_redirects=False).status_code in (403, 404, 409, 422)
    assert flow["c"].execute("SELECT status FROM document d JOIN advisory_record a ON a.document_id=d.id WHERE a.id=?",
                             (aid,)).fetchone()[0] == "draft"
    assert admin.get(f"/advisories/{aid}").status_code == 200                   # the Super Administrator sees all


def test_new_activity_is_made_together_with_its_advisory(flow, manager):
    c = flow["c"]
    page = manager.get("/advisories/new/details?kind=new_activity")
    assert "Organizing section" in page.text
    bad = manager.post("/advisories/new", data=details_form(page, activity_date="", section_id=str(flow["section"]),
                                                             title="Planning workshop"), follow_redirects=False)
    assert bad.status_code == 422 and "Choose the date" in bad.text and 'value="Planning workshop"' in bad.text
    made = manager.post("/advisories/new", data=details_form(page, activity_date=flow["day"], section_id=str(flow["section"]),
                                                             title="Planning workshop"), follow_redirects=False)
    assert made.status_code == 303
    ev = c.execute("SELECT id,title,lead_org_id FROM event WHERE title='Planning workshop'").fetchone()
    assert ev is not None and ev[2] == flow["section"]
    assert aw.for_event(c, ev[0])["kind"] == "activity"


def test_mistakes_keep_what_was_typed_and_say_how_to_fix_them(flow, manager):
    page = manager.get("/advisories/new/details?kind=general")
    cases = [({"title": ""}, "Give the advisory a title"),
             ({"audience": "both", "external": ""}, "Add at least one outside email address"),
             ({"audience": "internal", "external": "a@example.org"}, "chose office staff only"),
             ({"audience": "both", "external": "not-an-email"}, '"not-an-email" is not an email address'),
             ({"link": "www.example.org"}, "should start with https://"),
             ({"variant": "9"}, "Choose a design")]
    for over, message in cases:
        reply = manager.post("/advisories/new", data=details_form(page, message="Keep my words", **over), follow_redirects=False)
        assert reply.status_code == 422, over
        assert message in unescape(reply.text) and "Keep my words" in reply.text
        assert "Go to it" in reply.text
    assert flow["c"].execute("SELECT COUNT(*) FROM advisory_record").fetchone()[0] == 0


def test_an_older_file_offers_share_with_everyone_to_its_preparer(flow, manager, encoder):
    page = manager.get("/advisories/new/details?kind=general")
    aid = manager.post("/advisories/new", data=details_form(page), follow_redirects=False).headers["location"].split("/")[2].split("?")[0]
    c = flow["c"]                                                               # as if made before Dec 1, 2026
    info = c.execute("SELECT slides_json FROM advisory_record WHERE id=?", (aid,)).fetchone()[0]
    c.execute("UPDATE advisory_record SET slides_json=? WHERE id=?", (info.replace('"everyone":1', '"old":1'), aid)); c.commit()
    assert "Share with everyone" in manager.get(f"/advisories/{aid}").text
    assert "Share with everyone" not in encoder.get(f"/advisories/{aid}").text
    before = len(flow["relay"].shared())
    assert manager.post(f"/advisories/{aid}/access", follow_redirects=False).headers["location"] == f"/advisories/{aid}"
    assert len(flow["relay"].shared()) == before + 1
    assert "Share with everyone" not in manager.get(f"/advisories/{aid}").text


def test_relay_failure_leaves_a_try_again_button_that_makes_one_file(flow, manager, viewer):
    flow["relay"].fail_create = "unreachable"
    page = manager.get("/advisories/new/details?kind=general")
    made = manager.post("/advisories/new", data=details_form(page), follow_redirects=False)
    assert made.headers["location"].endswith("?made=0")
    home = manager.get(made.headers["location"])
    assert "Google Slides could not be reached" in home.text and "Try again" in home.text
    aid = made.headers["location"].split("/")[2].split("?")[0]
    flow["relay"].fail_create = None
    assert manager.post(f"/advisories/{aid}/slides", follow_redirects=False).headers["location"].endswith("?made=1")
    assert manager.post(f"/advisories/{aid}/slides", follow_redirects=False).status_code == 303
    assert len([1 for f in flow["relay"].created()]) == 2                       # one failure, then one success
    assert len({f["request_id"] for f in flow["relay"].created()}) == 1         # same request id on retry
    assert "Open in Google Slides" in manager.get(f"/advisories/{aid}").text


def test_switched_off_relay_explains_itself_and_keeps_the_old_editor(flow, manager, monkeypatch):
    monkeypatch.delenv(gdocs_relay.ENV_URL)
    assert "not switched on yet" in manager.get("/advisories/new").text
    page = manager.get("/advisories/new/details?kind=general")
    assert "fieldset disabled" in page.text
    reply = manager.post("/advisories/new", data=details_form(page), follow_redirects=False)
    assert reply.status_code == 422
    legacy = manager.get(f"/activities/{flow['ev']['event_token']}/advisory/draft", follow_redirects=False)
    assert legacy.status_code == 200


def test_numbers_continue_the_day_count_across_old_and_new_records(flow):
    c = flow["c"]
    day = date(2026, 11, 24)
    c.execute("INSERT INTO event_advisory(event_id,number,seq_date,seq,headline,created_by,created_at,updated_by,updated_at) "
              "VALUES (?,?,?,?,?,?,?,?,?)", (flow["ev"]["id"], "2026-1124-004", day.isoformat(), 4, "Old", "x", "t", "x", "t"))
    assert new_flow._reserve_number(c, day) == "2026-1124-005"


def test_designs_are_labelled_and_a_blank_one_offers_fill_in_my_text(flow, manager, encoder):
    page = manager.get("/advisories/new/details?kind=general")
    assert "Blank layout: your text is added in the middle to start" in page.text   # the fake designs lack {{message}}
    data = details_form(page)
    data["message"] = "Bring your ID."
    made = manager.post("/advisories/new", data=data, follow_redirects=False)
    aid = made.headers["location"].split("/")[2].split("?")[0]
    sent = flow["relay"].created()[-1]
    assert "Bring your ID." in sent["body_text"] and not sent["body_text"].startswith(data["title"])  # title has a space
    home = manager.get(f"/advisories/{aid}")
    assert "Fill in my text" in home.text                                        # the fake relay is older: no body placed
    assert "Fill in my text" not in encoder.get(f"/advisories/{aid}").text
    assert encoder.post(f"/advisories/{aid}/fill", follow_redirects=False).status_code == 404
    done = manager.post(f"/advisories/{aid}/fill", follow_redirects=False)
    assert done.status_code == 303 and done.headers["location"].endswith("?filled=1")
    assert [f["body_text"] for a, f in flow["relay"].calls if a == "advisory_fill"] == [sent["body_text"]]
    after = manager.get(done.headers["location"])
    assert "Your text was added to the slide" in after.text and "Fill in my text" not in after.text


def test_details_can_be_edited_and_the_slide_made_again(flow, manager, encoder):
    """Spot feedback #232: after starting, the preparer can change the details and make the slide again,
    keeping the same advisory and number; others cannot."""
    page = manager.get("/advisories/new/details?kind=general")
    made = manager.post("/advisories/new", data=details_form(page), follow_redirects=False)
    aid = made.headers["location"].split("/")[2].split("?")[0]
    c = flow["c"]
    first = c.execute("SELECT slides_file_id,number FROM advisory_record WHERE id=?", (aid,)).fetchone()
    home = manager.get(f"/advisories/{aid}").text
    assert "Edit details or make the slide again" in home
    assert "Edit details or make the slide again" not in encoder.get(f"/advisories/{aid}").text
    assert encoder.get(f"/advisories/{aid}/details").status_code == 404
    form = manager.get(f"/advisories/{aid}/details")
    assert form.status_code == 200 and "Save and make the slide again" in form.text
    saved = manager.post(f"/advisories/{aid}/details", data={"title": "Office closed on Monday", "message": "New text.",
                                                             "variant": "2", "then": "save"}, follow_redirects=False)
    assert saved.headers["location"].endswith("?saved=1")
    stored = json.loads(c.execute("SELECT details_json FROM advisory_record WHERE id=?", (aid,)).fetchone()[0])
    assert stored["title"] == "Office closed on Monday" and stored["message"] == "New text." and stored["variant"] == 2
    assert stored["audience"] == "internal"                                         # who it goes to is unchanged
    assert len(flow["relay"].created()) == 1                                         # saving alone makes no file
    bad = manager.post(f"/advisories/{aid}/details", data={"title": "", "then": "save"})
    assert bad.status_code == 422 and "Give the advisory a title." in bad.text
    again = manager.post(f"/advisories/{aid}/details", data={"title": "Office closed on Monday", "message": "New text.",
                                                             "variant": "2", "then": "remake"}, follow_redirects=False)
    assert again.headers["location"].startswith(f"/advisories/{aid}?remade=1")
    remade = flow["relay"].created()[-1]
    assert remade["request_id"] == f"advisory-{aid}-remake-1" and remade["fields"]["number"] == first[1]
    assert remade["title"].endswith("Office closed on Monday")
    now = c.execute("SELECT slides_file_id,number,slides_json FROM advisory_record WHERE id=?", (aid,)).fetchone()
    assert now[1] == first[1] and json.loads(now[2])["remakes"] == 1 and len(json.loads(now[2])["earlier"]) == 1
    assert "Earlier Google Slides files (1)" in manager.get(f"/advisories/{aid}").text

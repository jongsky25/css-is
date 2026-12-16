"""Version 10.60 (owner decisions, Dec 2, 2026): every design starts with the advisory's text, the
Division Chief and Director are named and can comment from the start, and everyone involved is emailed
at every step. Fake relay, no network or mail."""
import json

import pytest

import advisory_new as new_flow
import advisory_review as review
import advisory_slides as slides
import advisory_workflow as aw
import documents as d
import documents_notify
import documents_permissions as p
import storage as st
from documents_storage import rows
from tests.test_advisory_send import ready, send, act, FILE  # noqa: F401  (fixture)

STORED = {"title": "Office closed", "dates": "Dec 8", "venue": "", "attention": "All staff",
          "message": "The office is closed for the holiday.", "contact": "Mara, local 1308", "link": ""}


def notices(c, aid):
    doc = aw.for_document(c, c.execute("SELECT document_id FROM advisory_record WHERE id=?", (aid,)).fetchone()[0])
    return [(k, u) for k, u in c.execute("SELECT kind,user_id FROM document_notice WHERE document_id=? ORDER BY id",
                                         (doc["document_id"],))]


def test_body_text_holds_only_what_the_design_has_no_space_for():
    text = new_flow.body_text(STORED, "", {"number", "title"})
    assert text.split("\n\n") == ["Dec 8", "ATTENTION: All staff", "The office is closed for the holiday.",
                                  "For queries or concerns: Mara, local 1308"]
    assert new_flow.body_text(STORED, "https://x.example", set(slides.TEXT_PLACEHOLDERS)) == ""
    assert new_flow.fills_in(["number", "title", "message"]) and not new_flow.fills_in(["number"])


def test_create_sends_the_starting_text_for_a_blank_design(ready):
    c, u, _ = ready
    c.execute("INSERT INTO advisory_template_cache VALUES (2,'s2',?,NULL,'2026-12-02T08:00:00')", (json.dumps(["number"]),))
    c.commit()
    form = {"kind": "general", "operation_key": "6f1c0e43-0a6b-4c43-9a6e-0d5b3f4a1a11", "title": "Blank design notice",
            "dates": "", "venue": "", "message": "Read this.", "attention": "", "contact": "", "link": "",
            "audience": "internal", "external": "", "variant": "2",
            "unit_id": str(c.execute("SELECT unit_id FROM advisory_record").fetchone()[0])}
    aid = new_flow.start(c, u["author"], form, variants=[{"variant": 1}, {"variant": 2}])
    seen = {}

    def create(**kwargs):
        seen.update(kwargs)
        return slides.Outcome(True, value=slides.Created(id="SLIDESFILE00000000000002", url="u", name="n", version="1",
                                                         body="placed"))
    info = new_flow.make_file(c, u["author"], aid, create=create)
    assert seen["body_text"] == "Blank design notice\n\nRead this." and info["body"] == "placed"


def test_fill_in_my_text_for_a_file_made_without_it(ready):
    c, u, aid = ready
    c.execute("INSERT INTO advisory_template_cache VALUES (1,'s1',?,NULL,'2026-12-02T08:00:00')", (json.dumps(["number"]),))
    c.execute("UPDATE advisory_record SET details_json=? WHERE id=?",
              (json.dumps({**json.loads(c.execute("SELECT details_json FROM advisory_record WHERE id=?", (aid,)).fetchone()[0]),
                           "message": "Bring your ID."}), aid))
    c.commit()
    assert new_flow.home(c, u["author"], aid)["fill_offer"]
    assert not new_flow.home(c, u["chief"], aid)["fill_offer"]                  # only the people preparing it
    with pytest.raises(p.Denied):
        new_flow.fill_text(c, u["chief"], aid, filler=lambda *a: pytest.fail("no relay call"))
    calls = []
    new_flow.fill_text(c, u["author"], aid, filler=lambda file_id, text: calls.append((file_id, text)) or slides.Outcome(True, value="7"))
    assert calls == [(FILE, "Office notice\n\nBring your ID.")]
    assert not new_flow.home(c, u["author"], aid)["fill_offer"]                 # done once; the button goes away
    send(c, u["author"], aid)
    with pytest.raises(d.Conflict):
        new_flow.fill_text(c, u["author"], aid, filler=lambda *a: pytest.fail("no relay call"))


def test_slides_fill_refuses_an_unconfirmed_answer():
    import gdocs_relay
    ok = slides.fill(FILE, "Text", call=lambda action, **f: gdocs_relay.RelayResult(True, data={"id": FILE, "body": "placed", "version": "3"}))
    assert ok.ok and ok.value == "3"
    old = slides.fill(FILE, "Text", call=lambda action, **f: gdocs_relay.RelayResult(False, error="unknown_action"))
    assert not old.ok and "December update" in old.message


def test_chief_and_director_are_named_and_can_comment_from_the_start(ready):
    c, u, aid = ready
    record = new_flow._record(c, aid)
    names = review.reviewers(c, record)
    assert names["chief"]["id"] == u["chief"]["id"] and names["chief"]["name"] == "Chief"
    assert names["chief"]["title"] == "Division Chief, Send division" and names["director"]["name"] == "Director"
    want = new_flow.people_for(c, aid)
    assert want["editors"] == ["author@doh.gov.ph", "mate@doh.gov.ph"]
    assert want["commenters"] == ["chief@doh.gov.ph", "director@doh.gov.ph"]  # before it is sent
    page = new_flow.home(c, u["mate"], aid)
    assert page["reviewers"]["chief"]["name"] == "Chief" and page["decisions"] == []


def test_everyone_involved_is_told_at_each_step(ready):
    c, u, aid = ready
    uid = {k: v["id"] for k, v in u.items()}
    # The Chief and Director hear only of the steps that concern them (Dec 16, 2026).
    assert notices(c, aid) == [("advisory_fyi:created", uid["mate"])]
    send(c, u["author"], aid)
    after_send = notices(c, aid)[1:]
    assert ("advisory_submitted", uid["chief"]) in after_send                    # the Chief must act
    assert [x for x in after_send if x[0] == "advisory_fyi:submitted"] == [("advisory_fyi:submitted", uid["mate"])]
    act(c, u["chief"], aid, "endorse")
    after_endorse = notices(c, aid)[1 + len(after_send):]
    assert ("advisory_endorsed", uid["director"]) in after_endorse
    assert {x[1] for x in after_endorse if x[0] == "advisory_fyi:endorsed"} == {uid["author"], uid["mate"]}
    page = new_flow.home(c, u["mate"], aid)
    assert [(x["who"], x["role"]) for x in page["decisions"]] == [("Chief", "Division Chief")]


def test_the_email_names_the_advisory_who_acted_and_who_is_next(ready):
    c, u, aid = ready
    send(c, u["author"], aid)
    record = new_flow._record(c, aid)
    doc = d.raw(c, record["document_id"])
    notice = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_submitted'")[0]
    subject, body, html = review.notice_email(c, doc, notice, "https://office.example/advisories/1")
    assert subject == f"For your approval: Advisory {record['number']} – Office notice"
    assert body.startswith("Good day, Chief,") and "Author sent this advisory to you for review." in body
    assert "Once you endorse it, it goes to Director for final approval." in body
    assert "Prepared by: Author – Send section, Send division" in body
    assert "Division Chief: Chief (you)" in body and "Director: Director" in body
    assert "An advisory needs your review" in html and "https://office.example/advisories/1" in html
    fyi = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_fyi:submitted'")[0]
    fyi_subject, fyi_body, _ = review.notice_email(c, doc, fyi, "l")
    assert "Please review" not in fyi_body and not fyi_subject.startswith("For your approval")
    assert "Author sent it to the Division Chief for review." in fyi_body
    assert review.notice_current(c, doc, fyi)


def test_the_director_is_asked_for_final_approval_after_the_endorsement(ready):
    c, u, aid = ready
    send(c, u["author"], aid)
    act(c, u["chief"], aid, "endorse")
    record = new_flow._record(c, aid)
    doc = d.raw(c, record["document_id"])
    notice = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_endorsed'")[0]
    subject, body, html = review.notice_email(c, doc, notice, "https://office.example/advisories/1")
    assert subject.startswith("For your approval: ")
    assert "Chief (Division Chief, Send division) endorsed this advisory to you for final approval." in body
    assert "approved it" not in body and "Once you approve it, it is ready to issue." in body
    assert "Director: Director (you)" in body and "An advisory needs your final approval" in html


def test_delivery_sends_advisory_emails_to_everyone_involved(ready, monkeypatch):
    c, u, aid = ready
    import mailer, send_reminders
    st.set_setting(c, "documents.sending_enabled", "1"); c.commit()
    monkeypatch.setattr(st, "email_feature_enabled", lambda *a: True)
    monkeypatch.setattr(mailer, "email_configured", lambda: True)
    sent = []
    monkeypatch.setattr(send_reminders, "_send", lambda conn, feature, to, subject, body, html=None: sent.append((to, subject)) or {"sent": True})
    assert documents_notify.deliver(c, "https://office.example") == 1        # a new advisory: the section only
    number = new_flow._record(c, aid)["number"]
    assert sent == [("mate@doh.gov.ph", f"Advisory {number}: Office notice")]
    send(c, u["author"], aid)
    sent.clear()
    assert documents_notify.deliver(c, "https://office.example") == 2
    assert sorted(sent) == [("chief@doh.gov.ph", f"For your approval: Advisory {number} – Office notice"),
                            ("mate@doh.gov.ph", f"Advisory {number}: Office notice")]


def test_advisory_emails_go_out_under_their_own_switch(ready, monkeypatch):
    """Dec 2, 2026: with Documents sending off, the advisory switch alone sends advisory emails; others wait."""
    c, u, aid = ready
    import mailer, send_reminders
    monkeypatch.setattr(st, "email_feature_enabled", lambda *a: True)
    monkeypatch.setattr(mailer, "email_configured", lambda: True)
    sent = []
    monkeypatch.setattr(send_reminders, "_send", lambda conn, feature, to, subject, body, html=None: sent.append(to) or {"sent": True})
    doc_id = c.execute("SELECT document_id FROM advisory_record WHERE id=?", (aid,)).fetchone()[0]
    other = d.raw(c, doc_id)
    c.execute("INSERT INTO document_notice(document_id,user_id,kind,dedup_key,due_at) VALUES (?,?,?,?,?)",
              (other["id"], u["mate"]["id"], "milestone:due", "plain-doc-notice", "2026-01-01T00:00:00"))
    c.commit()
    assert documents_notify.deliver(c, "https://office.example", advisory_only=True) == 0      # switch off: nothing
    st.set_setting(c, review.EMAIL_SETTING, "1"); c.commit()
    assert documents_notify.deliver(c, "https://office.example", advisory_only=True) == 1
    assert sent == ["mate@doh.gov.ph"]
    assert c.execute("SELECT state FROM document_notice WHERE dedup_key='plain-doc-notice'").fetchone()[0] == "pending"
    assert documents_notify.deliver(c, "https://office.example") == 0                          # Documents sending still off
    assert c.execute("SELECT state FROM document_notice WHERE dedup_key='plain-doc-notice'").fetchone()[0] == "pending"


def test_only_the_super_administrator_turns_advisory_emails_on_after_a_test(admin, manager, monkeypatch, app_mod):
    import mailer, send_reminders
    monkeypatch.setattr(mailer, "email_configured", lambda: True)
    sent = []
    monkeypatch.setattr(send_reminders, "_send", lambda conn, feature, to, subject, body, html=None: sent.append((to, subject)) or {"sent": True})
    c = st.connect(app_mod.DB)
    try:
        st.set_setting(c, "advisory.emails_test_at", ""); st.set_setting(c, review.EMAIL_SETTING, "0"); c.commit()
        page = admin.get("/admin/email").text
        assert "Advisory emails" in page and "Send me a test" in page
        early = admin.post("/admin/email/advisory-switch", data={"on": "1"}, follow_redirects=False)
        assert "err=" in early.headers["location"] and not review.emails_on(c)
        assert admin.post("/admin/email/advisory-test", follow_redirects=False).status_code == 303
        assert sent and sent[0][0] == "admin@test.local" and "(test)" in sent[0][1]
        on = admin.post("/admin/email/advisory-switch", data={"on": "1"}, follow_redirects=False)
        assert "msg=" in on.headers["location"] and review.emails_on(c)
        if manager.get("/admin/email").status_code == 200:                     # someone else cannot flip it
            refused = manager.post("/admin/email/advisory-switch", data={"on": "0"}, follow_redirects=False)
            assert review.emails_on(c) and refused.status_code in (303, 403)
    finally:
        st.set_setting(c, review.EMAIL_SETTING, "0"); st.set_setting(c, "advisory.emails_test_at", ""); c.commit(); c.close()


def test_details_are_locked_once_sent_for_review(ready):
    """Spot feedback #232: editing details or remaking the slide is for drafts only."""
    c, u, aid = ready
    new_flow.update_details(c, u["author"], aid, {"title": "Renamed notice"}, variants=[])
    assert json.loads(c.execute("SELECT details_json FROM advisory_record WHERE id=?", (aid,)).fetchone()[0])["title"] == "Renamed notice"
    with pytest.raises(p.Denied):
        new_flow.update_details(c, u["chief"], aid, {"title": "Chief edit"}, variants=[])
    send(c, u["author"], aid)
    with pytest.raises(d.Conflict):
        new_flow.update_details(c, u["author"], aid, {"title": "Too late"}, variants=[])
    with pytest.raises(d.Conflict):
        new_flow.remake_file(c, u["author"], aid, create=lambda **k: pytest.fail("no relay call"))


def test_a_return_asks_the_preparer_and_section_to_revise_and_quotes_the_note(ready):
    """Dec 16, 2026: the preparer and their section are asked to make the changes; the note travels with it."""
    c, u, aid = ready
    uid = {k: v["id"] for k, v in u.items()}
    send(c, u["author"], aid)
    act(c, u["chief"], aid, "return", reason="Please correct the date to Dec 9.")
    returned = [x for x in notices(c, aid) if x[0].endswith("returned")]
    assert sorted(returned) == sorted([("advisory_returned", uid["author"]), ("advisory_returned", uid["mate"]),
                                       ("advisory_fyi:returned", uid["director"])])
    record = new_flow._record(c, aid)
    doc = d.raw(c, record["document_id"])
    notice = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_returned' AND user_id=?", (uid["mate"],))[0]
    subject, body, html = review.notice_email(c, doc, notice, "https://office.example/advisories/1")
    assert subject == f"Returned for revision: Advisory {record['number']} – Office notice"
    assert "Chief (Division Chief, Send division) sent this advisory back for revision." in body
    assert "It will go back to Chief, the Division Chief, for review." in body
    assert "Comments from Chief:\n  Please correct the date to Dec 9." in body
    assert "Please correct the date to Dec 9." in html and "An advisory was sent back for revision" in html
    assert review.notice_current(c, doc, notice)
    fyi = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_fyi:returned'")[0]
    fyi_subject, fyi_body, _ = review.notice_email(c, doc, fyi, "l")
    assert fyi_subject == f"Advisory {record['number']}: Office notice" and "Please make the changes" not in fyi_body
    assert "Please correct the date to Dec 9." in fyi_body


def test_the_approval_sends_the_preparer_to_issue_it_and_tells_the_chief(ready):
    """Dec 16, 2026: the preparer and section go straight to the issue page, the Director's note is quoted, the Chief is told."""
    c, u, aid = ready
    uid = {k: v["id"] for k, v in u.items()}
    send(c, u["author"], aid)
    act(c, u["chief"], aid, "endorse")
    act(c, u["director"], aid, "approve", reason="Please issue before Friday.")
    approved = [x for x in notices(c, aid) if x[0].endswith("approved")]
    assert sorted(approved) == sorted([("advisory_approved", uid["author"]), ("advisory_approved", uid["mate"]),
                                       ("advisory_fyi:approved", uid["chief"])])        # the section can issue it too
    record = new_flow._record(c, aid)
    doc = d.raw(c, record["document_id"])
    notice = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_approved'")[0]
    subject, body, html = review.notice_email(c, doc, notice, "https://office.example/advisories/1")
    assert subject == f"Approved – ready to issue: Advisory {record['number']} – Office notice"
    assert "Director (Director) gave final approval." in body and "Please issue it." in body
    assert "Note from Director:\n  Please issue before Friday." in body
    assert "Issue the advisory: https://office.example/advisories/1/issue" in body
    assert 'href="https://office.example/advisories/1/issue"' in html and "ready to issue" in html
    fyi = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_fyi:approved' AND user_id=?", (uid["chief"],))[0]
    fyi_subject, fyi_body, _ = review.notice_email(c, doc, fyi, "https://office.example/advisories/1")
    assert fyi_subject == f"Advisory {record['number']}: Office notice"
    assert "The preparing section can now issue it." in fyi_body and "Please issue it" not in fyi_body
    assert "Open the advisory: https://office.example/advisories/1" in fyi_body


def test_the_issued_copy_shows_the_words_on_the_pdf_and_attaches_the_image(ready, monkeypatch):
    """Dec 16, 2026: every recipient gets a designed email with the text read from the issued PDF itself, the PDF and
    the image; the people who worked on it are told how many addresses it reached."""
    import pymupdf
    import advisory_distribution as dist
    import documents_operations as ops
    import mailer, send_reminders
    from tests.test_advisory_send import approved, issue
    c, u, aid = ready
    approved(c, u, aid)
    planned = issue(c, u, aid)
    record = new_flow._record(c, aid)
    doc = d.raw(c, record["document_id"])
    fyi = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_fyi:issued'")[0]
    fyi_subject, fyi_body, fyi_html = review.notice_email(c, doc, fyi, "l")
    count = len(planned["recipients"])
    assert f"Author issued it and emailed it to {count} addresses." in fyi_body and "An advisory was issued" in fyi_html

    page_doc = pymupdf.open()
    page = page_doc.new_page(width=960, height=540)
    page.insert_text((40, 60), "Office notice", fontsize=28)
    page.insert_text((40, 110), "Closed on December 24 to 26.", fontsize=16)
    issued = dist.latest(c, aid)
    subject, body, html = dist.issued_message(c, record, issued, page_doc.tobytes())
    assert subject == f"Advisory {record['number']}: Office notice"
    assert "Closed on December 24 to 26." in body and "Closed on December 24 to 26." in html
    assert "issued this advisory on 20 October 2026" in body and "T06:00" not in body
    assert "/advisories/" not in html                           # no sign-in link: outside partners get it too
    assert dist.pdf_text(b"not a pdf") == ""

    st.set_setting(c, "documents.sending_enabled", "1"); c.commit()
    monkeypatch.setattr(st, "email_feature_enabled", lambda *a: True)
    monkeypatch.setattr(mailer, "email_configured", lambda: True)
    sent = []
    monkeypatch.setattr(send_reminders, "_send", lambda *a, **k: sent.append((a, k)) or {"sent": True})
    job = c.execute("SELECT job_id FROM advisory_delivery LIMIT 1").fetchone()[0]
    assert ops.execute(c, job)["state"] == "confirmed"
    (args, kwargs), = sent
    assert args[3] == f"Advisory {record['number']}: Office notice" and kwargs["html"]
    assert [a[1] for a in kwargs["attachments"]] == ["application/pdf", "image/png"]


def test_step_emails_read_dates_and_venue_from_the_pdf_not_the_saved_form(ready):
    """Dec 16, 2026: the saved form can be out of date when the Slides file was edited directly."""
    import pymupdf
    from tests.test_advisory_send import snap
    c, u, aid = ready
    c.execute("UPDATE advisory_record SET details_json=json_set(details_json,'$.dates','Dec 8','$.venue','Old room') WHERE id=?", (aid,))
    c.commit()
    sheet = pymupdf.open()
    page = sheet.new_page(width=960, height=540)
    page.insert_text((40, 60), "Office notice", fontsize=28)
    page.insert_text((40, 110), "December 24-26, 2026", fontsize=18)
    page.insert_text((40, 150), "Venue: BLHSD Conference Room", fontsize=18)
    send(c, u["author"], aid, taken=snap(text=sheet.tobytes()[5:]))
    record = new_flow._record(c, aid)
    doc = d.raw(c, record["document_id"])
    notice = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_submitted'")[0]
    _, body, html = review.notice_email(c, doc, notice, "l")
    assert "December 24-26, 2026" in body and "Venue: BLHSD Conference Room" in body and "What the advisory says" in html
    assert "Dec 8" not in body and "Old room" not in body and "Dates:" not in body


def test_withdrawn_and_cancelled_tell_only_reviewers_it_reached_and_quote_the_reason(ready):
    """Dec 16, 2026: 'Withdrawn from review' / 'Cancelled' subjects, the preparer's reason, and the Chief or Director
    told only once the advisory had reached them."""
    c, u, aid = ready
    uid = {k: v["id"] for k, v in u.items()}
    def told(kind):
        return sorted(x[1] for x in notices(c, aid) if x[0] == kind)
    send(c, u["author"], aid)
    act(c, u["author"], aid, "withdraw", reason="Need to fix the venue.")
    assert told("advisory_fyi:withdrawn") == sorted([uid["chief"], uid["mate"]])          # not yet with the Director
    record = new_flow._record(c, aid)
    doc = d.raw(c, record["document_id"])
    notice = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_fyi:withdrawn' AND user_id=?", (uid["chief"],))[0]
    subject, body, html = review.notice_email(c, doc, notice, "l")
    assert subject == f"Withdrawn from review: Advisory {record['number']} – Office notice"
    assert "You do not need to review it now." in body and "Reason from Author:\n  Need to fix the venue." in body
    assert "An advisory was withdrawn from review" in html

    send(c, u["author"], aid)
    act(c, u["chief"], aid, "endorse")
    act(c, u["author"], aid, "withdraw", reason="Again")
    assert told("advisory_fyi:withdrawn").count(uid["director"]) == 1                     # it had reached the Director
    act(c, u["author"], aid, "cancel", reason="Event moved.")
    assert sorted(set(told("advisory_fyi:cancelled"))) == sorted([uid["chief"], uid["director"], uid["mate"]])
    notice = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_fyi:cancelled' AND user_id=?", (uid["director"],))[0]
    subject, body, _ = review.notice_email(c, d.raw(c, record["document_id"]), notice, "l")
    assert subject.startswith("Cancelled: ") and "No action is needed from you." in body and "Event moved." in body


def test_cancelling_a_draft_never_sent_does_not_email_the_reviewers(ready):
    c, u, aid = ready
    uid = {k: v["id"] for k, v in u.items()}
    act(c, u["author"], aid, "cancel", reason="Not needed")
    assert [x[1] for x in notices(c, aid) if x[0] == "advisory_fyi:cancelled"] == [uid["mate"]]


def test_cancelling_an_issued_advisory_emails_everyone_it_went_to_once(ready, monkeypatch):
    """Dec 16, 2026: every address the issued copy was sent to is told it is cancelled; copies never sent are not."""
    import advisory_distribution as dist
    import documents_operations as ops
    import mailer, send_reminders
    from tests.test_advisory_send import approved, issue
    c, u, aid = ready
    approved(c, u, aid)
    issue(c, u, aid)
    st.set_setting(c, "documents.sending_enabled", "1"); c.commit()
    monkeypatch.setattr(st, "email_feature_enabled", lambda *a: True)
    monkeypatch.setattr(mailer, "email_configured", lambda: True)
    sent = []
    monkeypatch.setattr(send_reminders, "_send", lambda *a, **k: sent.append((a, k)) or {"sent": True})
    jobs = [r[0] for r in c.execute("SELECT job_id FROM advisory_delivery ORDER BY rowid")]
    for job in jobs[:2]:
        ops.execute(c, job)
    went = sorted(a[2] for a, _ in sent)
    sent.clear()
    act(c, u["author"], aid, "cancel_issued", reason="A new advisory follows.")
    record = new_flow._record(c, aid)
    assert dist.deliver_cancellations(c) == 2 and dist.deliver_cancellations(c) == 0       # each address once
    assert sorted(a[2] for a, _ in sent) == went
    args, kwargs = sent[0]
    assert args[3] == f"Cancelled: Advisory {record['number']} – Office notice"
    assert "Please disregard it." in args[4] and "A new advisory follows." in kwargs["html"] and "/advisories/" not in kwargs["html"]
    fyi = rows(c, "SELECT * FROM document_notice WHERE kind='advisory_fyi:issue_cancelled' AND user_id=?", (u["chief"]["id"],))[0]
    _, body, _ = review.notice_email(c, d.raw(c, record["document_id"]), fyi, "l")
    assert "Everyone it was sent to is being emailed that it is cancelled (2 addresses)." in body

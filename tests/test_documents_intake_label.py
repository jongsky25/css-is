"""Stage 2 intake labels from synthetic mail: type, action, references, dates, priority."""
import documents_intake as intake
import documents_intake_label as labelling
from test_documents_email import setup, signed
from test_documents_email_queue import enable
from test_documents_intake_sort import mail, send

FRI = '2026-12-04T09:00:00+08:00'


def value(labels, key):
    return labels.get(key, {}).get('value')


def test_types_and_actions_from_subject_tags():
    cases = [
        ('[eFOI] Response to eFOI No.: FOI-REQ-2026-14534', 'FOI request', 'for action'),
        ('Invitation to the Leadership Summit', 'Invitation or notice of meeting', 'for attendance'),
        ('[NOTICE OF MEETING] Second meeting of the TWG', 'Invitation or notice of meeting', 'for attendance'),
        ('Request for Comments on the draft guidelines', 'Request for inputs or comments', 'for comments'),
        ('[ADVISORY 2026-0053] Dissemination of Department Memorandum No. 2026-0512', 'Advisory', 'for information'),
        ('Draft Administrative Order on primary care', 'Order or circular', None),
        ('[MEMO] Updates on the program', 'Memorandum', None),
        ('HEARS Plus Report as of December 3, 2026', 'Report', None),
        ('Minutes of the meeting of the steering committee', 'Report', None),
        ('[FYI] Updated program schedule', 'For information', 'for information'),
        ('[FOR APPROPRIATE ACTION] Comment matrix on the JMC', None, 'for action'),
    ]
    for subject, kind, action in cases:
        labels = labelling.label(subject, '', FRI)
        assert value(labels, 'type') == kind, subject
        assert value(labels, 'action') == action, subject
        if kind:
            assert labels['type']['source'] == 'subject' and labels['type']['confidence'] == 'high'
    assert labelling.label('Hello', '', FRI) == {}


def test_body_supplies_labels_with_evidence_and_lower_confidence():
    labels = labelling.label('Hello', 'Kindly submit your inputs on or before December 18, 2026.', FRI)
    assert value(labels, 'action') == 'for comments' and labels['action']['confidence'] == 'medium'
    assert value(labels, 'due_date') == '2026-12-18' and labels['due_date']['confidence'] == 'high'
    assert 'on or before December 18, 2026' in labels['due_date']['evidence']
    assert 'priority' not in labels


def test_references_deadlines_and_priority():
    body = ('Please refer to Department Memorandum No. 2026-0512 and Advisory No. 2026-0056 (DTRAK no. 1234567). '
            'Submit the data not later than December 9. Request #DOH-202600001199 is attached.')
    labels = labelling.label('Data request FOI-REQ-2026-14752', body, FRI)
    assert value(labels, 'references').split('\n') == [
        'FOI-REQ-2026-14752', 'FOI DOH-202600001199', 'DTRAK 1234567', 'Department Memorandum No. 2026-0512', 'Advisory No. 2026-0056']
    # A deadline without a year takes the year of receipt; three working days away makes it urgent.
    assert value(labels, 'due_date') == '2026-12-09' and labels['due_date']['confidence'] == 'medium'
    assert value(labels, 'priority') == 'urgent' and 'within 3 working days' in labels['priority']['evidence']
    # Past dates are not suggested; January after a December receipt rolls into next year.
    assert 'due_date' not in labelling.label('x', 'Submit on or before November 2, 2026.', FRI)
    assert value(labelling.label('x', 'Submit on or before January 8.', FRI), 'due_date') == '2027-01-08'
    assert value(labelling.label('[URGENT] Request', '', FRI), 'priority') == 'urgent'
    event = labelling.label('Invitation to the planning workshop', 'The workshop will be held on 15 January 2027 in Manila.', FRI)
    assert value(event, 'event_date') == '2027-01-15' and 'due_date' not in event


def test_prefill_keeps_reviewer_entries():
    labels = labelling.label('[URGENT] Request for Comments', 'Submit on or before December 18, 2026. See Advisory No. 2026-0056.', FRI)
    filled = labelling.prefill({'type': 'Unclassified', 'subject': 'x'}, labels)
    assert filled['type'] == 'Request for inputs or comments' and filled['due_date'] == '2026-12-18'
    assert filled['priority'] == 'urgent' and filled['references'] == 'Advisory No. 2026-0056'
    kept = labelling.prefill({'type': 'Letter', 'due_date': '2026-12-20', 'references': 'Own', 'priority': 'normal'}, labels)
    assert kept == {'type': 'Letter', 'due_date': '2026-12-20', 'references': 'Own', 'priority': 'normal'}


def test_staged_email_is_labelled_prefilled_and_shows_requests(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    body = 'Dear colleagues, kindly submit the accomplished template on or before December 18, 2026. Thank you.'
    iid, = send(client, mail(4, '[MEMO] Request for Submission of Documents', body_text=body,
                             received_at='2026-12-04T09:00:00+08:00'))
    item = intake.get(c, user, iid)
    assert item['labels']['type']['value'] == 'Memorandum'
    assert item['draft']['type'] == 'Memorandum' and item['draft']['due_date'] == '2026-12-18'
    found = item['body_understanding']
    assert found['status'] == 'requests' and found['requests'][0]['deadline'] == '2026-12-18'
    assert found['requests'][0]['page'] == 'Email body'
    # A plain email without wording to read keeps the default type and gets no request suggestions.
    plain, = send(client, mail(5, 'Hello', body_text='Thank you.', received_at='2026-12-04T10:00:00+08:00'))
    item = intake.get(c, user, plain)
    assert item['labels'] == {} and item['draft']['type'] == 'Unclassified' and item['body_understanding'] is None

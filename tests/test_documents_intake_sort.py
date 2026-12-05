"""Stage 1 intake sorting with synthetic mail: noise, conversations, repeated files."""
import pytest
import documents as d
import documents_email as email
import documents_intake as intake
import documents_intake_sort as sorting
import storage as st
from test_documents_email import setup, signed
from test_documents_email_queue import enable
from test_documents_intake import Drive


def mail(n, subject, sender='Regional Office <ro@example.test>', **extra):
    body = {'mailbox': 'office@example.test', 'message_id': f'{n:x}aa', 'subject': subject, 'sender': sender,
            'received_at': f'2026-11-{n:02}T09:00:00+08:00', 'attachments': [], 'body_text': f'Message {n}.'}
    body.update(extra)
    return body


def send(client, *bodies):
    out = []
    for body in bodies:
        response = signed(client, body)
        assert response.status_code == 201, response.text
        out.append(response.json()['intake_id'])
    return out


def states(c):
    return dict(c.execute('SELECT id,state FROM document_intake'))


def test_rules_recognise_noise_and_keep_documents():
    assert sorting.noise_rule('Summary of failures for Google Apps Script: Office Connect Mail Relay', 'x@y.test')[0] == 'office_connect'
    assert sorting.noise_rule('Re: Wellness break needs your approval — Staff', 'a@doh.gov.ph')[0] == 'office_connect'
    assert sorting.noise_rule('Document shared with you: "Plan"', 'Drive <drive-shares-dm-noreply@google.com>')[0] == 'google_notice'
    assert sorting.noise_rule('Automatic reply: Request', 'p@doh.gov.ph')[0] == 'auto_reply'
    assert sorting.noise_rule('Maintenance of DOH Centralized Login System on November 18-19', 'ict@doh.gov.ph')[0] == 'system_notice'
    assert sorting.noise_rule('RESORT GOVERNMENT RATES AND PACKAGES', 'sales@resort.test')[0] == 'promotion'
    for subject in ('[MEMO] Request for inputs on the LIPH', 'Invitation to the Leadership Summit',
                    'Promotion of staff to Senior Health Program Officer', 'Comments on the draft order'):
        assert sorting.noise_rule(subject, 'Colleague <colleague@gmail.com>') is None
    assert sorting.clean_subject('RE: Fwd: [EXTERNAL] Re: Notice of Meeting!') == 'notice of meeting'
    assert sorting.thread_key('Re: OK') == ''
    assert sorting.thread_key('anything', 'abc123') == 'gmail:abc123'


def test_noise_dismissed_on_arrival_and_can_return(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    noise, real = send(client, mail(1, 'Summary of failures for Google Apps Script: Office Connect Mail Relay'),
                       mail(2, 'Request for inputs on the Local Investment Plan'))
    assert states(c) == {noise: 'dismissed', real: 'waiting'}
    assert intake.get(c, user, noise)['error'] == 'Sorted out: Office Connect message'
    assert [i['id'] for i in intake.list_page(c, user, 'dismissed')[0]] == [noise]
    intake.requeue(c, user, noise, intake.get(c, user, noise)['revision'])
    assert states(c)[noise] == 'waiting'
    assert c.execute("SELECT COUNT(*) FROM document_event WHERE action='intake_auto_dismissed'").fetchone()[0] == 1


def test_replies_grouped_follow_first_email_and_can_be_separated(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    head, reply, forward, other = send(client, mail(1, 'Request for inputs on the Local Investment Plan'),
                                       mail(2, 'RE: Request for inputs on the Local Investment Plan'),
                                       mail(3, 'Fwd: Re: Request for inputs on the local investment plan'),
                                       mail(4, 'Invitation to the Leadership Summit'))
    page = intake.list_page(c, user)[0]
    assert [i['id'] for i in page] == [head, other] and page[0]['reply_count'] == 2
    assert intake.review_counts(c, user)['all'] == 2
    head_email = intake.get(c, user, head)['email_id']
    assert [r['intake_id'] for r in sorting.replies(c, head_email)] == [reply, forward]
    # Dismissing the first email takes its replies with it; returning it brings them back.
    item = intake.claim(c, user, head, intake.get(c, user, head)['revision'])
    intake.save(c, user, head, item['revision'], {**item['draft'], 'note': 'Not for us'}, 'dismiss')
    assert states(c)[reply] == states(c)[forward] == 'dismissed'
    assert intake.get(c, user, reply)['error'] == sorting.REPLY_DISMISSED
    intake.requeue(c, user, head, intake.get(c, user, head)['revision'])
    assert states(c)[reply] == states(c)[forward] == 'waiting'
    assert [i['id'] for i in intake.list_page(c, user)[0]] == [head, other]
    # A reply that is really a new document can be reviewed on its own.
    sorting.separate(c, user, forward)
    assert [i['id'] for i in intake.list_page(c, user)[0]] == [head, forward, other]
    with pytest.raises(d.Conflict): sorting.separate(c, user, forward)
    # Registering the first email dismisses the remaining reply with the document number.
    item = intake.claim(c, user, head, intake.get(c, user, head)['revision'])
    doc = intake.register(c, user, head, item['revision'], {**item['draft'], 'confirmed': 'yes'}, adapter=Drive())
    assert intake.get(c, user, reply)['error'] == sorting.REPLY_REGISTERED + doc['number']
    assert states(c)[forward] == 'waiting'
    # A later reply to a registered conversation is new correspondence and stays in the queue.
    late, = send(client, mail(9, 'Re: Request for inputs on the Local Investment Plan'))
    assert states(c)[late] == 'waiting' and late in [i['id'] for i in intake.list_page(c, user)[0]]


def test_gmail_conversation_id_groups_exactly(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    head, reply, same_subject = send(client, mail(1, 'Notice of Meeting', thread_id='18F00A'),
                                     mail(2, 'Different words entirely here', thread_id='18f00a'),
                                     mail(3, 'Notice of Meeting', thread_id='19bbbb'))
    assert [i['id'] for i in intake.list_page(c, user)[0]] == [head, same_subject]
    assert signed(client, mail(4, 'x', thread_id='not-hex!')).status_code == 400


def test_autosort_switch_and_sorting_existing_queue(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    sorting.configure(c, user, '')
    ids = send(client, mail(1, 'Automatic reply: Request'), mail(2, 'Request for inputs on the Local Investment Plan'),
               mail(3, 'Re: Request for inputs on the Local Investment Plan'))
    assert set(states(c).values()) == {'waiting'} and len(intake.list_page(c, user)[0]) == 3
    assert intake.bulk_status(c, user)['autosort'] is False
    with pytest.raises(Exception): sorting.sort_queue(c, {'id': uid + 999})
    assert intake.get(c, user, ids[1])['labels'] == {}
    assert sorting.sort_queue(c, user) == {'noise': 1, 'grouped': 1, 'labelled': 1}
    assert [i['id'] for i in intake.list_page(c, user)[0]] == [ids[1]]
    assert intake.get(c, user, ids[1])['labels']['type']['value'] == 'Request for inputs or comments'
    assert sorting.sort_queue(c, user) == {'noise': 0, 'grouped': 0, 'labelled': 0}
    sorting.configure(c, user, 'yes')
    assert intake.bulk_status(c, user)['autosort'] is True


def test_repeated_attachment_points_to_first_copy(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    first = mail(1, 'Advisory on the conduct of the summit', attachments=[
        {'attachment_id': 'a1', 'drive_url': 'https://drive.google.com/file/d/firstfile12345/view'}])
    second = mail(2, 'Another subject for the same file attached', attachments=[
        {'attachment_id': 'a2', 'drive_url': 'https://drive.google.com/file/d/secondfile1234/view'}])
    for body in (first, second): body.pop('body_text')
    a, b = send(client, first, second)
    files = [{'id': fid, 'name': fid + '.pdf', 'fingerprint': 'v1', 'content_key': 'same-checksum', 'mime_type': 'application/pdf',
              'size': 10, 'email_attachment': True} for fid in ('firstfile12345', 'secondfile1234')]
    intake.discover(c, intake.settings(c), {'inbox': 'inbox_folder_123', 'files': files})
    repeats = sorting.repeats(c, intake.get(c, user, b)['email_id'])
    assert len(repeats) == 1 and repeats[0]['first_id'] == a
    assert sorting.repeats(c, intake.get(c, user, a)['email_id']) == []

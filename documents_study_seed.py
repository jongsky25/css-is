"""Synthetic data for the Documents staff usability study (plan item 5.2).

Used only by the private preview (scripts/preview_app.py) and its tests. Every
name, sender, subject and address is invented; nothing here reads or sends real
mail. Each study account signs in with the preview's own password.

Accounts:
  records@example.invalid      Records staff (bureau-wide records grant)
  director@example.invalid     Director (bureau seat; instructs incoming mail)
  contributor@example.invalid  Staff member in the Study Division (receives a lead)

Seeded tasks, matching docs/DOCUMENTS_STAFF_STUDY.md:
  1. Inbox: a For-information email (one tap), a request with a deadline (full
     review), an invitation, and a named email to find by search.
  2. Director: a manually registered letter waiting for the first instruction.
  3. Contributor: a letter the Director has already assigned to them as lead.
"""
import documents as docs
import documents_email as email
import documents_registration as registration
import storage as st

MAILBOX = 'records-study@example.invalid'
ACCOUNTS = (
    ('records@example.invalid', 'Rina Records', 'Records Officer', None, 'bureau'),
    ('director@example.invalid', 'Dario Director', 'Bureau Director', 'Director', 'bureau'),
    ('contributor@example.invalid', 'Cora Contributor', 'Health Program Officer', None, 'division'),
)
EMAILS = (
    ('5d0001aa', '[FYI] Updated schedule of the regional licensing caravan', 'Regional Office VII <ro7@example.invalid>',
     'For your information: the licensing caravan moves to 15 January 2027. No action is needed.'),
    ('5d0002aa', 'Request for inputs on the draft licensing guidelines', 'Health Facility Development Bureau <hfdb@example.invalid>',
     'May we request your comments on the attached draft guidelines. Kindly submit your inputs by 18 December 2026.'),
    ('5d0003aa', 'Invitation to the national licensing summit', 'Office of the Secretary <os@example.invalid>',
     'You are invited to the national licensing summit on 20 January 2027 at 9:00 AM.'),
    ('5d0004aa', 'Clarification on ambulance service requirements', 'LGU Sample City <lgu@example.invalid>',
     'We would like to clarify the requirements for ambulance service licensing.'),
)


def _account(conn, username, name, designation, position, unit, password_hash, salt):
    rp = st.add_rp(conn, name, True, unit, designation=designation, position=position)
    uid = st.create_admin_user(conn, username, password_hash, salt, 'viewer', created_by='synthetic study', rp_id=rp)
    st.mark_onboarded(conn, uid)
    conn.execute('UPDATE admin_user SET nickname=? WHERE id=?', (name.split()[0], uid))
    conn.commit()
    return st.get_admin_user_by_id(conn, uid)


def seed(conn, password_hash, salt):
    """Create the study accounts and records in a fresh synthetic database. Returns the accounts by role."""
    bureau = st.get_or_create_blhsd(conn)[0]
    division = st.add_org_unit(conn, 'Study Division', 'division', 'BLHSD/STUDY')
    units = {'bureau': bureau, 'division': division}
    records, director, contributor = (
        _account(conn, username, name, designation, position, units[unit], password_hash, salt)
        for username, name, designation, position, unit in ACCOUNTS)
    conn.execute("INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,'records','synthetic study')", (records['id'],))
    conn.commit()
    for key, value in (('enabled', '1'), ('gmail_intake_enabled', '1'), ('gmail_review_queue_enabled', '1'), ('gmail_mailbox', MAILBOX),
                       ('gmail_actor_id', str(records['id']))):
        st.set_setting(conn, 'documents.' + key, value)
    st.set_setting(conn, 'work.enabled', '1')
    # Inbox registration needs intake switched on with folder IDs on record. The preview never
    # contacts Drive: its scheduler is off and outbound connections are refused, and the
    # study's emails have no attachments to file.
    for key, value in (('intake_enabled', '1'), ('inbox', 'study_inbox_placeholder'),
                       ('filed', 'study_filed_placeholder'), ('actor_id', str(records['id']))):
        st.set_setting(conn, 'documents.drive_' + key, value)

    for number, (message_id, subject, sender, body) in enumerate(EMAILS, 1):
        email.ingest(conn, {'mailbox': MAILBOX, 'message_id': message_id, 'subject': subject, 'sender': sender,
                            'received_at': f'2026-12-{number + 6:02}T09:00:00+08:00', 'attachments': [], 'body_text': body})

    waiting = registration.register(conn, records, {
        'direction': 'IN', 'subject': 'Request for data on licensed dialysis centers', 'type': 'Letter',
        'sender': 'Regional Office IV-A', 'unit_id': str(division), 'submission_id': registration.issue(records)})
    assigned = registration.register(conn, records, {
        'direction': 'IN', 'subject': 'Follow-up on the clinic permit complaint', 'type': 'Letter',
        'sender': 'Sample Citizen', 'unit_id': str(division), 'submission_id': registration.issue(records)})
    doc = docs.raw(conn, assigned['document_id'])
    docs.mutate(conn, director, doc['id'], doc['revision'], 'route_instruction',
                {'lead_id': contributor['id'], 'unit_id': division, 'reason': 'Please draft the reply.'})
    return {'records': records, 'director': director, 'contributor': contributor,
            'director_document': waiting['document_id'], 'contributor_document': assigned['document_id']}

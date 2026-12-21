"""Short registration: the essentials issue the number; requests and focus area are added afterwards."""
import re

import documents_understanding as understanding
from tests.test_document_reply_routes import incoming, hidden


def test_new_page_shows_the_essentials_and_folds_the_optional_parts(incoming, viewer):
    page = viewer.get('/documents/new').text
    assert '1. What is it?' in page and '2. Shared work' in page and '3. Register' in page
    assert 'intake-approve' not in page and 'Approve details' not in page
    for section in ('intake-more', 'intake-understanding-options'):
        assert re.search(rf'<details id="{section}" class="doc-card intake-optional">', page), section
    essentials = page[page.index('<section id="intake-details">'):page.index('<details id="intake-more"')]
    for name in ('subject', 'type', 'sender', 'document_date', 'received_at'):
        assert f'name="{name}"' in essentials, name
    for name in ('references', 'due_date', 'priority', 'unit_id', 'needs_status', 'focus_primary'):
        assert f'name="{name}"' not in essentials, name
    # One confirmation box outside the optional sections.
    outside = page.replace(page[page.index('<details id="intake-understanding-options"'):page.index('<section id="intake-work">')], '')
    assert outside.count('type="checkbox" name="confirmed"') == 1
    assert 'needs_status_confirmed' not in outside and 'focus_confirmed' not in outside


def test_a_failed_submission_reopens_the_sections_that_hold_entries(incoming, viewer):
    form = viewer.get('/documents/new').text
    page = viewer.post('/documents/new', data={'csrf': hidden(form, 'csrf'), 'submission_id': hidden(form, 'submission_id'),
        'direction': 'IN', 'subject': 'Letter', 'type': 'letter', 'references': 'DTRAK 1', 'need_0_action': 'Send data'}).text
    assert '<details id="intake-more" class="doc-card intake-optional" open>' in page
    assert '<details id="intake-understanding-options" class="doc-card intake-optional" open>' in page


def test_registration_needs_only_the_essentials(incoming, viewer):
    c, user, doc = incoming
    form = viewer.get('/documents/new').text
    saved = viewer.post('/documents/new', headers={'Accept': 'application/json'}, data={
        'csrf': hidden(form, 'csrf'), 'submission_id': hidden(form, 'submission_id'), 'confirmed': 'yes',
        'direction': 'IN', 'subject': 'Invitation to a meeting', 'type': 'letter', 'sender': 'Partner office'})
    assert saved.status_code == 200, saved.text[:500]
    assert c.execute('SELECT number FROM document WHERE id=?', (saved.json()['document_id'],)).fetchone()[0]


def test_record_offers_add_details_until_requests_are_recorded(incoming, viewer):
    c, user, doc = incoming
    record = viewer.get(f"/documents/{doc['id']}").text
    assert 'id="document-add-details"' in record and 'href="#document-add-details">Add details</a>' in record
    assert f'href="/documents/{doc["id"]}/understanding">Add requests and focus area</a>' in record
    understanding.save(c, doc['id'], user, {'needs_status': 'information_only', 'needs_status_confirmed': 'yes'}, '2026-12-10T10:00:00')
    c.commit()
    record = viewer.get(f"/documents/{doc['id']}").text
    assert 'id="document-add-details"' not in record and 'Add details</a>' not in record
    assert 'Review requests and focus areas / history' in record

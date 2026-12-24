"""Calendar cancellation review, including changes between review and submission."""
from datetime import date, timedelta

import recurrence
import storage as st
import tzutil as tz
from tests.test_calendar_entry_pages import conn


def test_review_preserves_only_real_occurrences(viewer, conn):
    first = date(2026, 11, 3)
    eid = st.cal_create(conn, 'CALEP Multi-day', first.isoformat(), end_date='2026-11-04',
                        audience='bureau', rrule=recurrence.build('weekly', first, date(2026, 12, 15)),
                        exdates='2026-11-24', venue='Training Hall')
    item = f'/calendar/entries/{eid}'
    review = viewer.get(item + '/cancel?date=2026-11-17').text
    assert 'Tue, Nov 17 – Wed, Nov 18, 2026 · All day' in review
    assert 'Training Hall' in review
    assert f'href="{item}?date=2026-11-17#series"' in review
    assert f'href="{item}?date=2026-11-17"' in review
    for invalid in ('2026-11-24', '2026-11-18', '0001-01-01', 'bogus'):
        review = viewer.get(item + '/cancel?date=' + invalid).text
        assert 'Tue, Nov 3 – Wed, Nov 4, 2026' in review
        assert '?date=' not in review.split('<article class="cancel-review">')[1].split('</article>')[0]
        assert 'To skip one date' in review


def test_stale_review_cannot_cancel_a_new_series(viewer, conn):
    first = date(2026, 11, 3)
    eid = st.cal_create(conn, 'CALEP Rescheduled', first.isoformat(), audience='bureau')
    url = f'/calendar/entries/{eid}/cancel'
    revision = st.cal_revisions(conn, eid)[0]['id']
    assert f'name="reviewed_revision" value="{revision}"' in viewer.get(url).text
    st.cal_update(conn, eid, rrule=recurrence.build('weekly', first, date(2026, 12, 15)))
    revisions = st.cal_revisions(conn, eid)
    count = conn.execute('SELECT count(*) FROM calendar_outbox').fetchone()[0]
    stale = viewer.post(url, data={'reviewed_revision': str(revision)})
    assert stale.status_code == 409 and 'Cancel whole series' in stale.text
    assert 'Your request made no changes' in stale.text
    assert st.cal_revisions(conn, eid) == revisions
    assert conn.execute('SELECT count(*) FROM calendar_outbox').fetchone()[0] == count
    current = {'reviewed_revision': str(revisions[0]['id'])}
    assert viewer.post(url, data=current, follow_redirects=False).status_code == 303
    assert st.cal_get(conn, eid)['status'] == 'cancelled'
    duplicate = viewer.post(url, data=current)
    assert duplicate.status_code == 409 and 'already cancelled' in duplicate.text
    assert 'reviewed_revision' not in duplicate.text
    assert len(st.cal_revisions(conn, eid)) == len(revisions) + 1


def test_cancelled_review_observes_restore_window(viewer, conn):
    eid = st.cal_create(conn, 'CALEP History', '2026-11-03', audience='bureau')
    st.cal_cancel(conn, eid)
    url = f'/calendar/entries/{eid}/cancel'
    assert 'Open the item to restore' in viewer.get(url).text
    expired = tz.now_local() - timedelta(days=st.CAL_RESTORE_DAYS + 1)
    conn.execute('UPDATE calendar_entry SET cancelled_at=? WHERE id=?', (expired.isoformat(), eid))
    conn.commit()
    text = viewer.get(url).text
    assert 'restore period has ended' in text and 'Open the item to restore' not in text
    assert 'reviewed_revision' not in text

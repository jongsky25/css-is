"""The staff study seed gives each persona its task on a fresh synthetic database."""
import documents_actions as actions
import documents_intake as intake
import documents_permissions as permissions
import documents_study_seed as study
import storage as st


def seeded(tmp_path):
    conn = st.connect(str(tmp_path / 'study.db'))
    st.init_db(conn)
    return conn, study.seed(conn, 'unused-hash', 'unused-salt')


def card_documents(conn, user):
    found = actions.page(conn, user)
    return {card['document_id'] for card in found['cards']}


def test_each_persona_has_its_task(tmp_path):
    conn, out = seeded(tmp_path)
    records, director, contributor = out['records'], out['director'], out['contributor']
    assert permissions.director(conn, director) and not permissions.director(conn, records)
    items = intake.list_page(conn, records, 'waiting')[0]
    by_subject = {i['draft_subject']: i for i in items}
    assert len(items) == len(study.EMAILS)
    assert [s for s, i in by_subject.items() if i['one_tap']] == ['[FYI] Updated schedule of the regional licensing caravan']
    assert out['director_document'] in card_documents(conn, director)
    assert out['contributor_document'] in card_documents(conn, contributor)
    assert out['director_document'] not in card_documents(conn, contributor)
    # Nothing is real: every account and sender uses a reserved example domain.
    assert all(u.endswith('@example.invalid') for (u,) in conn.execute('SELECT username FROM admin_user'))
    assert all('example.invalid' in s for (s,) in conn.execute('SELECT sender FROM document_intake_email'))

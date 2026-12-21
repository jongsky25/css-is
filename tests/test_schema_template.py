"""The test-session schema template equals a database built by the real storage.init_db."""
import conftest
import storage as st


RANDOM = {  # per-database random values: (query, hex length)
    "SELECT value FROM app_setting WHERE key='telegram_change_epoch'": 32,
    "SELECT token FROM document_step_generation WHERE id=1": 48,
    "SELECT epoch FROM integration_stream WHERE singleton=1": 32,
}


def dump(conn):
    """Everything except the per-database random values, which must differ instead."""
    values = randoms(conn)
    return sorted(line for line in conn.iterdump() if not any(v in line for v in values))


def randoms(conn):
    return [conn.execute(query).fetchone()[0] for query in RANDOM]


def test_template_copy_matches_real_init_db(tmp_path):
    if conftest._REAL_INIT_DB is None:
        return  # CSS_TEST_REAL_INIT_DB=1: every test already uses the real function
    real, copied = st.connect(str(tmp_path / "real.db")), st.connect(str(tmp_path / "copy.db"))
    conftest._REAL_INIT_DB(real)
    real.commit()
    st.init_db(copied)
    assert copied.execute("SELECT count(*) FROM sqlite_master").fetchone()[0] > 100
    assert dump(copied) == dump(real)
    assert copied.execute("PRAGMA user_version").fetchone() == real.execute("PRAGMA user_version").fetchone()
    assert copied.execute("PRAGMA journal_mode").fetchone() == ("wal",)
    assert copied.execute("PRAGMA foreign_keys").fetchone() == (1,)
    other = st.connect(str(tmp_path / "other.db"))
    st.init_db(other)
    for index, length in enumerate(RANDOM.values()):
        values = [randoms(c)[index] for c in (real, copied, other)]
        assert len(set(values)) == 3 and all(len(v) == length for v in values)
    st.init_db(copied)  # running it again on an existing database stays the real, idempotent path
    assert dump(copied) == dump(real)


def test_patched_dependency_uses_the_real_function(tmp_path, monkeypatch):
    if conftest._REAL_INIT_DB is None:
        return
    import work_storage
    calls = []
    original = work_storage.install
    monkeypatch.setattr(work_storage, "install", lambda conn: calls.append(1) or original(conn))
    st.init_db(st.connect(str(tmp_path / "patched.db")))
    assert calls == [1]

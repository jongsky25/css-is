"""Additive private advisory drafts; no import, worker or notification side effects."""


def install(conn):
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS advisory_record (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL UNIQUE REFERENCES document(id),
      event_id INTEGER UNIQUE REFERENCES event(id), number TEXT NOT NULL UNIQUE,
      reservation_date TEXT NOT NULL, initiator_id INTEGER NOT NULL REFERENCES admin_user(id),
      unit_id INTEGER NOT NULL REFERENCES org_unit(id), current_revision INTEGER,
      created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS advisory_revision (
      id INTEGER PRIMARY KEY, advisory_id INTEGER NOT NULL REFERENCES advisory_record(id),
      ordinal INTEGER NOT NULL, version_id INTEGER NOT NULL UNIQUE REFERENCES document_file_version(id),
      payload_json TEXT NOT NULL, payload_hash TEXT NOT NULL, source_json TEXT NOT NULL,
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), created_at TEXT NOT NULL,
      summary TEXT NOT NULL, UNIQUE(advisory_id,ordinal));
    CREATE TABLE IF NOT EXISTS advisory_artifact (
      revision_id INTEGER NOT NULL REFERENCES advisory_revision(id), format TEXT NOT NULL CHECK(format IN ('pdf','png')),
      sha256 TEXT NOT NULL, data BLOB NOT NULL CHECK(length(data)<=5242880),
      PRIMARY KEY(revision_id,format));
    CREATE TABLE IF NOT EXISTS advisory_existing_public (
      advisory_id INTEGER NOT NULL REFERENCES advisory_record(id), format TEXT NOT NULL CHECK(format IN ('pdf','png')),
      data BLOB NOT NULL CHECK(length(data)<=5242880), sha256 TEXT NOT NULL, captured_at TEXT NOT NULL,
      PRIMARY KEY(advisory_id,format));
    CREATE TABLE IF NOT EXISTS advisory_save_request (
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), operation_key TEXT NOT NULL,
      event_id INTEGER NOT NULL REFERENCES event(id), payload_hash TEXT NOT NULL,
      advisory_id INTEGER NOT NULL REFERENCES advisory_record(id), revision_id INTEGER NOT NULL REFERENCES advisory_revision(id),
      PRIMARY KEY(actor_id,operation_key));
    ''')
    for table in ('advisory_revision', 'advisory_artifact', 'advisory_existing_public', 'advisory_save_request'):
        for operation in ('UPDATE', 'DELETE'):
            conn.execute(f'''CREATE TRIGGER IF NOT EXISTS {table}_no_{operation.lower()}
                BEFORE {operation} ON {table} BEGIN SELECT RAISE(ABORT,'Advisory history is immutable'); END''')
    columns = {r[1] for r in conn.execute('PRAGMA table_info(document_file_version)')}
    if 'backend' not in columns:
        conn.execute("ALTER TABLE document_file_version ADD COLUMN backend TEXT NOT NULL DEFAULT 'drive' CHECK(backend IN ('drive','advisory'))")

    for operation in ('UPDATE', 'DELETE'):
        conn.execute(f'''CREATE TRIGGER IF NOT EXISTS advisory_version_no_{operation.lower()}
            BEFORE {operation} ON document_file_version
            WHEN EXISTS (SELECT 1 FROM advisory_revision WHERE version_id=OLD.id)
            BEGIN SELECT RAISE(ABORT,'Saved advisory versions are immutable'); END''')
    conn.execute('''CREATE TRIGGER IF NOT EXISTS advisory_identity_no_update
        BEFORE UPDATE OF document_id,event_id,number,reservation_date,initiator_id ON advisory_record
        BEGIN SELECT RAISE(ABORT,'Advisory identity is immutable'); END''')
    columns = {r[1] for r in conn.execute('PRAGMA table_info(advisory_record)')}
    for name, definition in [('case_id','INTEGER REFERENCES work_case(id)'),('active_packet','INTEGER REFERENCES advisory_review_packet(id)')]:
        if name not in columns:
            conn.execute(f'ALTER TABLE advisory_record ADD COLUMN {name} {definition}')
    conn.executescript('''
    CREATE UNIQUE INDEX IF NOT EXISTS advisory_case_idx ON advisory_record(case_id) WHERE case_id IS NOT NULL;
    CREATE TABLE IF NOT EXISTS advisory_review_packet (
      id INTEGER PRIMARY KEY, advisory_id INTEGER NOT NULL REFERENCES advisory_record(id),
      revision_id INTEGER NOT NULL REFERENCES advisory_revision(id), version_id INTEGER NOT NULL REFERENCES document_file_version(id),
      chief_id INTEGER NOT NULL REFERENCES admin_user(id), director_id INTEGER NOT NULL REFERENCES admin_user(id),
      unit_id INTEGER NOT NULL REFERENCES org_unit(id), digest TEXT NOT NULL, policy_json TEXT NOT NULL,
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS advisory_decision (
      review_id INTEGER PRIMARY KEY REFERENCES document_review(id), packet_id INTEGER NOT NULL REFERENCES advisory_review_packet(id),
      stage TEXT NOT NULL CHECK(stage IN ('chief','director')));
    CREATE TABLE IF NOT EXISTS advisory_action_request (
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), operation_key TEXT NOT NULL,
      advisory_id INTEGER NOT NULL REFERENCES advisory_record(id), payload_hash TEXT NOT NULL,
      event_id INTEGER NOT NULL REFERENCES document_event(id), PRIMARY KEY(actor_id,operation_key));
    CREATE TABLE IF NOT EXISTS advisory_comment (
      comment_id INTEGER PRIMARY KEY REFERENCES work_comment(id), advisory_id INTEGER NOT NULL REFERENCES advisory_record(id),
      revision_id INTEGER NOT NULL REFERENCES advisory_revision(id));
    CREATE TABLE IF NOT EXISTS advisory_concern_event (
      id INTEGER PRIMARY KEY, comment_id INTEGER NOT NULL REFERENCES advisory_comment(comment_id),
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), disposition TEXT NOT NULL CHECK(disposition IN ('resolved','open')),
      reason TEXT NOT NULL, created_at TEXT NOT NULL);
    ''')
    for table in ('advisory_review_packet','advisory_decision','advisory_action_request','advisory_comment','advisory_concern_event'):
        for operation in ('UPDATE','DELETE'):
            conn.execute(f'''CREATE TRIGGER IF NOT EXISTS {table}_no_{operation.lower()}
                BEFORE {operation} ON {table} BEGIN SELECT RAISE(ABORT,'Advisory history is immutable'); END''')
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS advisory_issue (
      id INTEGER PRIMARY KEY, advisory_id INTEGER NOT NULL REFERENCES advisory_record(id),
      revision_id INTEGER NOT NULL REFERENCES advisory_revision(id), packet_id INTEGER NOT NULL REFERENCES advisory_review_packet(id),
      version_id INTEGER NOT NULL REFERENCES document_file_version(id), actor_id INTEGER NOT NULL REFERENCES admin_user(id),
      issued_at TEXT NOT NULL, audience TEXT NOT NULL, recipients_json TEXT NOT NULL, missing_json TEXT NOT NULL,
      roster_json TEXT NOT NULL, pdf_hash TEXT NOT NULL, supersedes_id INTEGER REFERENCES advisory_issue(id),
      UNIQUE(advisory_id,revision_id));
    CREATE TABLE IF NOT EXISTS advisory_delivery (
      job_id TEXT PRIMARY KEY REFERENCES document_job(id), issue_id INTEGER NOT NULL REFERENCES advisory_issue(id),
      recipient TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS advisory_delivery_issue ON advisory_delivery(issue_id,recipient);
    CREATE TABLE IF NOT EXISTS advisory_publication (
      advisory_id INTEGER PRIMARY KEY REFERENCES advisory_record(id), issue_id INTEGER REFERENCES advisory_issue(id),
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), updated_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS advisory_issue_action (
      id INTEGER PRIMARY KEY, issue_id INTEGER NOT NULL REFERENCES advisory_issue(id),
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), action TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL);
    -- Cancelling an issued advisory emails every address it went to (owner decision, Dec 16, 2026). One row per
    -- address, sent once: an uncertain send stays 'unknown' and is never sent again on its own.
    CREATE TABLE IF NOT EXISTS advisory_cancel_notice (
      id INTEGER PRIMARY KEY, issue_id INTEGER NOT NULL REFERENCES advisory_issue(id), recipient TEXT NOT NULL,
      reason TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','sending','sent','unknown','failed')),
      created_at TEXT NOT NULL, sent_at TEXT, error TEXT NOT NULL DEFAULT '', UNIQUE(issue_id,recipient));
    ''')
    for table in ('advisory_issue','advisory_delivery','advisory_issue_action'):
        for operation in ('UPDATE','DELETE'):
            conn.execute(f'''CREATE TRIGGER IF NOT EXISTS {table}_no_{operation.lower()}
                BEFORE {operation} ON {table} BEGIN SELECT RAISE(ABORT,'Advisory history is immutable'); END''')
    # Google Slides advisories (docs/ADVISORY_SLIDES_PLAN.md increment 2): kind, details before the first
    # reviewed revision, the section whose members edit the file, and the Slides file itself.
    _install_slides(conn)


def _install_slides(conn):
    columns = {r[1] for r in conn.execute('PRAGMA table_info(advisory_record)')}
    for name, definition in [('kind', "TEXT CHECK(kind IN ('activity','general'))"), ('details_json', 'TEXT'),
                             ('section_id', 'INTEGER REFERENCES org_unit(id)'), ('slides_file_id', 'TEXT'),
                             ('slides_json', 'TEXT'), ('slides_error', 'TEXT'), ('register_archived_at', 'TEXT')]:
        if name not in columns:
            conn.execute(f'ALTER TABLE advisory_record ADD COLUMN {name} {definition}')
    conn.executescript('''
    CREATE UNIQUE INDEX IF NOT EXISTS advisory_slides_file_idx ON advisory_record(slides_file_id) WHERE slides_file_id IS NOT NULL;
    CREATE TABLE IF NOT EXISTS advisory_retired (
      id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, last_issue_id INTEGER);
    CREATE TABLE IF NOT EXISTS advisory_start_request (
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), operation_key TEXT NOT NULL,
      payload_hash TEXT NOT NULL, advisory_id INTEGER NOT NULL REFERENCES advisory_record(id),
      PRIMARY KEY(actor_id,operation_key));
    CREATE TABLE IF NOT EXISTS advisory_template_cache (
      variant INTEGER PRIMARY KEY, slide_id TEXT NOT NULL, placeholders_json TEXT NOT NULL,
      png BLOB, fetched_at TEXT NOT NULL);
    ''')

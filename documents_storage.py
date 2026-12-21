"""Additive document registry schema. No binary files or full OCR text are persisted."""
from contextlib import contextmanager
import json
import storage as st
import tzutil as tz


def rows(conn, sql, args=()):
    cur = conn.execute(sql, args)
    return [dict(zip([c[0] for c in cur.description], r)) for r in cur.fetchall()]


def install(conn):
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS document_registry_view (
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES admin_user(id),
      name TEXT NOT NULL COLLATE NOCASE, state_json TEXT NOT NULL,
      revision INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
      UNIQUE(user_id,name));
    CREATE TABLE IF NOT EXISTS document_email_import (
      id INTEGER PRIMARY KEY, mailbox TEXT NOT NULL, message_id TEXT NOT NULL,
      payload_hash TEXT NOT NULL, document_id INTEGER NOT NULL REFERENCES document(id),
      received_at TEXT NOT NULL, attachments_json TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'registered' CHECK(status='registered'),
      created_at TEXT NOT NULL, UNIQUE(mailbox,message_id));
    CREATE INDEX IF NOT EXISTS document_email_import_document ON document_email_import(document_id);
    CREATE TABLE IF NOT EXISTS document_sequence (
      year INTEGER NOT NULL, direction TEXT NOT NULL CHECK(direction IN ('IN','OUT')),
      value INTEGER NOT NULL, PRIMARY KEY(year,direction));
    CREATE TABLE IF NOT EXISTS document (
      id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE,
      direction TEXT NOT NULL CHECK(direction IN ('IN','OUT')), subject TEXT NOT NULL,
      type TEXT NOT NULL, sender TEXT NOT NULL DEFAULT '', document_date TEXT, received_at TEXT,
      creator_id INTEGER NOT NULL REFERENCES admin_user(id), unit_id INTEGER REFERENCES org_unit(id),
      lead_id INTEGER REFERENCES admin_user(id), verification TEXT NOT NULL DEFAULT 'pending',
      status TEXT NOT NULL, visibility TEXT NOT NULL DEFAULT 'preverification',
      priority TEXT NOT NULL DEFAULT 'normal', due_date TEXT, original_due_date TEXT,
      due_source TEXT, policy_json TEXT NOT NULL DEFAULT '{}', matches_json TEXT NOT NULL DEFAULT '[]',
      review_class TEXT, reviewer_id INTEGER REFERENCES admin_user(id),
      current_version INTEGER, approved_version INTEGER, signed_version INTEGER,
      reconcile INTEGER NOT NULL DEFAULT 0, canonical_id INTEGER REFERENCES document(id),
      revision INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
      archived_at TEXT, archived_by INTEGER REFERENCES admin_user(id));
    CREATE INDEX IF NOT EXISTS document_due ON document(status,due_date);
    CREATE TABLE IF NOT EXISTS document_understanding (
      document_id INTEGER PRIMARY KEY REFERENCES document(id), values_json TEXT NOT NULL,
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_understanding_revision (
      document_id INTEGER NOT NULL REFERENCES document(id), revision INTEGER NOT NULL,
      values_json TEXT NOT NULL, actor_id INTEGER NOT NULL REFERENCES admin_user(id),
      created_at TEXT NOT NULL, reason TEXT NOT NULL,
      PRIMARY KEY(document_id,revision));
    CREATE TABLE IF NOT EXISTS document_request_work (
      document_id INTEGER NOT NULL REFERENCES document(id), request_index INTEGER NOT NULL CHECK(request_index BETWEEN 0 AND 4),
      source_json TEXT NOT NULL, source_hash TEXT NOT NULL, payload_hash TEXT NOT NULL,
      case_id INTEGER NOT NULL REFERENCES work_case(id), task_id INTEGER NOT NULL REFERENCES work_task(id),
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), created_at TEXT NOT NULL,
      PRIMARY KEY(document_id,request_index));
    CREATE INDEX IF NOT EXISTS document_request_work_task ON document_request_work(task_id);
    -- Append-only record that an authorized person reviewed a specific change to a request
    -- source. It never changes the work, the document or any formal review.
    CREATE TABLE IF NOT EXISTS document_request_work_review (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL, request_index INTEGER NOT NULL CHECK(request_index BETWEEN 0 AND 4),
      source_hash TEXT NOT NULL, understanding_revision INTEGER NOT NULL, task_revision INTEGER NOT NULL,
      case_id INTEGER NOT NULL REFERENCES work_case(id), task_id INTEGER NOT NULL REFERENCES work_task(id),
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
      FOREIGN KEY(document_id,request_index) REFERENCES document_request_work(document_id,request_index),
      UNIQUE(document_id,request_index,source_hash));
    CREATE TRIGGER IF NOT EXISTS document_request_work_review_no_update BEFORE UPDATE ON document_request_work_review
      BEGIN SELECT RAISE(ABORT,'Request source acknowledgements are append-only.'); END;
    CREATE TRIGGER IF NOT EXISTS document_request_work_review_no_delete BEFORE DELETE ON document_request_work_review
      BEGIN SELECT RAISE(ABORT,'Request source acknowledgements are append-only.'); END;
    CREATE TABLE IF NOT EXISTS document_registration (
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), submission_id TEXT NOT NULL,
      payload_hash TEXT NOT NULL, document_id INTEGER NOT NULL REFERENCES document(id),
      case_id INTEGER REFERENCES work_case(id), created_at TEXT NOT NULL,
      PRIMARY KEY(actor_id,submission_id));
    CREATE TABLE IF NOT EXISTS document_pending_work (
      document_id INTEGER PRIMARY KEY REFERENCES document(id), actor_id INTEGER NOT NULL REFERENCES admin_user(id),
      payload_json TEXT NOT NULL, error TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_role_grant (
      id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES admin_user(id),
      role TEXT NOT NULL CHECK(role IN ('records','workflow_admin','grant_admin','signatory')),
      unit_id INTEGER REFERENCES org_unit(id), granted_by INTEGER REFERENCES admin_user(id),
      created_at TEXT NOT NULL, revoked_at TEXT);
    CREATE TABLE IF NOT EXISTS document_access (
      document_id INTEGER NOT NULL REFERENCES document(id), user_id INTEGER NOT NULL REFERENCES admin_user(id),
      source TEXT NOT NULL, PRIMARY KEY(document_id,user_id,source));
    CREATE TABLE IF NOT EXISTS document_reference (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id), kind TEXT NOT NULL, value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_receipt (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id), channel TEXT NOT NULL,
      sender TEXT NOT NULL, received_at TEXT NOT NULL, evidence TEXT NOT NULL DEFAULT '');
    CREATE TABLE IF NOT EXISTS document_relation (
      source_id INTEGER NOT NULL REFERENCES document(id), target_id INTEGER NOT NULL REFERENCES document(id),
      kind TEXT NOT NULL, PRIMARY KEY(source_id,target_id,kind), CHECK(source_id<>target_id));
    CREATE TABLE IF NOT EXISTS document_assignment (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id),
      user_id INTEGER NOT NULL REFERENCES admin_user(id), role TEXT NOT NULL, action TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'proposed', due_date TEXT, outcome TEXT NOT NULL DEFAULT '',
      mandatory INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_directive (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id),
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), text TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_file_version (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id),
      url TEXT NOT NULL, file_id TEXT NOT NULL, fingerprint TEXT NOT NULL,
      role TEXT NOT NULL, parent_id INTEGER REFERENCES document_file_version(id),
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_annotation (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id),
      version_id INTEGER NOT NULL REFERENCES document_file_version(id),
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), page_number INTEGER NOT NULL,
      kind TEXT NOT NULL CHECK(kind IN ('note','ink')), body TEXT NOT NULL DEFAULT '',
      strokes_json TEXT NOT NULL DEFAULT '[]', source_sha256 TEXT,
      created_at TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS document_annotation_version ON document_annotation(version_id,page_number,id);
    CREATE TABLE IF NOT EXISTS document_file_index (
      version_id INTEGER PRIMARY KEY REFERENCES document_file_version(id),
      document_id INTEGER NOT NULL REFERENCES document(id),
      fingerprint TEXT NOT NULL, indexed_by INTEGER NOT NULL REFERENCES admin_user(id),
      indexed_at TEXT NOT NULL, chars INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS document_review (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id),
      version_id INTEGER NOT NULL REFERENCES document_file_version(id), actor_id INTEGER NOT NULL REFERENCES admin_user(id),
      decision TEXT NOT NULL, reason TEXT NOT NULL, delegation_json TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_signature (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id),
      version_id INTEGER NOT NULL REFERENCES document_file_version(id), signatory_id INTEGER NOT NULL REFERENCES admin_user(id),
      method TEXT NOT NULL, operation_id TEXT UNIQUE, evidence TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_event (
      id INTEGER PRIMARY KEY, document_id INTEGER REFERENCES document(id), actor_id INTEGER REFERENCES admin_user(id),
      action TEXT NOT NULL, detail_json TEXT NOT NULL, occurred_at TEXT NOT NULL, recorded_at TEXT NOT NULL);
    CREATE TRIGGER IF NOT EXISTS document_event_no_update BEFORE UPDATE ON document_event
      BEGIN SELECT RAISE(ABORT,'Document history is append-only'); END;
    CREATE TRIGGER IF NOT EXISTS document_event_no_delete BEFORE DELETE ON document_event
      BEGIN SELECT RAISE(ABORT,'Document history is append-only'); END;
    CREATE TABLE IF NOT EXISTS document_rule_version (
      id INTEGER PRIMARY KEY, name TEXT NOT NULL, family_id INTEGER, body_json TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'draft',
      revision INTEGER NOT NULL DEFAULT 1, actor_id INTEGER NOT NULL REFERENCES admin_user(id), created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_notice (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id),
      event_id INTEGER REFERENCES document_event(id), user_id INTEGER NOT NULL REFERENCES admin_user(id),
      kind TEXT NOT NULL, dedup_key TEXT NOT NULL UNIQUE, due_at TEXT NOT NULL,
      in_app INTEGER NOT NULL DEFAULT 1, state TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0,
      error TEXT NOT NULL DEFAULT '', sent_at TEXT);
    CREATE TABLE IF NOT EXISTS document_job (
      id TEXT PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id),
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), kind TEXT NOT NULL,
      version_id INTEGER REFERENCES document_file_version(id), payload_json TEXT NOT NULL,
      state TEXT NOT NULL DEFAULT 'pending', result_json TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_dispatch (
      id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES document(id),
      version_id INTEGER NOT NULL REFERENCES document_file_version(id), operation_id TEXT NOT NULL UNIQUE,
      actor_id INTEGER NOT NULL REFERENCES admin_user(id), channel TEXT NOT NULL, sender TEXT NOT NULL,
      evidence TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS document_dispatch_recipient (
      dispatch_id INTEGER NOT NULL REFERENCES document_dispatch(id), recipient TEXT NOT NULL,
      outcome TEXT NOT NULL, evidence TEXT NOT NULL DEFAULT '', acknowledged_at TEXT,
      PRIMARY KEY(dispatch_id,recipient));
    CREATE TABLE IF NOT EXISTS document_calendar (
      document_id INTEGER PRIMARY KEY REFERENCES document(id), entry_id INTEGER NOT NULL REFERENCES calendar_entry(id),
      confirmed_by INTEGER NOT NULL REFERENCES admin_user(id), confirmed_at TEXT NOT NULL);
    ''')
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS document_intake (
      id INTEGER PRIMARY KEY, file_id TEXT NOT NULL UNIQUE,
      source_folder TEXT NOT NULL, original_name TEXT NOT NULL, current_name TEXT NOT NULL,
      mime_type TEXT NOT NULL, fingerprint TEXT NOT NULL, content_key TEXT NOT NULL,
      discovered_at TEXT NOT NULL, updated_at TEXT NOT NULL,
      state TEXT NOT NULL DEFAULT 'waiting' CHECK(state IN ('waiting','attention','registered','dismissed')),
      revision INTEGER NOT NULL DEFAULT 1, claimed_by INTEGER REFERENCES admin_user(id), claim_until TEXT,
      draft_json TEXT NOT NULL DEFAULT '{}', suggestions_json TEXT NOT NULL DEFAULT '{}', suggestion_key TEXT,
      document_id INTEGER REFERENCES document(id), filing_state TEXT NOT NULL DEFAULT 'none',
      filing_operation TEXT, filing_payload TEXT, error TEXT NOT NULL DEFAULT '');
    CREATE TABLE IF NOT EXISTS document_intake_email (
      id INTEGER PRIMARY KEY, mailbox TEXT NOT NULL, message_id TEXT NOT NULL,
      payload_hash TEXT NOT NULL, subject TEXT NOT NULL, sender TEXT NOT NULL,
      received_at TEXT NOT NULL, attachments_json TEXT NOT NULL,
      primary_intake_id INTEGER REFERENCES document_intake(id),
      document_id INTEGER REFERENCES document(id), created_at TEXT NOT NULL,
      UNIQUE(mailbox,message_id));
    CREATE INDEX IF NOT EXISTS document_intake_email_document ON document_intake_email(document_id);
    CREATE INDEX IF NOT EXISTS document_intake_queue ON document_intake(state,id);
    CREATE INDEX IF NOT EXISTS document_intake_content ON document_intake(content_key);
    CREATE INDEX IF NOT EXISTS document_intake_document ON document_intake(document_id);
    CREATE TABLE IF NOT EXISTS document_intake_sync (
      id INTEGER PRIMARY KEY CHECK(id=1), lease_owner TEXT, lease_until TEXT,
      state TEXT NOT NULL DEFAULT 'idle', failures INTEGER NOT NULL DEFAULT 0,
      blocked INTEGER NOT NULL DEFAULT 0, next_check_at TEXT,
      last_started_at TEXT, last_finished_at TEXT);
    INSERT OR IGNORE INTO document_intake_sync(id) VALUES (1);
    CREATE INDEX IF NOT EXISTS document_intake_filing ON document_intake(filing_state,id);
    CREATE INDEX IF NOT EXISTS document_reference_value ON document_reference(value,document_id);
    CREATE INDEX IF NOT EXISTS document_reference_document ON document_reference(document_id);
    CREATE INDEX IF NOT EXISTS document_file_lookup ON document_file_version(file_id,document_id);
    CREATE INDEX IF NOT EXISTS document_file_document ON document_file_version(document_id);
    CREATE INDEX IF NOT EXISTS document_sender_date ON document(sender,document_date);
    CREATE TABLE IF NOT EXISTS document_instruction_recipient (
      directive_id INTEGER NOT NULL REFERENCES document_directive(id),
      user_id INTEGER NOT NULL REFERENCES admin_user(id), PRIMARY KEY(directive_id,user_id));
    CREATE TABLE IF NOT EXISTS document_instruction_tag (
      directive_id INTEGER NOT NULL REFERENCES document_directive(id),
      target_type TEXT NOT NULL CHECK(target_type IN ('person','section')),
      target_id INTEGER NOT NULL,
      PRIMARY KEY(directive_id,target_type,target_id));
    CREATE INDEX IF NOT EXISTS document_instruction_tag_target ON document_instruction_tag(target_type,target_id);
    CREATE TABLE IF NOT EXISTS document_instruction_read (
      directive_id INTEGER NOT NULL REFERENCES document_directive(id),
      user_id INTEGER NOT NULL REFERENCES admin_user(id),
      read_at TEXT NOT NULL, PRIMARY KEY(directive_id,user_id));
    CREATE TABLE IF NOT EXISTS document_routing_keyword (
      id INTEGER PRIMARY KEY, unit_id INTEGER NOT NULL REFERENCES org_unit(id), keyword TEXT NOT NULL,
      created_by INTEGER REFERENCES admin_user(id), created_at TEXT NOT NULL, removed_at TEXT);
    CREATE INDEX IF NOT EXISTS document_routing_keyword_unit ON document_routing_keyword(unit_id);
    """)
    email_columns={row[1] for row in conn.execute('PRAGMA table_info(document_intake_email)')}
    directive_columns={row[1] for row in conn.execute('PRAGMA table_info(document_directive)')}
    if 'kind' not in directive_columns:
        conn.execute("ALTER TABLE document_directive ADD COLUMN kind TEXT NOT NULL DEFAULT 'directive'")
    if 'body_text' not in email_columns:
        conn.execute("ALTER TABLE document_intake_email ADD COLUMN body_text TEXT NOT NULL DEFAULT ''")
    if 'thread_key' not in email_columns:
        conn.execute("ALTER TABLE document_intake_email ADD COLUMN thread_key TEXT NOT NULL DEFAULT ''")
        conn.execute('ALTER TABLE document_intake_email ADD COLUMN thread_head_id INTEGER REFERENCES document_intake_email(id)')
    conn.execute('CREATE INDEX IF NOT EXISTS document_intake_email_thread ON document_intake_email(thread_key)')
    conn.execute('CREATE INDEX IF NOT EXISTS document_intake_email_head ON document_intake_email(thread_head_id)')
    if 'labels_json' not in email_columns:
        conn.execute("ALTER TABLE document_intake_email ADD COLUMN labels_json TEXT NOT NULL DEFAULT ''")
    if 'ai_json' not in email_columns:
        conn.execute("ALTER TABLE document_intake_email ADD COLUMN ai_json TEXT NOT NULL DEFAULT ''")
    if 'routing_json' not in email_columns:
        # Stage 6: the routing suggestion as it stood when the email was registered.
        conn.execute("ALTER TABLE document_intake_email ADD COLUMN routing_json TEXT NOT NULL DEFAULT ''")
    # Stage 3 item 11: daily Inbox digest choices and at-most-once email deliveries.
    conn.execute("""CREATE TABLE IF NOT EXISTS document_intake_digest_pref(user_id INTEGER PRIMARY KEY REFERENCES admin_user(id),
        bell TEXT NOT NULL DEFAULT 'show' CHECK(bell IN ('show','hide')), email TEXT NOT NULL DEFAULT 'off' CHECK(email IN ('off','daily')),
        revision INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS document_intake_digest(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES admin_user(id),
        delivery_date TEXT NOT NULL, state TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(user_id,delivery_date))""")
    # Stage 6: open emails at day end (the last count written on each day).
    conn.execute('CREATE TABLE IF NOT EXISTS document_intake_daily(day TEXT PRIMARY KEY, open_count INTEGER NOT NULL, recorded_at TEXT NOT NULL)')
    intake_columns={row[1] for row in conn.execute('PRAGMA table_info(document_intake)')}
    for name, definition in (
        ('filing_attempts','INTEGER NOT NULL DEFAULT 0'),
        ('filing_next_at','TEXT'), ('filing_last_at','TEXT'),
        ('filing_blocked','INTEGER NOT NULL DEFAULT 0'),
    ):
        if name not in intake_columns:
            conn.execute('ALTER TABLE document_intake ADD COLUMN '+name+' '+definition)
    conn.execute('CREATE INDEX IF NOT EXISTS document_intake_retry ON document_intake(filing_blocked,filing_state,filing_next_at,id)')
    if 'email_id' not in intake_columns:
        conn.execute('ALTER TABLE document_intake ADD COLUMN email_id INTEGER REFERENCES document_intake_email(id)')
        conn.execute('ALTER TABLE document_intake ADD COLUMN email_primary INTEGER NOT NULL DEFAULT 1')
    conn.execute('CREATE INDEX IF NOT EXISTS document_intake_email_files ON document_intake(email_id,id)')
    columns={row[1] for row in conn.execute('PRAGMA table_info(document_rule_version)')}
    if 'family_id' not in columns:
        conn.execute('ALTER TABLE document_rule_version ADD COLUMN family_id INTEGER')
    document_columns={row[1] for row in conn.execute('PRAGMA table_info(document)')}
    job_columns={row[1] for row in conn.execute('PRAGMA table_info(document_job)')}
    for name, definition in (
        ('lease_owner', 'TEXT'), ('lease_until', 'TEXT'),
        ('attempts', 'INTEGER NOT NULL DEFAULT 0'), ('next_check_at', 'TEXT'),
        ('last_checked_at', 'TEXT'), ('recovery_blocked', 'INTEGER NOT NULL DEFAULT 0'),
        ('recovery_note', "TEXT NOT NULL DEFAULT ''"),
    ):
        if name not in job_columns:
            conn.execute('ALTER TABLE document_job ADD COLUMN '+name+' '+definition)
    conn.execute('CREATE INDEX IF NOT EXISTS document_job_recovery ON document_job(recovery_blocked,state,next_check_at,lease_until,updated_at,id)')
    if 'archived_at' not in document_columns:
        conn.execute('ALTER TABLE document ADD COLUMN archived_at TEXT')
    if 'archived_by' not in document_columns:
        conn.execute('ALTER TABLE document ADD COLUMN archived_by INTEGER REFERENCES admin_user(id)')
    if 'instruction_state' not in document_columns:
        conn.execute("ALTER TABLE document ADD COLUMN instruction_state TEXT NOT NULL DEFAULT 'not_required'")
    conn.execute('CREATE INDEX IF NOT EXISTS document_instruction_queue ON document(instruction_state,id)')
    conn.executescript('''
    CREATE INDEX IF NOT EXISTS document_registry_active ON document(archived_at,canonical_id,id);
    CREATE INDEX IF NOT EXISTS document_registry_review ON document(reviewer_id,status,archived_at,id);
    CREATE INDEX IF NOT EXISTS document_assignment_registry ON document_assignment(document_id,user_id,status);
    CREATE INDEX IF NOT EXISTS document_directive_registry ON document_directive(document_id,id);
    CREATE INDEX IF NOT EXISTS document_event_registry ON document_event(document_id,action,id);
    CREATE INDEX IF NOT EXISTS document_grant_registry ON document_role_grant(user_id,role,revoked_at,unit_id);
    ''')
    for key in ('documents.gmail_review_queue_enabled', 'documents.drive_intake_enabled', 'documents.enabled', 'documents.sending_enabled', 'documents.gmail_intake_enabled'):
        conn.execute('INSERT OR IGNORE INTO app_setting(key,value) VALUES (?,?)', (key, '0'))
    import documents_search
    documents_search.install(conn)
    conn.commit()


@contextmanager
def transaction(conn):
    """Serialize writers before reading revisions/sequences. Never commit caller work."""
    if conn.in_transaction:
        raise RuntimeError('Document operations require a clean connection')
    conn.execute('BEGIN IMMEDIATE')
    try:
        yield
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def event(conn, doc_id, actor, action, detail):
    now = tz.now_iso()
    payload = json.dumps(detail, sort_keys=True)
    eid = conn.execute('INSERT INTO document_event(document_id,actor_id,action,detail_json,occurred_at,recorded_at) VALUES (?,?,?,?,?,?)',
                       (doc_id, actor['id'], action, payload, now, now)).lastrowid
    st.audit(conn, actor['username'], 'document_' + action, target_type='document', target_id=doc_id,
             after=payload, commit=False)
    return eid


def install_step_generation(conn):
    """Invalidate actor-specific read indexes atomically with every dependency write.

    Random generations prevent reuse after rollback/replacement; indexes contain
    only IDs/order/state bits and live in bounded process memory, never SQLite.
    Broad table families deliberately over-invalidate rather than miss a policy input.
    """
    conn.execute("CREATE TABLE IF NOT EXISTS document_step_generation (id INTEGER PRIMARY KEY CHECK(id=1), token TEXT NOT NULL)")
    conn.execute("INSERT OR IGNORE INTO document_step_generation VALUES (1,lower(hex(randomblob(24))))")
    names=[r[1] for r in conn.execute("PRAGMA table_list")
           if r[0]=='main' and r[2]=='table'
           and (r[1]=='document' or r[1].startswith(('document_', 'work_', 'advisory_'))
               or r[1] in ('admin_user','resource_person','org_unit','section_oic','app_setting'))
           and r[1]!='document_step_generation']
    installed=dict(conn.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger'"))
    changed=False
    for table in names:
        quoted='"'+table.replace('"','""')+'"'
        columns=['"'+r[1].replace('"','""')+'"' for r in conn.execute(f'PRAGMA table_info({quoted})')]
        differences=' OR '.join(f'(OLD.{col} IS NOT NEW.{col} COLLATE BINARY OR typeof(OLD.{col})<>typeof(NEW.{col}))' for col in columns)
        for action in ('INSERT','UPDATE','DELETE'):
            name='step_generation_'+table+'_'+action.lower()
            condition=f' WHEN {differences}' if action=='UPDATE' else ''
            sql=(f'CREATE TRIGGER "{name}" AFTER {action} ON {quoted}{condition} BEGIN '
                 "UPDATE document_step_generation SET token=lower(hex(randomblob(24))) WHERE id=1; END")
            if installed.get(name)!=sql:
                conn.execute(f'DROP TRIGGER IF EXISTS "{name}"')
                conn.execute(sql)
                changed=True
    # New dependency coverage/columns invalidate indexes. A no-op restart is
    # byte-for-byte idempotent; real migration writes also fire existing triggers.
    if changed:
        conn.execute("UPDATE document_step_generation SET token=lower(hex(randomblob(24))) WHERE id=1")

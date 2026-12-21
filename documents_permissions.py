"""One document visibility predicate for detail, queues, exports, jobs and search."""
import auth
import json
import storage as st
from documents_storage import rows


class Denied(ValueError):
    pass


def actor(conn, user):
    # Trust the session's account ID, never its claimed role, directory or grants.
    found = st.get_admin_user_by_id(conn, user.get('id')) if isinstance(user, dict) else None
    if not found or not found.get('active'):
        raise Denied('An active staff account is required.')
    return found


def scope_contains(conn, parent, child):
    if parent is None:
        return True
    paths = {r[0]: r[1] for r in conn.execute('SELECT id,path FROM org_unit WHERE id IN (?,?)', (parent, child))}
    return parent in paths and child in paths and (paths[child] == paths[parent] or paths[child].startswith(paths[parent] + '/'))


# Owner decision (December 11, 2026): the Super Administrator manages Documents and can act on every record, restricted ones
# included, as records officer, workflow and grant administrator and Director-class reviewer. Signing stays an explicit
# Signatory grant, because it applies the signer's own signature. The role is read from the account, never the session.
SUPER_ROLES = ('records', 'workflow_admin', 'grant_admin')


def super_admin(conn, user):
    found = st.get_admin_user_by_id(conn, user.get('id')) if isinstance(user, dict) else None
    return bool(found and found.get('active') and auth.is_super_admin(found))


def has_role(conn, user, role, unit_id=None):
    if role in SUPER_ROLES and super_admin(conn, user):
        return True
    return has_role_granted(conn, user, role, unit_id)


def seats(conn, user):
    result = []
    for unit in rows(conn, "SELECT id,level,path FROM org_unit WHERE level IN ('division','office','bureau')"):
        oic = conn.execute('SELECT admin_user_id FROM section_oic WHERE org_unit_id=?', (unit['id'],)).fetchone()
        if user['id'] in st.org_unit_chiefs(conn, unit['id']) or (oic and oic[0] == user['id']):
            result.append({**unit, 'oic': bool(oic and oic[0] == user['id'])})
    return result


def director(conn, user):
    """Director-class authority in Documents: the Director or bureau OIC, and the Super Administrator."""
    return super_admin(conn, user) or director_seat(conn, user)


def director_seat(conn, user):
    """The directory's own answer: the Director or bureau OIC seat, without the Super Administrator's standing powers."""
    return bool(st._org_accounts_at_rank(conn, 3) and user['id'] in st._org_accounts_at_rank(conn, 3)) or any(s['level'] == 'bureau' for s in seats(conn, user))


def director_for(conn, user, unit_id):
    """Director-class authority over one unit: the Director overseeing it (or the OIC
    on that Director's office), or the top Director / bureau OIC for bureau and
    Administrative Unit items. With one Director this equals director()."""
    if super_admin(conn, user):
        return True
    office = st.overseeing_office_unit(conn, unit_id)
    if office:
        oic = conn.execute('SELECT admin_user_id FROM section_oic WHERE org_unit_id=?', (office,)).fetchone()
        if oic and oic[0] == user['id']:
            return True
    elif any(s['level'] == 'bureau' for s in seats(conn, user)):
        return True
    return user['id'] in st.director_accounts_for_unit(conn, unit_id)


def review_authority(conn, user, doc):
    """Current directory authority; callers still check the assigned reviewer."""
    return director_for(conn, user, doc['unit_id']) if doc['review_class'] == 'director' else any(
        seat['level'] == 'bureau' or scope_contains(conn, seat['id'], doc['unit_id'])
        for seat in seats(conn, user))


def officer(conn, user, doc, *, include_super=True):
    """include_super=False when choosing whom to notify: the Super Administrator may act on every record, but is not
    sent every record's notices unless their own grants or directory seat concern it."""
    if super_admin(conn, user):
        if include_super:
            return True
        at_top = director_seat(conn, user)
    else:
        at_top = director(conn, user)
    concerned = _concerned(doc)
    return any(has_role_granted(conn, user, 'records', unit) for unit in concerned) or at_top or any(scope_contains(conn, s['id'], unit) for s in seats(conn, user) for unit in concerned)


def has_role_granted(conn, user, role, unit_id=None):
    """A Documents grant actually held, without the Super Administrator's standing powers."""
    return any(scope_contains(conn, r['unit_id'], unit_id) for r in rows(conn,
        'SELECT unit_id FROM document_role_grant WHERE user_id=? AND role=? AND revoked_at IS NULL', (user['id'], role)))


def _concerned(doc):
    evaluation = json.loads(doc.get('matches_json') or '{}')
    return {doc['unit_id']} | set(evaluation.get('unit_ids', []) if isinstance(evaluation, dict) else [])


def can_view(conn, user, doc):
    if not doc:
        return False
    try:
        user = actor(conn, user)
    except Denied:
        return False
    if doc['canonical_id']:
        target = rows(conn, 'SELECT * FROM document WHERE id=?', (doc['canonical_id'],))
        return bool(target and can_view(conn, user, target[0]))
    if auth.is_super_admin(user):
        return True  # Owner decisions (Nov 25 and Dec 11, 2026): the Super Administrator sees every record and advisory.
    explicit = conn.execute('SELECT 1 FROM document_access WHERE document_id=? AND user_id=?', (doc['id'], user['id'])).fetchone()
    if doc['visibility'] == 'restricted':
        return bool(explicit)  # Even a Director needs explicit access; only the Super Administrator is exempt (above).
    if doc['verification'] == 'verified' and doc['visibility'] == 'bureau':
        return True
    return bool(explicit or doc['creator_id'] == user['id'] or officer(conn, user, doc))


def require_view(conn, user, doc):
    if not can_view(conn, user, doc):
        raise Denied('Document not found or unavailable to you.')


def assigned(conn, user, doc):
    migration = conn.execute('SELECT case_id FROM work_legacy_document WHERE document_id=?',(doc['id'],)).fetchone()
    if migration:
        import work
        try:
            work.get(conn, user, migration[0])
        except Denied:
            return False
        return doc['lead_id']==user['id'] or bool(conn.execute(
            "SELECT 1 FROM work_task WHERE case_id=? AND owner_id=? AND status<>'cancelled'",
            (migration[0],user['id'])).fetchone())
    return bool(conn.execute("SELECT 1 FROM document_assignment_effective WHERE document_id=? AND user_id=? AND status<>'superseded'",
                             (doc['id'], user['id'])).fetchone())


def can_work(conn, user, doc):
    import advisory_workflow
    if advisory_workflow.for_document(conn, doc['id']):
        return False  # Managed drafts are edited through their versioned advisory service.
    return doc['creator_id'] == user['id'] or doc['lead_id'] == user['id'] or officer(conn, user, doc) or assigned(conn, user, doc)


def can_release(conn, user, doc):
    import advisory_workflow
    if advisory_workflow.for_document(conn, doc['id']):
        return False
    return officer(conn, user, doc) or assigned(conn, user, doc)


class RegistryScope:
    """Current authority compiled once for a read snapshot, never cached across requests.

    SQL versions below preserve the existing detail predicates, including strict
    explicit access to restricted records and the linked-work visibility check.
    Directory/authority policy continues to come from the existing seat helpers.
    """

    def __init__(self, conn, user):
        self.user = actor(conn, user)
        self.uid = self.user['id']
        current_seats = seats(conn, self.user)
        self.is_super = auth.is_super_admin(self.user)
        self.is_director = (self.is_super or self.uid in st._org_accounts_at_rank(conn, 3)
                            or any(s['level'] == 'bureau' for s in current_seats))
        paths = dict(conn.execute('SELECT id,path FROM org_unit'))
        grants = rows(conn, '''SELECT role,unit_id FROM document_role_grant
            WHERE user_id=? AND revoked_at IS NULL''', (self.uid,))

        def covered(parents):
            return sorted(child for child, path in paths.items() if any(
                parent in paths and (path == paths[parent] or path.startswith(paths[parent] + '/'))
                for parent in parents if parent is not None))

        records = [g['unit_id'] for g in grants if g['role'] == 'records']
        workflow = [g['unit_id'] for g in grants if g['role'] == 'workflow_admin']
        self.officer_all = self.is_director or None in records
        self.workflow_all = self.is_super or None in workflow
        self.division_units = [s['id'] for s in current_seats if s['level']=='division']
        signatories = [g['unit_id'] for g in grants if g['role']=='signatory']
        self.signatory_all = None in signatories
        self.params = {'registry_actor': self.uid, 'registry_super': 1 if auth.is_super_admin(self.user) else 0,
                       'registry_officer_units': json.dumps(covered(records + [s['id'] for s in current_seats])),
                       'registry_workflow_units': json.dumps(covered(workflow)),
                       'registry_signatory_units': json.dumps(covered(signatories)),
                       'registry_division_units': json.dumps(covered(self.division_units))}

    def officer_sql(self, alias, *, concerned=True):
        if self.officer_all:
            return '1'
        own = f'{alias}.unit_id IN (SELECT value FROM json_each(:registry_officer_units))'
        if not concerned:
            return f'COALESCE(({own}),0)'
        # The detail predicate only treats a dictionary's unit_ids as concerned
        # units. JSON strings must not turn into integer authority grants.
        matching = f'''EXISTS (SELECT 1 FROM json_each(CASE
            WHEN json_valid({alias}.matches_json) THEN CASE
              WHEN json_type({alias}.matches_json,'$.unit_ids')='array'
              THEN json_extract({alias}.matches_json,'$.unit_ids') ELSE '[]' END
            ELSE '[]' END) unit
            WHERE unit.type IN ('integer','real','true','false')
              AND unit.value IN (SELECT value FROM json_each(:registry_officer_units)))'''
        return f'COALESCE(({own} OR {matching}),0)'

    def workflow_sql(self, alias):
        return '1' if self.workflow_all else (
            f'{alias}.unit_id IN (SELECT value FROM json_each(:registry_workflow_units))')

    def signatory_sql(self, alias):
        return '1' if self.signatory_all else (
            f'{alias}.unit_id IN (SELECT value FROM json_each(:registry_signatory_units))')

    def _base_view_sql(self, alias):
        explicit = f'''EXISTS (SELECT 1 FROM document_access access
            WHERE access.document_id={alias}.id AND access.user_id=:registry_actor)'''
        advisory = f'''(:registry_super=1 AND EXISTS (SELECT 1 FROM advisory_record super_view
            WHERE super_view.document_id={alias}.id))'''
        return f'''COALESCE(:registry_super=1 OR {advisory} OR (CASE WHEN {alias}.visibility='restricted' THEN {explicit}
            ELSE ({explicit} OR {alias}.creator_id=:registry_actor
              OR ({alias}.verification='verified' AND {alias}.visibility='bureau')
              OR {self.officer_sql(alias)}) END),0)'''

    def view_sql(self, alias):
        # UNION (not UNION ALL) terminates a damaged merge cycle. A missing or
        # cyclic canonical target has no permitted terminal record: fail closed.
        return f'''({alias}.id IS NOT NULL AND CASE WHEN {alias}.canonical_id IS NULL
            THEN {self._base_view_sql(alias)} ELSE EXISTS (
              WITH RECURSIVE registry_chain AS (
                SELECT * FROM document WHERE id={alias}.canonical_id
                UNION SELECT parent.* FROM document parent JOIN registry_chain child
                  ON parent.id=child.canonical_id)
              SELECT 1 FROM registry_chain registry_root
              WHERE registry_root.canonical_id IS NULL AND {self._base_view_sql('registry_root')}
            ) END)'''

    def work_view_sql(self, alias):
        """SQL counterpart of work._can_view; source records limit case access."""
        member = f'''(EXISTS (SELECT 1 FROM advisory_record a JOIN document_access access ON access.document_id=a.document_id WHERE a.case_id={alias}.id AND access.user_id=:registry_actor) OR {alias}.creator_id=:registry_actor OR {alias}.lead_id=:registry_actor
            OR {self.officer_sql(alias, concerned=False)} OR EXISTS (
                SELECT 1 FROM work_task participant WHERE participant.case_id={alias}.id
                  AND ((participant.owner_id=:registry_actor AND participant.status<>'cancelled')
                       OR {self.officer_sql('participant', concerned=False)})))'''
        return f'''({member} AND NOT EXISTS (
            SELECT 1 FROM work_document link LEFT JOIN document linked ON linked.id=link.document_id
            WHERE link.case_id={alias}.id AND NOT {self.view_sql('linked')}))'''

    def assignment_ctes(self):
        """Flat read relations avoid deep SQL nesting on deployment SQLite builds."""
        case_member = f'''(wc.creator_id=:registry_actor OR wc.lead_id=:registry_actor
            OR {self.officer_sql('wc', concerned=False)} OR EXISTS (
              SELECT 1 FROM work_task participant WHERE participant.case_id=wc.id
                AND ((participant.owner_id=:registry_actor AND participant.status<>'cancelled')
                     OR {self.officer_sql('participant', concerned=False)})))'''
        return f'''registry_work_candidates AS (
            SELECT wc.id AS case_id,migration.document_id
              FROM work_legacy_document migration JOIN work_case wc ON wc.id=migration.case_id
              JOIN document target ON target.id=migration.document_id
              WHERE {case_member}
                AND (target.lead_id=:registry_actor OR EXISTS (
                  SELECT 1 FROM work_task owned WHERE owned.case_id=wc.id
                    AND owned.owner_id=:registry_actor AND owned.status<>'cancelled'))),
            registry_visible_references AS (
              SELECT link.case_id,link.document_id FROM work_document link
                JOIN registry_work_candidates candidate ON candidate.case_id=link.case_id
                JOIN document linked_doc ON linked_doc.id=link.document_id
              WHERE {self.view_sql('linked_doc')}),
            registry_assigned AS (
              SELECT assignment.document_id FROM document_assignment assignment
              WHERE assignment.user_id=:registry_actor AND assignment.status<>'superseded'
                AND NOT EXISTS (SELECT 1 FROM work_legacy_document migration
                                WHERE migration.document_id=assignment.document_id)
              UNION ALL
              SELECT candidate.document_id FROM registry_work_candidates candidate
              WHERE NOT EXISTS (
                SELECT 1 FROM work_document link WHERE link.case_id=candidate.case_id
                  AND NOT EXISTS (SELECT 1 FROM registry_visible_references permitted
                    WHERE permitted.case_id=link.case_id AND permitted.document_id=link.document_id)))'''

    def assigned_sql(self, alias):
        return f'''EXISTS (SELECT 1 FROM registry_assigned assignment
                          WHERE assignment.document_id={alias}.id)'''

    def work_sql(self, alias):
        return f'''(NOT EXISTS (SELECT 1 FROM advisory_record managed WHERE managed.document_id={alias}.id)
                    AND ({alias}.creator_id=:registry_actor OR {alias}.lead_id=:registry_actor
                    OR {self.officer_sql(alias)} OR {self.assigned_sql(alias)}))'''

    def release_sql(self, alias):
        return f'''(NOT EXISTS (SELECT 1 FROM advisory_record managed WHERE managed.document_id={alias}.id)
                    AND ({self.officer_sql(alias)} OR {self.assigned_sql(alias)}))'''

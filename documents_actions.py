"""Paged, permission-filtered document steps using the detail workflow guidance."""
from datetime import date, timedelta
import json
from bisect import bisect_right
from collections import OrderedDict
from threading import Lock, RLock

import documents as docs
import documents_guidance as guidance
import documents_permissions as permissions
import documents_registry as registry
from documents_storage import rows
import tzutil
import work_review
import work_completion

PAGE_SIZE=30
MAX_PAGE_SIZE=50
CHILD_LIMIT=3
SCAN_BATCH=1024
STATES=('all','ready','waiting','attention')
SETUP_STAGES=('closure_policy','release_policy')
# At most 100k compact index references across at most 16 actor snapshots.
# No source text, advice or work bodies. Never reuse across actors/generations/days.
_INDEXES=OrderedDict()
_INDEX_LOCK=RLock()
_INDEX_REFERENCES=100_000
_INDEX_ACTORS=16
# One rebuild per (generation, actor, day): concurrent readers of the same key wait
# for the first builder instead of each repeating the full scan. Slots exist only
# while a build runs; keys whose result cannot be cached are remembered briefly so
# their readers keep the previous independent streaming behavior, never queueing.
_BUILDS={}
_UNCACHEABLE=OrderedDict()
_UNCACHEABLE_LIMIT=64


def clear_step_indexes():
    with _INDEX_LOCK:
        _INDEXES.clear()
        _UNCACHEABLE.clear()

LIVE="d.archived_at IS NULL AND d.canonical_id IS NULL AND d.status NOT IN ('closed','cancelled')"


def _date_label(due,today):
    """The deadline in words: "2 days overdue", "Due today", "Due Friday"."""
    if not due:return 'Deadline unknown'
    try:days=(date.fromisoformat(due[:10])-date.fromisoformat(today[:10])).days
    except ValueError:return 'Due '+due
    if days<0:return f"{-days} day{'' if days==-1 else 's'} overdue"
    if days==0:return 'Due today'
    if days==1:return 'Due tomorrow'
    when=date.fromisoformat(due[:10])
    if days<7:return 'Due '+when.strftime('%A')
    return 'Due '+when.strftime('%B %d, %Y')


def _card(doc,kind,action,due,today,url,detail='',*,state='ready',owner=None,role='',blocker=None,cta=None,identity='workflow',summary=False,form=None):
    if summary:
        return {'document_id':doc['id'],'state':state,'due':due,'overdue':bool(due and due<today)}
    return {'anchor':f"document-step-{doc['id']}-{identity}",'document_id':doc['id'],'number':doc['number'],'subject':doc['subject'],
            'kind':kind,'action':action,'detail':detail,'due':due,
            'due_label':_date_label(due,today),'url':url,'overdue':bool(due and due<today),
            'state':state,'state_label':{'ready':'Ready for you','waiting':'Waiting','attention':'Needs attention'}[state],
            'owner_id':owner,'owner_role':role,'blocker':blocker,'cta':cta,
            # A one-tap form posts to the record's existing action route; the
            # route repeats every permission, CSRF and revision check.
            'revision':doc['revision'] if form else None,'form':form}


def _selection(scope,view):
    uid=':registry_actor'
    own=f"""EXISTS(SELECT 1 FROM document_assignment a WHERE a.document_id=d.id
        AND a.user_id={uid} AND a.status IN ('assigned','acknowledged','in_progress')
        AND NOT EXISTS(SELECT 1 FROM work_legacy_document m WHERE m.document_id=d.id))"""
    if view=='division':
        return f"""d.unit_id IN (SELECT value FROM json_each(:registry_division_units)) AND (
            d.lead_id IS NULL OR d.reconcile OR (d.due_date IS NOT NULL AND d.due_date<:action_today)
            OR EXISTS(SELECT 1 FROM document_assignment_effective a WHERE a.document_id=d.id AND (
                a.status IN ('proposed','assigned','submitted') OR
                (a.status NOT IN ('completed','superseded') AND a.due_date<:action_today))))"""
    return f"""(d.lead_id={uid} OR d.reviewer_id={uid} OR {own}
        OR (d.creator_id={uid} AND (d.direction='OUT' OR d.verification='needs_correction'))
        OR (:action_director=1 AND d.instruction_state='pending')
        OR ({scope.officer_sql('d')} AND (d.verification<>'verified' OR d.lead_id IS NULL OR
            EXISTS(SELECT 1 FROM document_assignment a WHERE a.document_id=d.id AND a.status='submitted'
              AND NOT EXISTS(SELECT 1 FROM work_legacy_document m WHERE m.document_id=d.id)) OR
            (d.direction='OUT' AND d.status IN ('approved','ready_to_release'))))
        OR ({scope.signatory_sql('d')} AND d.status='approved' AND d.signed_version IS NOT d.current_version)
        OR EXISTS(SELECT 1 FROM document_job j WHERE j.document_id=d.id AND j.actor_id={uid}
            AND j.kind IN ('sign','dispatch') AND j.state IN ('pending','running','unknown'))
        OR EXISTS(SELECT 1 FROM document_instruction_recipient r JOIN document_directive x ON x.id=r.directive_id
            LEFT JOIN document_instruction_read seen ON seen.directive_id=x.id AND seen.user_id=r.user_id
            WHERE x.document_id=d.id AND r.user_id={uid} AND seen.directive_id IS NULL
              AND EXISTS(SELECT 1 FROM document_instruction_tag t WHERE t.directive_id=x.id)))"""


def _page_records(conn,scope,view,today,before,due,limit,*,scan=False,selected_ids=None,search_terms=(),search_dates=None):
    # Seek on the complete deadline/ID order. Authority and scope precede LIMIT.
    params={**scope.params,'action_today':today,'action_director':int(scope.is_director),
            'action_before':before,'action_due':due,'action_limit':-1 if scan else limit+1}
    narrow=''
    if selected_ids is not None:
        params['selected_ids']=json.dumps(selected_ids)
        narrow=' AND d.id IN (SELECT value FROM json_each(:selected_ids))'
    if search_terms:
        params['action_terms']=json.dumps(search_terms)
        narrow+=""" AND NOT EXISTS (SELECT 1 FROM json_each(:action_terms)
            WHERE instr(lower(d.number || ' ' || d.subject),value)=0)"""
    assignment_table='document_assignment_effective' if view=='division' else 'document_assignment'
    due_filter=("a.status NOT IN ('completed','superseded')" if view=='division' else
        f"""((a.user_id=:registry_actor AND a.status IN ('assigned','acknowledged','in_progress'))
          OR (a.status='submitted' AND (d.lead_id=:registry_actor OR {scope.officer_sql('d')})))
          AND NOT EXISTS(SELECT 1 FROM work_legacy_document m WHERE m.document_id=d.id)""")
    if search_dates:
        # A contribution can have its own deadline, earlier than the document.
        params['due_start'], params['due_end'] = search_dates
        narrow += f""" AND (d.due_date BETWEEN :due_start AND :due_end OR EXISTS (
            SELECT 1 FROM {assignment_table} a WHERE a.document_id=d.id AND {due_filter}
              AND a.due_date BETWEEN :due_start AND :due_end))"""
    projection=("d.id,d.revision,d.direction,d.status,d.verification,d.archived_at,d.lead_id,d.creator_id,"
                "d.reviewer_id,d.review_class,d.unit_id,d.matches_json,d.canonical_id,d.visibility,"
                "d.instruction_state,d.reconcile,d.due_date,d.policy_json,"
                "d.current_version,d.approved_version,d.signed_version,'' AS number,'' AS subject" if scan else 'd.*')
    sql=f"""WITH {scope.assignment_ctes()}, action_candidates AS (
        SELECT d.id,MIN(COALESCE(NULLIF(d.due_date,''),'9999-12-31'),COALESCE((
            SELECT MIN(NULLIF(a.due_date,'')) FROM {assignment_table} a WHERE a.document_id=d.id
              AND {due_filter}), '9999-12-31')) AS sort_due
        FROM document d WHERE {LIVE}{narrow} AND {scope.view_sql('d')} AND ({_selection(scope,view)})
    ), action_page AS MATERIALIZED (
        SELECT * FROM action_candidates WHERE :action_before=0 OR sort_due>:action_due
          OR (sort_due=:action_due AND id<:action_before)
        ORDER BY sort_due,id DESC LIMIT :action_limit)
    SELECT {projection},page.sort_due,{scope.officer_sql('d')} AS action_officer,
        {scope.work_sql('d')} AS action_can_work,{scope.release_sql('d')} AS action_can_release,
        {scope.workflow_sql('d')} AS action_can_archive,{scope.signatory_sql('d')} AS action_signatory,
        {docs.closure_facts_sql('d')},
        EXISTS(SELECT 1 FROM document_job j WHERE j.document_id=d.id AND j.actor_id=:registry_actor
          AND j.kind IN ('sign','dispatch') AND j.state IN ('pending','running','unknown')) AS action_own_operation,
        EXISTS(SELECT 1 FROM work_legacy_document m WHERE m.document_id=d.id) AS action_migrated,
        EXISTS(SELECT 1 FROM work_review_packet p WHERE p.document_id=d.id) AS action_packet,
        (EXISTS(SELECT 1 FROM work_review_packet p WHERE p.document_id=d.id)
          OR EXISTS(SELECT 1 FROM work_completion_requirement r WHERE r.document_id=d.id)
          OR EXISTS(SELECT 1 FROM work_legacy_document m WHERE m.document_id=d.id)) AS action_release_check,
        EXISTS(SELECT 1 FROM document_dispatch_recipient r JOIN document_dispatch x ON x.id=r.dispatch_id
          WHERE x.document_id=d.id AND x.version_id=d.current_version) AS action_delivery,
        EXISTS(SELECT 1 FROM document_dispatch_recipient r JOIN document_dispatch x ON x.id=r.dispatch_id
          WHERE x.document_id=d.id AND x.version_id=d.current_version AND r.outcome='unknown') AS action_unknown
    FROM action_page page JOIN document d ON d.id=page.id ORDER BY page.sort_due,d.id DESC"""
    if scan:
        return conn.execute(sql,params)
    return rows(conn,sql,params)


def search_steps(conn, user, terms, today, *, dates=None):
    """Narrow by subject/reference before computing guidance for each batch.

    As on My desk, an eligible document may have no current steps. Keep
    seeking until the caller has enough hits. Skip the detail/body fetch.
    """
    before, due = 0, ""
    # SQLite lower() folds ASCII only. The caller checks all terms in Python.
    narrow = [word for word in terms if word.isascii() and word not in ("my", "desk", "for", "me")]
    while True:
        with registry.snapshot(conn):
            scope = permissions.RegistryScope(conn, user)
            batch = _page_records(conn, scope, "mine", str(today), before, due, PAGE_SIZE,
                                  search_terms=narrow, search_dates=dates)
            if not batch:
                return
            docs = batch[:PAGE_SIZE]
            cards = _cards(conn, scope, docs, str(today), "mine", search_dates=dates)
        yield from cards
        if len(batch) <= PAGE_SIZE:
            return
        before, due = docs[-1]["id"], docs[-1]["sort_due"]


def _group(records):
    result={}
    for record in records:result.setdefault(record['document_id'],[]).append(record)
    return result


def _load(conn,scope,documents,*,summary=False,overdue=False,today=None,search_dates=None):
    """Batch ordinary page data; never load histories, files or all task bodies."""
    params={**scope.params,'action_ids':json.dumps([d['id'] for d in documents]),'child_limit':1 if summary else CHILD_LIMIT,
            'action_overdue':int(overdue),'action_today':today}
    ids='SELECT value FROM json_each(:action_ids)'
    # Apply the personal date filter before limiting contributions per document.
    in_range = ""
    if search_dates:
        params["due_start"], params["due_end"] = search_dates
        in_range = "AND COALESCE(NULLIF(a.due_date,''),d.due_date) BETWEEN :due_start AND :due_end"
    assignments=_group(rows(conn,f"""WITH numbered AS (
        SELECT a.id,a.document_id,a.user_id,a.status,a.due_date,'' AS action,ROW_NUMBER() OVER (PARTITION BY a.document_id ORDER BY COALESCE(NULLIF(a.due_date,''),NULLIF(d.due_date,''),'9999-12-31'),a.id) AS position
        FROM document_assignment a JOIN document d ON d.id=a.document_id
        WHERE a.document_id IN ({ids}) {in_range}
          AND (:action_overdue=0 OR COALESCE(NULLIF(a.due_date,''),d.due_date)<:action_today) AND NOT EXISTS(
          SELECT 1 FROM work_legacy_document m WHERE m.document_id=a.document_id)
          AND ((a.user_id=:registry_actor AND a.status IN ('assigned','acknowledged','in_progress')) OR
          (a.status='submitted' AND (d.lead_id=:registry_actor OR {scope.officer_sql('d')}))))
        SELECT * FROM numbered WHERE position<=:child_limit""",params))
    instructions=_group(rows(conn,f"""WITH numbered AS (
        SELECT x.id,x.document_id,'' AS text,
          ROW_NUMBER() OVER (PARTITION BY x.document_id ORDER BY x.id DESC) AS position
        FROM document_directive x JOIN document_instruction_recipient r ON r.directive_id=x.id
        LEFT JOIN document_instruction_read seen ON seen.directive_id=x.id AND seen.user_id=r.user_id
        WHERE x.document_id IN ({ids}) AND r.user_id=:registry_actor AND seen.directive_id IS NULL
          AND (:action_overdue=0 OR x.document_id IN (SELECT id FROM document WHERE due_date<:action_today))
          AND EXISTS(SELECT 1 FROM document_instruction_tag t WHERE t.directive_id=x.id))
        SELECT * FROM numbered WHERE position<=:child_limit""",params))
    versions=_group(rows(conn,f"""SELECT v.id,v.document_id,v.fingerprint FROM document_file_version v
        JOIN document d ON d.current_version=v.id AND d.id=v.document_id WHERE d.id IN ({ids})""",params))
    jobs=_group(rows(conn,f"""WITH numbered AS (
        SELECT j.id,j.document_id,j.actor_id,j.kind,j.state,
          ROW_NUMBER() OVER (PARTITION BY j.document_id ORDER BY j.id DESC) AS position
        FROM document_job j WHERE j.document_id IN ({ids}) AND j.kind IN ('sign','dispatch')
          AND j.state IN ('pending','running','unknown')) SELECT * FROM numbered WHERE position=1""",params))
    # The registry's shared SQL authority is the counterpart of work._can_view.
    # Guidance needs only the newest permitted case ID, never case/task bodies.
    # Every linked source (including aliases) must remain readable.
    cases=_group(rows(conn,f"""WITH RECURSIVE aliases(document_id,id) AS (
        SELECT id,id FROM document WHERE id IN ({ids}) UNION
        SELECT a.document_id,d.id FROM document d JOIN aliases a ON d.canonical_id=a.id),
        reached(case_id) AS (
          SELECT DISTINCT link.case_id FROM aliases a JOIN work_document link ON link.document_id=a.id),
        permitted(id) AS (
          SELECT w.id FROM work_case w WHERE w.id IN (SELECT case_id FROM reached) AND {scope.work_view_sql('w')})
        SELECT a.document_id,MAX(link.case_id) AS id FROM aliases a
        JOIN work_document link ON link.document_id=a.id
        WHERE link.case_id IN (SELECT id FROM permitted) GROUP BY a.document_id""",params))
    # Newest compact review packet (with its retirement flag) and release-gate case
    # sets, read in the same snapshot only for documents guidance will consult them
    # for; a record without the classification columns is always included.
    def subset(column):
        return json.dumps([d['id'] for d in documents if d.get(column,True)])
    packets={}
    with_packet=subset('action_packet')
    if with_packet!='[]':
        packets={r['document_id']:r for r in rows(conn,'''SELECT p.document_id,p.id,p.case_id,p.version_id,p.snapshot_hash,
            EXISTS(SELECT 1 FROM work_review_invalidation i WHERE i.packet_id=p.id) AS invalidated
            FROM work_review_packet p WHERE p.document_id IN (SELECT value FROM json_each(:subset_ids))
              AND p.id=(SELECT MAX(newer.id) FROM work_review_packet newer WHERE newer.document_id=p.document_id)''',{'subset_ids':with_packet})}
    release_cases={}
    with_release=subset('action_release_check')
    if with_release!='[]':
        for did,cid in conn.execute('''SELECT document_id,case_id FROM work_review_packet WHERE document_id IN (SELECT value FROM json_each(:subset_ids))
            UNION SELECT document_id,case_id FROM work_completion_requirement WHERE document_id IN (SELECT value FROM json_each(:subset_ids))
            UNION SELECT document_id,case_id FROM work_legacy_document WHERE document_id IN (SELECT value FROM json_each(:subset_ids))''',{'subset_ids':with_release}):
            release_cases.setdefault(did,set()).add(cid)
    return assignments,instructions,versions,jobs,packets,release_cases,cases


class _GuidanceValues(dict):
    """Load strict shared-work facts only if the guidance branch needs them."""
    def __init__(self,values,loaders):
        super().__init__(values)
        self.loaders=loaders

    def __missing__(self,key):
        value=self.loaders.pop(key)()
        self[key]=value
        return value


def _cards(conn,scope,documents,today,view,*,summary=False,overdue=False,search_dates=None):
    # All eligible contributions share the document's paused/ready state, and all
    # unread instructions share its enabled state. For DOCUMENT counts a single
    # earliest-due contribution and an instruction represent each whole set,
    # including overdue membership; this is not a total of individual steps.
    assignments,instructions,versions,jobs,packets,release_cases,cases=_load(
        conn,scope,documents,summary=summary,overdue=overdue,today=today,search_dates=search_dates)
    user=scope.user;uid=user['id'];enabled=docs.enabled(conn);cards=[]
    review_batch=work_review.ReadBatch(conn,user,scope=scope)
    completion_batch=work_completion.ReadBatch(conn,cases=release_cases)
    for doc in documents:
        did=doc['id'];base=f'/documents/{did}'
        own=assignments.get(did,[])
        for a in own:a['progress_choices']=guidance.assignment_choices(user,doc,doc['action_officer'],a)
        values=_GuidanceValues({'doc':doc,'policy':json.loads(doc['policy_json']),
            'officer':doc['action_officer'],'can_work':doc['action_can_work'],
            'can_release':doc['action_can_release'],'can_archive':doc['action_can_archive'],
            'signatory':doc['action_signatory'],'assignments':own,
            'assignments_migrated':doc['action_migrated'],
            'versions':versions.get(did,[]),'jobs':jobs.get(did,[]),
            'prepared':{'enabled':enabled,'director':scope.is_director,'closure_facts':doc,
                'packet_exists':doc['action_packet'],'release_clear':not doc['action_release_check'],
                'release_gate':completion_batch.release_gate,
                'delivery_state':'unknown' if doc['action_unknown'] else 'partial' if doc['action_delivery'] else 'none'}},
            {'work_cases':lambda: cases.get(did,[]),
             'consolidation':lambda: review_batch.summary(doc,details=False,packet=packets.get(did)) if doc['action_packet'] else None})
        advice=guidance.build(conn,user,values)
        step=advice['stage']
        if view=='mine':
            for note in instructions.get(did,[]):
                cards.append(_card(doc,'Instruction','Read and acknowledge instruction',doc['due_date'],today,
                    base+f"#instruction-{note['id']}",note['text'],owner=uid,role='Instruction recipient',
                    state='ready' if enabled else 'waiting',blocker=None if enabled else advice['message'],cta='Read instruction',identity=f"instruction-{note['id']}",summary=summary,
                    form={'action':'instruction_read','fields':{'directive_id':note['id']},'label':'Mark read','notice':'read'} if enabled else None))
            for a in own:
                if not a['progress_choices']:continue
                paused=not enabled or doc['instruction_state']=='pending' or bool(jobs.get(did))
                card_url=base+'#document-next' if paused else base+f"#document-contribution-{a['id']}"
                cards.append(_card(doc,'Contribution',a['progress_choices'][0][1],a['due_date'] or doc['due_date'],today,
                    card_url,a['action'],state='waiting' if paused else 'ready',
                    owner=advice['owner_id'] if paused else uid,
                    role=advice['owner_role'] if paused else 'Contributor' if a['status']!='submitted' else 'Lead or records officer',
                    blocker=advice['message'] if paused else None,cta='View next step' if paused else 'Update contribution',identity=f"contribution-{a['id']}",summary=summary,
                    form=None if paused else {'action':'contribution','fields':{'assignment_id':a['id']},
                        'choices':a['progress_choices'],'label':'Save update','notice':'contribution'}))
            # A contributor-only reader keeps concrete personal steps, rather
            # than acquiring a new lead/reviewer task by being able to view it.
            responsible=(doc['lead_id']==uid or doc['reviewer_id']==uid or doc['creator_id']==uid
                         or doc['action_officer'] or doc['action_signatory']
                         or doc['action_own_operation'])
            if not responsible:continue
        # A missing type policy is a setup gap, not anyone's desk task:
        # workflow administrators see it once, in the setup banner.
        if step in SETUP_STAGES:continue
        attention=step in ('operation','delivery_unknown','delivery_partial','consolidation','review_authority')
        state='attention' if attention else 'ready' if advice['action'] else 'waiting'
        link=advice['action']
        url=(base+link['href'] if link and link['href'].startswith('#') else link['href'] if link else base+'#document-next')
        kind=('Division follow-up' if view=='division' else {'review':'Review','review_authority':'Review',
              'reconcile':'Reconciliation','instruction':'Director routing'}.get(step,'Lead follow-up'))
        action='Reconcile changed instruction or policy' if step=='reconcile' else advice['title']
        cards.append(_card(doc,kind,action,doc['due_date'],today,url,advice['message'],
            state=state,owner=advice['owner_id'],role=advice['owner_role'],blocker=advice['blocker'],
            cta=link['label'] if link else 'View next step',summary=summary))
    # A workflow step can belong to a different day than its contributions.
    # Apply the same window to counts, displayed steps and record searches.
    if search_dates:
        start, end = search_dates
        return [c for c in cards if c['due'] and start <= c['due'] <= end]
    return cards


def _matches(card,state,overdue):
    return (state=='all' or card['state']==state) and (not overdue or card['overdue'])


def _display(conn,cards,state,overdue):
    """Filter before child caps, then fetch bodies only for displayed children."""
    selected=[];seen={}
    for card in cards:
        if not _matches(card,state,overdue):continue
        key=(card['document_id'],card['kind'])
        if card['kind'] in ('Instruction','Contribution'):
            if seen.get(key,0)>=CHILD_LIMIT:continue
            seen[key]=seen.get(key,0)+1
        selected.append(card)
    for kind,table,column in (('Instruction','document_directive','substr(text,1,240)'),
                              ('Contribution','document_assignment','action')):
        children=[c for c in selected if c['kind']==kind]
        if not children:continue
        ids=[int(c['anchor'].rsplit('-',1)[1]) for c in children]
        bodies=dict(conn.execute(f'SELECT id,{column} FROM {table} WHERE id IN (SELECT value FROM json_each(?))',
                                 (json.dumps(ids),)))
        for card,ident in zip(children,ids):card['detail']=bodies[ident]
    return selected


def _cached_index(key):
    with _INDEX_LOCK:
        cached=_INDEXES.get(key)
        if cached is not None:_INDEXES.move_to_end(key)
        return cached


def _personal_index(conn,scope,today):
    generation=conn.execute('SELECT token FROM document_step_generation WHERE id=1').fetchone()[0]
    # Read in the SAME snapshot as authority and data. An uncommitted writer's
    # random token cannot later be reused by a different committed transaction.
    key=(generation,scope.uid,today)
    cached=_cached_index(key)
    if cached is not None:return cached
    with _INDEX_LOCK:
        queue=key not in _UNCACHEABLE
        if queue:
            slot=_BUILDS.setdefault(key,[Lock(),0]);slot[1]+=1
    if not queue:return _build_personal_index(conn,scope,today,key)
    try:
        with slot[0]:
            # A builder that finished while this reader waited published the index.
            cached=_cached_index(key)
            return cached if cached is not None else _build_personal_index(conn,scope,today,key)
    finally:
        with _INDEX_LOCK:
            slot[1]-=1
            if slot[1]==0 and _BUILDS.get(key) is slot:del _BUILDS[key]


def _build_personal_index(conn,scope,today,key):
    indexes={(state,late):[] for state in STATES for late in (False,True)}
    cursor=_page_records(conn,scope,'mine',today,0,'',PAGE_SIZE,scan=True)
    columns=[c[0] for c in cursor.description]
    try:
        while batch:=cursor.fetchmany(SCAN_BATCH):
            documents=[dict(zip(columns,row)) for row in batch]
            classified=_group(_cards(conn,scope,documents,today,'mine',summary=True))
            for doc in documents:
                cards=classified.get(doc['id'],[])
                order=(doc['sort_due'],-doc['id'])
                for late in (False,True):
                    states={c['state'] for c in cards if not late or c['overdue']}
                    if states:
                        indexes['all',late].append(order)
                        for state in states:indexes[state,late].append(order)
            if sum(map(len,indexes.values()))>_INDEX_REFERENCES:
                _mark_uncacheable(key)
                return None  # Bound cache construction too; use the streaming path.
    finally:
        cursor.close()
    result={k:tuple(v) for k,v in indexes.items()}
    size=sum(map(len,result.values()))
    if size>_INDEX_REFERENCES:_mark_uncacheable(key)
    if size<=_INDEX_REFERENCES:
        with _INDEX_LOCK:
            # Drop obsolete generations for this actor; other snapshots held by
            # readers remain immutable even after LRU eviction.
            for old in list(_INDEXES):
                if old[1]==scope.uid and old!=key:del _INDEXES[old]
            _INDEXES[key]=result
            while (len(_INDEXES)>_INDEX_ACTORS or
                   sum(len(v) for item in _INDEXES.values() for v in item.values())>_INDEX_REFERENCES):
                _INDEXES.popitem(last=False)
    return result


def _mark_uncacheable(key):
    with _INDEX_LOCK:
        _UNCACHEABLE[key]=True
        while len(_UNCACHEABLE)>_UNCACHEABLE_LIMIT:_UNCACHEABLE.popitem(last=False)


def _personal_page(conn,scope,today,before,before_due,limit,state,overdue):
    indexes=_personal_index(conn,scope,today)
    if indexes is None:
        return _uncached_page(conn,scope,today,before,before_due,limit,state,overdue)
    counts={name:len(indexes[name,overdue]) for name in STATES}
    matches=indexes[state,overdue]
    start=bisect_right(matches,(before_due,-before)) if before else 0
    selected=matches[start:start+limit]
    more=start+limit<len(matches)
    # Cache membership is never a substitute for reading current permitted page
    # facts. The same snapshot binds generation, index and current display data.
    documents=_page_records(conn,scope,'mine',today,0,'',limit,
                            selected_ids=[-ident for _,ident in selected]) if selected else []
    cards=_display(conn,_cards(conn,scope,documents,today,'mine',overdue=overdue),state,overdue) if documents else []
    return documents,cards,more,counts


def _uncached_page(conn,scope,today,before,before_due,limit,state,overdue,view='mine',search_dates=None):
    # Stream the whole permitted scope; count matching documents before limiting.
    # Division uses this bounded-memory path rather than the personal-only cache.
    counts=dict.fromkeys(STATES,0);selected=[]
    cursor=_page_records(conn,scope,view,today,0,'',limit,scan=True,search_dates=search_dates)
    columns=[c[0] for c in cursor.description]
    try:
        while batch:=cursor.fetchmany(SCAN_BATCH):
            documents=[dict(zip(columns,row)) for row in batch]
            classified=_group(_cards(conn,scope,documents,today,view,summary=True,search_dates=search_dates))
            for doc in documents:
                states={c['state'] for c in classified.get(doc['id'],[]) if not overdue or c['overdue']}
                if not states:continue
                counts['all']+=1
                for value in states:counts[value]+=1
                after=not before or doc['sort_due']>before_due or (doc['sort_due']==before_due and doc['id']<before)
                if after and (state=='all' or state in states) and len(selected)<=limit:
                    selected.append(doc)
    finally:
        cursor.close()
    more=len(selected)>limit;documents=selected[:limit]
    if documents:
        labels={r['id']:r for r in rows(conn,'SELECT id,number,subject FROM document WHERE id IN (SELECT value FROM json_each(?))',
                                      (json.dumps([d['id'] for d in documents]),))}
        for doc in documents:doc.update(labels[doc['id']])
    cards=_display(conn,_cards(conn,scope,documents,today,view,overdue=overdue,search_dates=search_dates),state,overdue) if documents else []
    return documents,cards,more,counts


def _setup_gaps(conn,scope):
    """Open records, by type, whose type policy lacks closure or release setup.

    Only a workflow administrator for the record's unit sees these; for
    everyone else the gap is not a desk task.
    """
    if not (scope.workflow_all or json.loads(scope.params['registry_workflow_units'])):return []
    missing=lambda key:f"json_type(d.policy_json,'$.{key}') IS NULL"
    release=' OR '.join(missing(k) for k in ('signature_required','release','ack_required'))
    return rows(conn,f"""WITH {scope.assignment_ctes()}
        SELECT d.type,COUNT(*) AS records FROM document d
        WHERE {LIVE} AND {scope.view_sql('d')} AND {scope.workflow_sql('d')}
          AND json_valid(d.policy_json)
          AND COALESCE(json_extract(d.policy_json,'$.workflow'),'')<>'advisory_draft'
          AND ({missing('closure')} OR (d.direction='OUT' AND ({release})))
        GROUP BY d.type ORDER BY records DESC,d.type""",scope.params)


_STEP_RANK={'ready':0,'attention':1,'waiting':2}


def group_cards(cards):
    """One card per document: its most pressing step leads, the rest follow it.

    Cards arrive in page order (documents by deadline). A step the person can
    act on leads, then one needing attention, then waiting steps. Ties go to an
    overdue step, then the document's own workflow step over a personal
    instruction or contribution, then the earlier deadline. The flat card list, counts and paging are
    unchanged; this only shapes the display.
    """
    groups={}
    for card in cards:groups.setdefault(card['document_id'],[]).append(card)
    shaped=[]
    for steps in groups.values():
        steps=sorted(steps,key=lambda c:(_STEP_RANK[c['state']],not c['overdue'],
                                         c['kind'] in ('Instruction','Contribution'),c['due'] or '9999-12-31'))
        shaped.append({'lead':steps[0],'more':steps[1:]})
    return shaped


def page(conn,user,view='mine',*,today=None,before=0,before_due='',limit=PAGE_SIZE,step_state='all',overdue='0',deadline=''):
    if view not in ('mine','division'):raise ValueError('Unknown action view.')
    if step_state not in STATES or overdue not in ('0','1'):
        raise ValueError('Invalid step filter. Reset My next steps and try again.')
    if deadline and (view!='mine' or overdue!='0' or deadline not in ('today','tomorrow','week')):
        raise ValueError('Invalid personal deadline.')
    before=registry.cursor(before)
    if before:
        try:before_due=date.fromisoformat(before_due).isoformat()
        except (ValueError,TypeError):raise ValueError('Invalid action page. Open the first page and try again.') from None
    elif before_due:raise ValueError('Invalid action page. Open the first page and try again.')
    if not isinstance(limit,int) or isinstance(limit,bool) or not 1<=limit<=MAX_PAGE_SIZE:
        raise ValueError('Invalid action page size.')
    snapshot_at=tzutil.now_local().isoformat(timespec='seconds')
    today=str(today or snapshot_at[:10])
    with registry.snapshot(conn):
        scope=permissions.RegistryScope(conn,user)
        if view=='division' and not scope.division_units:
            raise permissions.Denied('Division follow-up is for division chiefs or OICs.')
        dates=None
        if deadline:
            day=date.fromisoformat(today)
            if deadline=='week':
                start=day-timedelta(days=day.weekday())
                end=start+timedelta(days=6)
            else:
                start=end=day+timedelta(days=int(deadline=='tomorrow'))
            dates=(start.isoformat(),end.isoformat())
        if view=='mine' and not deadline:
            documents,cards,more,counts=_personal_page(conn,scope,today,before,before_due,limit,step_state,overdue=='1')
        else:
            documents,cards,more,counts=_uncached_page(
                conn,scope,today,before,before_due,limit,step_state,overdue=='1',view=view,search_dates=dates)
        return {'cards':cards,'groups':group_cards(cards),'document_count':len(documents),'more':more,'has_before':bool(before),
                'next_before':documents[-1]['id'] if more else None,
                'next_due':documents[-1]['sort_due'] if more else None,
                'division_access':bool(scope.division_units),'counts':counts,
                'setup_gaps':_setup_gaps(conn,scope),
                'step_state':step_state,'overdue':overdue,'deadline':deadline,'deadline_dates':dates,'snapshot_at':snapshot_at}


# Document contributions in these states are already steps in My next steps,
# so the Shared work view leaves them out rather than show a second card.
_ON_MY_DESK=('assigned','acknowledged','in_progress','submitted')


def work_page(conn,user,*,waiting=False,before=None,today=None):
    """Shared work for For me: the same items as /work/mine, as cards."""
    import work_inbox
    today=str(today or tzutil.now_local().date())
    items,cursor=work_inbox.page(conn,user,before=before,waiting=waiting)
    cards=[]
    for item in items:
        if not waiting and item['kind']=='legacy' and item['state'] in _ON_MY_DESK:
            continue
        ready=item['can_act'] and not waiting
        detail=item['context']
        if item['prerequisites']:
            detail+=' · Waiting for: '+', '.join(item['prerequisites'])
        blocker=item['blocker_reason'] or None
        if blocker and item['followup_date']:
            try:blocker+=' · Follow-up: '+date.fromisoformat(item['followup_date'][:10]).strftime('%B %d, %Y')
            except ValueError:blocker+=' · Follow-up: '+item['followup_date']
        cards.append({'id':'work-item-'+item['key'].replace(':','-'),'url':item['url'],'title':item['title'],
            'status':'Ready for you' if ready else 'Waiting' if waiting else 'Read only','tone':'ready' if ready else 'waiting',
            'kind':'Shared work' if item['kind'] in ('task','lead') else 'Document contribution',
            # Work targets are internal planning dates, not official deadlines.
            'due':_date_label(item['due_date'],today).replace('Due ','Target ',1) if item['due_date'] else 'No internal target',
            'overdue':bool(item['due_date'] and item['due_date']<today),
            'summary':item['action'],'detail':detail,'blocker':blocker,
            'cta':item['action'] if ready else 'View contribution'})
    return {'work_cards':cards,'work_next':cursor}


def badge_count(conn,user,today=None):
    """Documents with a step for this person, for the navigation badge.

    Reads only an index the For me page has already built for the current
    generation, so other Documents pages never pay for a scan. Returns None
    (no badge) when no such index is cached.
    """
    today=str(today or tzutil.now_local().date().isoformat())
    uid=permissions.actor(conn,user)['id']
    generation=conn.execute('SELECT token FROM document_step_generation WHERE id=1').fetchone()[0]
    cached=_cached_index((generation,uid,today))
    return None if cached is None else len(cached['all',False])


def personal(conn,user,today=None):
    return page(conn,user,today=today)['cards']


def division_units(conn,user):
    user=permissions.actor(conn,user)
    return [s['id'] for s in permissions.seats(conn,user) if s['level']=='division']


def team(conn,user,today=None):
    if not division_units(conn,user):return []
    return page(conn,user,'division',today=today)['cards']

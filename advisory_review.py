"""Advisory policy adapter for shared Documents decisions and Work discussion."""
import json
import uuid

import advisory_workflow as aw
import documents as d
import documents_permissions as p
from documents_storage import rows, transaction, event
import storage as st
import tzutil as tz
import work
import work_discussion

POLICY={'version':1,'stages':['chief','director'],'signature_required':False,'self_review':False}
ACTIONS={'submit','endorse','approve','return','withdraw','reroute','comment','resolve','reopen_concern','cancel','notice_retry','notice_no_effect'}


def effective_chief(conn, unit_id):
    oic=conn.execute('SELECT admin_user_id FROM section_oic WHERE org_unit_id=?',(unit_id,)).fetchone()
    candidates=[oic[0]] if oic else st.org_unit_chiefs(conn,unit_id)
    if len(candidates)!=1:
        raise ValueError('This advisory\'s division has no single Division Chief (or acting OIC) on record, so it cannot be reviewed yet. Ask the system administrator to set one in the directory.')
    return p.actor(conn,{'id':candidates[0]})['id']


def effective_director(conn, unit_id=None):
    """The Director who approves for `unit_id`: the Director overseeing it (Director
    IV for Divisions 1-3, bureau and AU items; Director III for hers), or the OIC
    designated on that Director's office. A bureau-level OIC still stands in for
    the top Director."""
    office=st.overseeing_office_unit(conn,unit_id)
    if office:
        acting=rows(conn,'SELECT admin_user_id FROM section_oic WHERE org_unit_id=?',(office,))
    else:
        acting=rows(conn,"SELECT o.admin_user_id FROM section_oic o JOIN org_unit u ON u.id=o.org_unit_id WHERE u.level='bureau'")
    candidates=[r['admin_user_id'] for r in acting] if acting else st.director_accounts_for_unit(conn,unit_id)
    if len(candidates)!=1:
        raise ValueError('No single Director (or acting OIC) is on record for this division, so it cannot be approved yet. Ask the system administrator to set one in the directory.')
    return p.actor(conn,{'id':candidates[0]})['id']


def routing(conn, record):
    chief=effective_chief(conn,record['unit_id']); director=effective_director(conn,record['unit_id'])
    if len({chief,director,record['initiator_id']})!=3:
        raise ValueError('The person preparing, the Division Chief and the Director must be three different people. Ask someone else in your section to start the advisory, or ask the system administrator to check the directory.')
    return chief,director


def packet(conn, record):
    found=rows(conn,'SELECT * FROM advisory_review_packet WHERE id=? AND advisory_id=?',(record.get('active_packet'),record['id']))
    return found[0] if found else None


def require_current(conn,doc):
    record=aw.for_document(conn,doc['id']); review=packet(conn,record)
    if not review:raise d.Conflict('Submit this advisory for Division Chief review first.')
    revision=rows(conn,'SELECT * FROM advisory_revision WHERE id=? AND advisory_id=?',(record['current_revision'],record['id']))[0]
    if (review['revision_id']!=revision['id'] or review['version_id']!=doc['current_version'] or
            review['digest']!=revision['payload_hash'] or review['unit_id']!=record['unit_id'] or
            json.loads(review['policy_json'])['policy']!=POLICY):
        raise d.Conflict('The reviewed version or policy changed. Renew Division Chief review.')
    artifacts=rows(conn,'SELECT data,sha256 FROM advisory_artifact WHERE revision_id=?',(revision['id'],))
    if len(artifacts)!=2:raise d.Conflict('The reviewed artifacts are unavailable.')
    for artifact in artifacts:
        if aw.digest(artifact['data'])!=artifact['sha256']:raise d.Conflict('The reviewed artifact is unavailable.')
    return review


def stage_authority(conn,user,record,stage):
    expected=effective_chief(conn,record['unit_id']) if stage=='chief' else effective_director(conn,record['unit_id'])
    return user['id']==expected and user['id']!=record['initiator_id']


def _case(conn,user,record):
    if record.get('case_id'):return record['case_id']
    case=work.create_in_transaction(conn,user,{'title':'Advisory '+record['number'],
        'outcome':'Review and issue the approved advisory','unit_id':record['unit_id']})
    work.link_document_in_transaction(conn,user,case['id'],case['revision'],record['document_id'])
    conn.execute('UPDATE advisory_record SET case_id=? WHERE id=?',(case['id'],record['id']))
    return case['id']


def _finish(conn,user,doc,action,reason,changes,record,**detail):
    updated=d.finish(conn,user,doc,'advisory_'+action,{'advisory_id':record['id'],
        'packet_id':record.get('active_packet'),'revision_id':record['current_revision'],'reason':reason,**detail},changes)
    eid=conn.execute('SELECT MAX(id) FROM document_event WHERE document_id=?',(doc['id'],)).fetchone()[0]
    return updated,eid


def mutate(conn,user,advisory_id,revision,action,data):
    import advisory_distribution
    if action not in ACTIONS | advisory_distribution.ACTIONS:raise ValueError('Choose an advisory action.')
    user=p.actor(conn,user)
    try: key=str(uuid.UUID(str(data.get('operation_key','')))); revision=int(revision)
    except (ValueError,TypeError):raise ValueError('Reload the advisory action form.') from None
    request_hash=aw.digest(aw.encoded([advisory_id,revision,action,data]))
    reason=str(data.get('reason') or '').strip()
    if not reason or len(reason)>4000:raise ValueError('Provide a reason or comment, up to 4000 characters.')
    with transaction(conn):
        record=aw.get_visible(conn,user,advisory_id); work.writable(conn)
        user=p.actor(conn,user)
        receipt=rows(conn,'SELECT * FROM advisory_action_request WHERE actor_id=? AND operation_key=?',(user['id'],key))
        if receipt:
            if receipt[0]['advisory_id']!=advisory_id or receipt[0]['payload_hash']!=request_hash:
                raise d.Conflict('This action key was used for different contents. Reload.')
            return record
        user,doc=d.check(conn,user,record['document_id'],revision,allow_advisory=True)
        is_author=user['id']==record['initiator_id']
        if action in advisory_distribution.ACTIONS:
            eid=advisory_distribution.mutate_in_transaction(conn,user,record,doc,action,data,reason)
        elif action in ('submit','reroute'):
            d.require(is_author)
            if doc['status'] not in (('in_review',) if action=='reroute' else ('draft','changes_requested')):
                raise ValueError('Return or withdraw the current submission before submitting again.')
            chief,director=routing(conn,record)
            _case(conn,user,record)
            conn.execute("DELETE FROM document_access WHERE document_id=? AND source='advisory_routing'",(doc['id'],))
            for uid in (chief,director):conn.execute('INSERT OR IGNORE INTO document_access VALUES (?,?,?)',(doc['id'],uid,'advisory_routing'))
            saved=rows(conn,'SELECT * FROM advisory_revision WHERE id=?',(record['current_revision'],))[0]
            policy={'policy':POLICY,'chief_seats':p.seats(conn,{'id':chief}),'director_seats':p.seats(conn,{'id':director})}
            pid=conn.execute('''INSERT INTO advisory_review_packet(advisory_id,revision_id,version_id,chief_id,director_id,
                unit_id,digest,policy_json,actor_id,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)''',
                (record['id'],saved['id'],saved['version_id'],chief,director,record['unit_id'],saved['payload_hash'],aw.encoded(policy),user['id'],tz.now_iso())).lastrowid
            record['active_packet']=pid
            conn.execute('UPDATE advisory_record SET active_packet=? WHERE id=?',(pid,record['id']))
            _,eid=_finish(conn,user,doc,'submitted' if action=='submit' else 'rerouted',reason,
                {'status':'in_review','review_class':'chief','reviewer_id':chief,'approved_version':None,
                 'signed_version':None,'verification':'verified','lead_id':record['initiator_id']},record)
        elif action in ('endorse','approve','return'):
            review=require_current(conn,doc); stage=doc['review_class']
            if routing(conn,record)!=(review['chief_id'],review['director_id']):
                raise d.Conflict('The Division Chief or Director changed since this was sent. The person who started it should press "Restart review with the current Chief and Director".')
            d.require(doc['status']=='in_review' and doc['reviewer_id']==user['id'])
            d.require(stage in ('chief','director') and stage_authority(conn,user,record,stage),'Your current directory authority does not match this review stage.')
            if action=='endorse' and stage!='chief' or action=='approve' and stage!='director':
                raise ValueError('Use the action for the current review stage.')
            if stage=='director' and not conn.execute('''SELECT 1 FROM advisory_decision a JOIN document_review r ON r.id=a.review_id
                WHERE a.packet_id=? AND a.stage='chief' AND r.decision='endorsed' ''',(review['id'],)).fetchone():
                raise d.Conflict('Division Chief endorsement of this exact packet is required.')
            if action=='endorse' and effective_director(conn,record['unit_id'])!=review['director_id']:
                raise d.Conflict('The Director assignment changed. Ask the initiator to reroute this submission.')
            decision={'endorse':'endorsed','approve':'approved','return':'changes_requested'}[action]
            rid=d.record_review_in_transaction(conn,user,doc,decision,reason,delegation=p.seats(conn,user))
            conn.execute('INSERT INTO advisory_decision VALUES (?,?,?)',(rid,review['id'],stage))
            changes=({'review_class':'director','reviewer_id':review['director_id'],'approved_version':None} if action=='endorse' else
                {'status':'approved','approved_version':doc['current_version'],'reviewer_id':None} if action=='approve' else
                {'status':'changes_requested','approved_version':None,'signed_version':None,'reviewer_id':None})
            _,eid=_finish(conn,user,doc,{'endorse':'endorsed','approve':'approved','return':'returned'}[action],reason,changes,record,review_id=rid,stage=stage)
        elif action in ('withdraw','cancel'):
            d.require(is_author)
            if action=='cancel' and advisory_distribution.latest(conn,record['id']):
                raise ValueError('Use Cancel issued advisory to preserve its delivery and publication history.')
            allowed=('in_review','approved','changes_requested') if action=='withdraw' else ('draft','in_review','approved','changes_requested')
            if doc['status'] not in allowed:raise ValueError('This action is unavailable in the current state.')
            _,eid=_finish(conn,user,doc,'withdrawn' if action=='withdraw' else 'cancelled',reason,
                {'status':'draft' if action=='withdraw' else 'cancelled','approved_version':None,'signed_version':None,'reviewer_id':None},record)
        elif action=='notice_no_effect':
            nid=int(data.get('notice_id') or 0)
            notice=rows(conn,'SELECT * FROM document_notice WHERE id=? AND document_id=?',(nid,doc['id']))
            d.require(notice and (is_author or notice[0]['user_id']==user['id'] or p.officer(conn,user,doc)))
            if notice[0]['state']!='unknown':raise ValueError('Only an uncertain, finished notice attempt needs a confirmed no-effect outcome.')
            conn.execute("UPDATE document_notice SET state='failed',error='Confirmed no message was sent; see action history.' WHERE id=?",(nid,))
            eid=event(conn,doc['id'],user,'advisory_notice_no_effect',{'notice_id':nid,'reason':reason})
        elif action=='notice_retry':
            import documents_notify
            eid=documents_notify.retry_in_transaction(conn,user,doc,int(data.get('notice_id') or 0),reason)
        elif action=='comment':
            if doc['status'] in ('cancelled','superseded'):raise ValueError('This advisory is read-only.')
            case_id=record.get('case_id')
            if not case_id:raise ValueError('Submit the advisory before starting its review discussion.')
            parent=int(data.get('parent_id') or 0) or None
            target=int(data.get('revision_id') or record['current_revision'])
            if not conn.execute('SELECT 1 FROM advisory_revision WHERE id=? AND advisory_id=?',(target,record['id'])).fetchone():
                raise ValueError('Choose a revision belonging to this advisory.')
            if parent:
                binding=conn.execute('SELECT revision_id FROM advisory_comment WHERE comment_id=? AND advisory_id=?',(parent,record['id'])).fetchone()
                if not binding or binding[0]!=target:raise ValueError('Reply in the original revision thread.')
            cid=work_discussion.post_in_transaction(conn,user,case_id,reason,parent_id=parent,advisory_revision_id=target,notify=False)
            conn.execute('INSERT INTO advisory_comment VALUES (?,?,?)',(cid,record['id'],target))
            eid=event(conn,doc['id'],user,'advisory_comment',{'comment_id':cid,'revision_id':target})
        else:
            if doc['status'] in ('cancelled','superseded'):raise ValueError('This advisory is read-only.')
            cid=int(data.get('comment_id') or 0)
            root=rows(conn,'''SELECT c.* FROM work_comment c JOIN advisory_comment a ON a.comment_id=c.id
                WHERE c.id=? AND a.advisory_id=? AND c.parent_id IS NULL''',(cid,record['id']))
            if not root:raise ValueError('Choose a concern on this advisory.')
            d.require(stage_authority(conn,user,record,'chief') or stage_authority(conn,user,record,'director'),
                      'Only a current reviewer or approver may resolve or reopen a concern.')
            conn.execute('INSERT INTO advisory_concern_event(comment_id,actor_id,disposition,reason,created_at) VALUES (?,?,?,?,?)',
                (cid,user['id'],'resolved' if action=='resolve' else 'open',reason,tz.now_iso()))
            eid=event(conn,doc['id'],user,'advisory_concern_'+action,{'comment_id':cid,'reason':reason})
        conn.execute('INSERT INTO advisory_action_request VALUES (?,?,?,?,?)',(user['id'],key,record['id'],request_hash,eid))
        return aw.get_visible(conn,user,record['id'])


# Owner decision (Dec 2, 2026): advisory emails (step emails and issued copies) have their own switch, which
# only the Super Administrator turns on, so they can go out while other Documents sending stays off.
EMAIL_SETTING='advisory.emails_enabled'


def emails_on(conn):
    return st.get_setting(conn,EMAIL_SETTING,'0')=='1'


def sending_allowed(conn):
    """Advisory emails may go out: Documents sending is on, or the advisory email switch is."""
    return st.get_setting(conn,'documents.sending_enabled','0')=='1' or emails_on(conn)


# Steps that also tell everyone involved (owner decision, Dec 2, 2026): the preparer and their section get an
# email at every step, naming who acted. The Division Chief and Director are told only of the steps that concern
# them (owner decision, Dec 16, 2026): their own turn (sent as an action email), a return, the final approval,
# a withdrawal or cancellation, and the issue.
FYI_STEPS={'advisory_created','advisory_submitted','advisory_rerouted','advisory_endorsed','advisory_returned',
           'advisory_approved','advisory_issued','advisory_withdrawn','advisory_cancelled','advisory_issue_cancelled'}
REVIEWER_FYI_STEPS={'advisory_returned','advisory_approved','advisory_withdrawn','advisory_cancelled','advisory_issued',
                    'advisory_issue_cancelled'}
# A withdrawal or cancellation tells the Division Chief or Director only once the advisory had reached them
# (owner decision, Dec 16, 2026).
REACHED_ONLY={'advisory_withdrawn','advisory_cancelled'}


def reviewers(conn,record):
    """Who reviews this advisory, by name: the packet's Chief and Director once sent, else the current ones."""
    unit=rows(conn,'SELECT name FROM org_unit WHERE id=?',(record['unit_id'],))
    division=unit[0]['name'] if unit else ''
    out={'chief':None,'director':None,'problem':'','changed':False,'division':division}
    current=None
    try:current=routing(conn,record)
    except ValueError as error:out['problem']=str(error)
    review=packet(conn,record)
    ids=(review['chief_id'],review['director_id']) if review else current
    if review and current and current!=ids:
        out['changed']=True
    if ids:
        out['chief']={'id':ids[0],'name':st._account_display_name(conn,ids[0]) or '','title':'Division Chief'+(f', {division}' if division else '')}
        out['director']={'id':ids[1],'name':st._account_display_name(conn,ids[1]) or '','title':'Director'}
    return out


def preparers(conn,record):
    """Account ids of the people who prepare the advisory: the preparer and their section, not its reviewers."""
    import advisory_new
    people={record['initiator_id']}
    if record.get('section_id'):
        section=advisory_new._unit(conn,record['section_id'])
        people|={x['account_id'] for x in advisory_new.section_people(conn,section) if x['account_id']}
    names=reviewers(conn,record)
    people-={names[k]['id'] for k in ('chief','director') if names[k]}
    return {uid for uid in people-{None} if _active(conn,uid)}


def involved(conn,record):
    """Account ids of everyone working on the advisory: preparer, their section, Division Chief, Director."""
    names=reviewers(conn,record)
    people={names[k]['id'] for k in ('chief','director') if names[k]}
    return preparers(conn,record)|{uid for uid in people if _active(conn,uid)}


def _active(conn,uid):
    found=st.get_admin_user_by_id(conn,uid)
    return bool(found and found.get('active'))


def reached(conn,record):
    """Account ids of the reviewers the current submission reached: the Chief once sent, the Director once endorsed."""
    review=packet(conn,record)
    if not review:return set()
    out={review['chief_id']}
    if conn.execute('''SELECT 1 FROM advisory_decision a JOIN document_review r ON r.id=a.review_id
            WHERE a.packet_id=? AND a.stage='chief' AND r.decision='endorsed' ''',(review['id'],)).fetchone():
        out.add(review['director_id'])
    return out


def notify(conn,doc,eid,kind):
    record=aw.for_document(conn,doc['id'])
    targets=[]
    if kind in ('advisory_submitted','advisory_rerouted','advisory_endorsed'):targets=[doc['reviewer_id']]
    elif kind in ('advisory_returned','advisory_approved'):
        targets=[record['initiator_id']]
        if kind=='advisory_returned':     # everyone who can make the changes is asked to (owner decision, Dec 16, 2026)
            targets+=sorted(preparers(conn,record))
        if kind=='advisory_approved':     # and everyone who can issue it, its section included (Dec 16, 2026)
            import advisory_distribution
            targets+=sorted(uid for uid in preparers(conn,record) if advisory_distribution.can_issue(conn,{'id':uid},record))
        if kind=='advisory_approved':
            targets += [r[0] for r in conn.execute("SELECT user_id FROM document_access WHERE document_id=? AND source='advisory_release'",(doc['id'],)) if p.has_role(conn,{'id':r[0]},'records',record['unit_id'])]
    elif kind not in FYI_STEPS:return
    for uid in set(targets)-{None}:
        if p.can_view(conn,{'id':uid},doc):
            conn.execute('''INSERT OR IGNORE INTO document_notice(document_id,event_id,user_id,kind,dedup_key,due_at)
                VALUES (?,?,?,?,?,?)''',(doc['id'],eid,uid,kind,f'advisory:{eid}:{uid}',tz.now_iso()))
    if kind in FYI_STEPS and record.get('kind'):
        actor=conn.execute('SELECT actor_id FROM document_event WHERE id=?',(eid,)).fetchone()
        people=involved(conn,record)
        if kind not in REVIEWER_FYI_STEPS or kind in REACHED_ONLY:
            names=reviewers(conn,record)
            skip={names[k]['id'] for k in ('chief','director') if names[k]}
            people-=skip-(reached(conn,record) if kind in REACHED_ONLY else set())
        for uid in people-set(targets)-{actor[0] if actor else None}:
            conn.execute('''INSERT OR IGNORE INTO document_notice(document_id,event_id,user_id,kind,dedup_key,due_at)
                VALUES (?,?,?,?,?,?)''',(doc['id'],eid,uid,'advisory_fyi:'+kind[len('advisory_'):],f'advisory:{eid}:{uid}',tz.now_iso()))


# What happened, in the words the email uses. `you` is the reader's own role when the step was sent to them.
_STEP_WORDS={'created':'started a new advisory','submitted':'sent it to the Division Chief for review',
             'rerouted':'restarted the review with the current Division Chief and Director',
             'endorsed':'endorsed it to the Director for final approval','returned':'sent it back for revision',
             'approved':'gave final approval','issued':'issued it',
             'withdrawn':'took this advisory back to edit','cancelled':'cancelled this advisory; it will not be issued',
             'issue_cancelled':'cancelled this issued advisory'}
_STEP_TO_YOU={'submitted':'sent this advisory to you for review','rerouted':'restarted the review and sent this advisory to you',
              'endorsed':'endorsed this advisory to you for final approval','returned':'sent this advisory back for revision'}
# Steps that ask the Division Chief or Director to decide (owner decision, Dec 16, 2026): these say so in the subject.
_DECIDE={'submitted','rerouted','endorsed'}


def notice_email(conn,doc,notice,link):
    """Subject, text and HTML for an advisory email: a greeting, what happened and what the reader does next,
    a short summary of the advisory (owner decision, Dec 16, 2026) and the button to open it."""
    import mailer
    from mailer import _e
    record=aw.for_document(conn,doc['id'])
    details=json.loads(record.get('details_json') or '{}')
    title=details.get('title') or doc.get('subject') or 'Advisory'
    kind=notice['kind']; fyi=kind.startswith('advisory_fyi:')
    step=kind.split(':',1)[1] if fyi else kind[len('advisory_'):]
    event_row=rows(conn,'SELECT actor_id FROM document_event WHERE id=?',(notice['event_id'],)) if notice.get('event_id') else []
    actor_id=event_row[0]['actor_id'] if event_row else None
    actor=(st._account_display_name(conn,actor_id) if actor_id else '') or 'Office Connect'
    reader=notice.get('user_id'); reader_name=st._account_display_name(conn,reader) if reader else ''
    names=reviewers(conn,record)
    chief=names['chief']; director=names['director']
    role=''
    if chief and actor_id==chief['id']:role=f" ({chief['title']})"
    elif director and actor_id==director['id']:role=' (Director)'
    words=_STEP_TO_YOU.get(step) if not fyi and (step in _DECIDE or step=='returned') else None
    happened=f"{actor}{role} {words or _STEP_WORDS.get(step,step.replace('_',' '))}."
    preparer={'id':record['initiator_id'],'name':st._account_display_name(conn,record['initiator_id']) or ''}
    if step=='approved' and fyi:
        happened+=" The preparing section can now issue it."
    if step=='issued' and notice.get('event_id'):        # who it reached (owner decision, Dec 16, 2026)
        found=conn.execute('SELECT detail_json FROM document_event WHERE id=?',(notice['event_id'],)).fetchone()
        count=json.loads(found[0] or '{}').get('recipient_count') if found else None
        if count:happened=f"{actor}{role} issued it and emailed it to {count} address{'' if count==1 else 'es'}."
    decide=not fyi and step in _DECIDE
    final=decide and director and reader==director['id']
    if decide:
        heading='An advisory needs your final approval' if final else 'An advisory needs your review'
        action=('Please review it and give final approval. Once you approve it, it is ready to issue.' if final else
                'Please review it and endorse it or send it back with comments. Once you endorse it, it goes to '
                +((director['name'] or 'the Director') if director else 'the Director')+' for final approval.')
    elif step=='returned' and not fyi:
        heading='An advisory was sent back for revision'
        action=('Please make the changes and send it again. It will go back to '
                +(f"{chief['name']}, the Division Chief," if chief and chief['name'] else 'the Division Chief')+' for review.')
    elif step=='approved' and not fyi:
        heading='An advisory is approved and ready to issue'
        action='Please issue it. You will see exactly who gets it before anything is sent.'
    elif step=='issued':
        heading='An advisory was issued'
        action=''
    elif step in ('withdrawn','cancelled','issue_cancelled'):
        heading={'withdrawn':'An advisory was withdrawn from review','cancelled':'An advisory was cancelled',
                 'issue_cancelled':'An issued advisory was cancelled'}[step]
        action=''
        if step=='withdrawn' and reader in {(chief or {}).get('id'),(director or {}).get('id')}:
            action=('You do not need to review it now. It will come back to '
                    +(f"{chief['name']}, the Division Chief," if chief and chief['name'] else 'the Division Chief')
                    +' once it is sent again.')
        elif step=='cancelled' and reader in {(chief or {}).get('id'),(director or {}).get('id')}:
            action='No action is needed from you.'
        if step=='issue_cancelled' and notice.get('event_id'):
            found=conn.execute('SELECT detail_json FROM document_event WHERE id=?',(notice['event_id'],)).fetchone()
            issue_id=json.loads(found[0] or '{}').get('issue_id') if found else None
            told=conn.execute('SELECT COUNT(*) FROM advisory_cancel_notice WHERE issue_id=?',(issue_id,)).fetchone()[0] if issue_id else 0
            if told:
                happened+=(' Everyone it was sent to is being emailed that it is cancelled ('
                           +f"{told} address{'' if told==1 else 'es'}).")
    else:
        heading='Advisory update'
        action=''
    number=record['number']
    subject=(f"For your approval: Advisory {number} – {title}" if decide else
             f"Returned for revision: Advisory {number} – {title}" if step=='returned' and not fyi else
             f"Approved – ready to issue: Advisory {number} – {title}" if step=='approved' and not fyi else
             f"Withdrawn from review: Advisory {number} – {title}" if step=='withdrawn' else
             f"Cancelled: Advisory {number} – {title}" if step in ('cancelled','issue_cancelled') else
             f"Advisory {number}: {title}")[:150]
    # The reviewer's note travels with a return or the final approval (owner decision, Dec 16, 2026), in the action
    # email and the FYI.
    note=''
    if step in ('returned','approved','withdrawn','cancelled','issue_cancelled') and notice.get('event_id'):
        found=conn.execute('SELECT detail_json FROM document_event WHERE id=?',(notice['event_id'],)).fetchone()
        note=(json.loads(found[0] or '{}').get('reason') or '').strip() if found else ''

    def person(who):
        if not who:return ''
        return (who['name'] or '')+(' (you)' if who['id']==reader else '')
    import advisory_new
    section=advisory_new._unit(conn,record.get('section_id')) if record.get('section_id') else None
    office=', '.join(x for x in ((section or {}).get('name'),names['division']) if x)
    summary=[('Advisory no.',number),('Title',title),('Prepared by',person(preparer)+(f' – {office}' if office else '')),
             ('Division Chief',person(chief)),('Director',person(director))]
    summary=[(k,v) for k,v in summary if v]
    # Dates, venue and the rest are read from the PDF of the copy this step concerned, not from the saved form, which
    # can differ when the Slides file was edited directly (owner decision, Dec 16, 2026).
    words='' if step in ('withdrawn','cancelled','issue_cancelled') else revision_text(conn,record,notice.get('event_id'))

    greeting=f"Good day, {reader_name}," if reader_name else 'Good day,'
    note_label=f"{'Comments' if step=='returned' else 'Note' if step=='approved' else 'Reason'} from {actor}"
    # The person who issues goes straight to the issue page, which lists everyone before anything is sent.
    issue=step=='approved' and not fyi
    button,target=('Issue the advisory',link.rstrip('/')+'/issue') if issue else ('Open the advisory',link)
    comments=[f"{note_label}:",*('  '+x for x in note.splitlines()),''] if note else []
    said=['What the advisory says:','-'*40,words,'-'*40,''] if words else []
    lines=([greeting,'',happened]+([action] if action else [])+['']+comments+said+[f"{k}: {v}" for k,v in summary]
           +['',f"{button}: {target}"])
    cells=''.join(
        f'<tr><td style="padding:6px 12px 6px 0; font-family:Arial,Helvetica,sans-serif; font-size:13px; color:{mailer._SOFT}; '
        f'vertical-align:top; white-space:nowrap;">{_e(k)}</td><td style="padding:6px 0; font-family:Arial,Helvetica,sans-serif; '
        f'font-size:14px; color:{mailer._INK}; vertical-align:top;">{_e(v)}</td></tr>' for k,v in summary)
    table=(f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin:18px 0 4px; '
           f'border-top:1px solid {mailer._BORDER}; border-bottom:1px solid {mailer._BORDER};">{cells}</table>')
    intro=_e(happened)+(f'<br><br><strong>{_e(action)}</strong>' if action else '')
    box=(f'<div style="margin:18px 0 0; padding:12px 14px; background:{mailer._BG}; border-left:3px solid {mailer._ACCENT}; '
         f'border-radius:4px;"><p style="margin:0 0 6px; font-family:Arial,Helvetica,sans-serif; font-size:13px; '
         f'color:{mailer._SOFT};">{_e(note_label)}</p><p style="margin:0; font-family:Arial,Helvetica,sans-serif; '
         f'font-size:15px; line-height:1.5; color:{mailer._INK}; white-space:pre-line;">{_e(note)}</p></div>') if note else ''
    text_box=(f'<p style="margin:20px 0 6px; font-family:Arial,Helvetica,sans-serif; font-size:13px; color:{mailer._SOFT};">'
              f'What the advisory says</p><div style="padding:14px 16px; background:#ffffff; border:1px solid {mailer._BORDER}; '
              f'border-radius:8px; font-family:Arial,Helvetica,sans-serif; font-size:14px; line-height:1.55; color:{mailer._INK}; '
              f'white-space:pre-line;">{_e(words)}</div>') if words else ''
    html=mailer._email_html(greeting=greeting,heading=heading,intro=intro,cta_label=button,link=target,
                            extra_html=box+text_box+table)
    return subject,'\n'.join(lines),html


def revision_text(conn,record,event_id):
    """The words on the PDF of the revision a step concerned (the current one when the step names none)."""
    import advisory_distribution
    detail=conn.execute('SELECT detail_json FROM document_event WHERE id=?',(event_id,)).fetchone() if event_id else None
    revision=(json.loads(detail[0] or '{}').get('revision_id') if detail else None) or record.get('current_revision')
    if not revision:return ''
    found=conn.execute('''SELECT f.data,f.sha256 FROM advisory_artifact f JOIN advisory_revision r ON r.id=f.revision_id
        WHERE r.advisory_id=? AND r.id=? AND f.format='pdf' ''',(record['id'],revision)).fetchone()
    if not found or aw.digest(found[0])!=found[1]:return ''
    return advisory_distribution.pdf_text(found[0])


def notice_current(conn,doc,notice):
    if notice['kind'].startswith('advisory_fyi:'):return True        # a record of what happened; still true later
    record=aw.for_document(conn,doc['id'])
    detail=conn.execute('SELECT detail_json FROM document_event WHERE id=?',(notice['event_id'],)).fetchone()
    if not record or not detail or json.loads(detail[0]).get('packet_id')!=record['active_packet']:return False
    kind=notice['kind']
    if kind in ('advisory_submitted','advisory_rerouted','advisory_endorsed'):
        try:
            current=packet(conn,record)
            if routing(conn,record)!=(current['chief_id'],current['director_id']):return False
        except ValueError:return False
        return doc['status']=='in_review' and doc['reviewer_id']==notice['user_id']
    return doc['status']==('approved' if kind=='advisory_approved' else 'changes_requested')


def screen(conn,user,record,comments_before=0,actions_before=0):
    doc=d.get(conn,user,record['document_id']); review=packet(conn,record)
    actions=[];problem=''
    if user['id']==record['initiator_id']:
        if doc['status'] in ('draft','changes_requested'):actions.append(('submit','Send to Division Chief'))
        if doc['status'] in ('in_review','approved','changes_requested'):actions.append(('withdraw','Take it back to edit'))
        if doc['status']=='in_review':actions.append(('reroute','Restart review with the current Chief and Director'))
        if doc['status'] in ('draft','in_review','approved','changes_requested'):actions.append(('cancel','Cancel this advisory'))
    if doc['status']=='in_review':
        try:
            chief,director=routing(conn,record)
            if review and (chief!=review['chief_id'] or director!=review['director_id']):problem='The Division Chief or Director changed since this was sent. The person who started it should press "Restart review with the current Chief and Director".'
            if not problem and user['id']==doc['reviewer_id']:
                actions += [('endorse','Endorse to the Director')] if doc['review_class']=='chief' else [('approve','Approve')]
                actions.append(('return','Send back with comments'))
        except ValueError as error:problem=str(error)
    discussion=[]
    if record.get('case_id'):
        discussion=rows(conn,'''SELECT a.revision_id,c.id,c.parent_id,u.username AS author,r.body,c.created_at,
            COALESCE((SELECT disposition FROM advisory_concern_event e WHERE e.comment_id=c.id ORDER BY id DESC LIMIT 1),'open') AS concern
            FROM advisory_comment a JOIN work_comment c ON c.id=a.comment_id JOIN admin_user u ON u.id=c.author_id
            JOIN work_comment_revision r ON r.comment_id=c.id AND r.revision=(SELECT MAX(revision) FROM work_comment_revision WHERE comment_id=c.id)
            WHERE a.advisory_id=? AND (?=0 OR c.id<?) ORDER BY c.id DESC LIMIT 31''',(record['id'],comments_before,comments_before))
    can_resolve=False
    try:can_resolve=stage_authority(conn,user,record,'chief') or stage_authority(conn,user,record,'director')
    except ValueError:pass
    timeline=rows(conn,'''SELECT e.id,e.action,e.detail_json,e.occurred_at,e.actor_id,u.username AS author FROM document_event e
        LEFT JOIN admin_user u ON u.id=e.actor_id WHERE document_id=? AND (?=0 OR e.id<?) ORDER BY e.id DESC LIMIT 31''',(doc['id'],actions_before,actions_before))
    names=reviewers(conn,record)
    for entry in timeline:
        entry['detail']=json.loads(entry['detail_json'])
        # Say whose Chief or Director acted, by name (Dec 2, 2026).
        if entry['actor_id']:
            role=(' (Division Chief)' if names['chief'] and entry['actor_id']==names['chief']['id'] else
                  ' (Director)' if names['director'] and entry['actor_id']==names['director']['id'] else
                  ' (preparer)' if entry['actor_id']==record['initiator_id'] else '')
            entry['author']=(st._account_display_name(conn,entry['actor_id']) or entry['author'])+role
    notices=rows(conn,'''SELECT n.id,n.state,n.kind,u.username AS recipient FROM document_notice n
        JOIN admin_user u ON u.id=n.user_id WHERE n.document_id=? ORDER BY n.id DESC LIMIT 30''',(doc['id'],))
    return {'notices':notices,'actions':actions,'routing_problem':problem,'stage':doc['review_class'] if doc['status']=='in_review' else None,
            'discussion':discussion[:30],'older_comments':discussion[29]['id'] if len(discussion)>30 else None,
            'can_resolve':can_resolve,'timeline':timeline[:30],'older_actions':timeline[29]['id'] if len(timeline)>30 else None,'status':doc['status'],
            'can_comment':bool(record.get('case_id')) and doc['status'] not in ('cancelled','superseded')}


def guidance(conn,user,doc):
    record=aw.for_document(conn,doc['id'])
    owner=doc['reviewer_id'] if doc['status']=='in_review' else record['initiator_id']
    title={'draft':'Prepare the advisory','changes_requested':'Address review feedback',
           'approved':'Prepare issuance','cancelled':'Advisory cancelled'}.get(doc['status'],'Review the advisory')
    role=('Division Chief' if doc['review_class']=='chief' else 'Director') if doc['status']=='in_review' else 'Initiator'
    import advisory_distribution
    if doc['status']=='approved' and advisory_distribution.can_issue(conn,user,record):owner=user['id'];role='Authorized issuer'
    stage='review' if doc['status']=='in_review' else doc['status']
    if doc['status']=='issued':
        attention=conn.execute("SELECT 1 FROM advisory_delivery a JOIN document_job j ON j.id=a.job_id WHERE j.document_id=? AND j.state IN ('failed','unknown') AND NOT EXISTS (SELECT 1 FROM advisory_issue_action stop WHERE stop.issue_id=a.issue_id AND stop.action IN ('cancelled','superseded')) AND NOT EXISTS (SELECT 1 FROM advisory_delivery newer JOIN document_job n ON n.id=newer.job_id WHERE newer.issue_id=a.issue_id AND newer.recipient=a.recipient AND n.rowid>j.rowid)",(doc['id'],)).fetchone()
        stage='delivery_partial' if attention else 'complete'
        title='Check advisory delivery' if attention else 'Advisory issued'
    enabled=aw.available(conn)
    allowed=enabled and owner==user['id'] and doc['status'] not in ('cancelled','superseded') and stage!='complete'
    return {'stage':stage, 'title':title,
            'message':'Open the advisory to see its exact revision, feedback and available actions.',
            'owner_id':owner,'owner_role':role,'action':({'label':'Open advisory','href':'/advisories/'+str(record['id'])} if allowed else None),
            'blocker':None,'contributions':[]}

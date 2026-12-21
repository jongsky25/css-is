"""Focused intake screens, authenticated with the existing Documents session."""
import documents_navigation as navigation
import documents_understanding as understanding
import asyncio
import json
from urllib.parse import parse_qs, urlencode, urlsplit
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
import documents as d
import documents_permissions as p
import documents_intake as intake
import documents_intake_sort as sorting
import documents_routing as routing
import documents_intake_ai as intake_ai
import documents_intake_learning as learning
import documents_intake_digest as digest
import documents_gmail_settings as gmail_settings
import documents_external as external
import documents_sync as sync_jobs
from documents_routes import csrf
from documents_storage import rows
import tzutil as tz


BULK_CONFIRM_LIMIT=10


def queue_return(request):
    """The queue view a one-tap action came from, or the default Waiting view."""
    origin=urlsplit(navigation.safe_return(request.query_params.get('return_to','')))
    if origin.path!='/documents/intake': return '/documents/intake'
    return origin.path+('?'+origin.query if origin.query else '')+('#'+origin.fragment if origin.fragment else '')


def with_params(location,**values):
    location,_,fragment=location.partition('#')
    return location+('&' if '?' in location else '?')+urlencode(values)+('#'+fragment if fragment else '')


def make_router(templates,get_conn):
    router=APIRouter()

    def context(request,conn,**values):
        user=p.actor(conn,request.state.user)
        return {**navigation.context(request),'nav_active':'documents','enabled':d.enabled(conn),'csrf':csrf(request),'error':'',
                'focus_areas':understanding.FOCUS_AREAS,'submitted':{},'intake_access':intake.can_review(conn,user),'is_director':p.director(conn,user),
                'workflow_admin':p.has_role(conn,user,'workflow_admin'),'archive_admin':p.has_role(conn,user,'workflow_admin'),**values}

    def render(request,conn,template_name,status=200,**values):
        response=templates.TemplateResponse(request,'documents/'+template_name+'.html',context(request,conn,**values),status_code=status)
        response.headers['Cache-Control']='no-store'
        return response

    def queue_page(request,conn,error='',status=200):
        user=intake.reviewer(conn,request.state.user)
        page=max(1,int(request.query_params.get('page','1')))
        state=request.query_params.get('state','waiting')
        if state not in ('waiting','attention','registered','dismissed'): state='waiting'
        now=tz.now_iso()
        query=intake.queue_query(request.query_params.get('q',''))
        review=intake.review_filter(state,request.query_params.get('review','all'))
        lane=intake.lane_filter(state,request.query_params.get('lane','all'))
        items,more,counts=intake.list_page(conn,user,state,page,review,now=now,query=query,lane=lane)
        review_counts=intake.review_counts(conn,user,state,now=now,query=query,lane=lane) if state in ('waiting','attention') else {}
        lane_counts=intake.lane_counts(conn,user,state,now=now,query=query)
        if state in ('waiting','attention'):
            compiled=routing.compile_rules(conn)
            bodies=dict(conn.execute('SELECT id,body_text FROM document_intake_email WHERE id IN (SELECT value FROM json_each(?))',
                                     (json.dumps([i['email_id'] for i in items if i['email_id']]),)))
            for i in items:
                if i['email_id']:
                    i['routing']=routing.suggest(conn,i['email_subject'],bodies.get(i['email_id'],''),
                                                 (i['labels'].get('type') or {}).get('value',''),compiled=compiled)
        return render(request,conn,'intake_queue',status,items=items,more=more,page=page,state=state,lane=lane,lanes=intake.LANES,
                      lane_counts=lane_counts,bulk_limit=BULK_CONFIRM_LIMIT,
                      counts=counts,query=query,review=review,review_counts=review_counts,config=intake.settings(conn),sync_progress=sync_jobs.progress(conn),now=now,error=error)

    def review_page(request,conn,item_id,error='',status=200,values=None):
        item=intake.get(conn,request.state.user,item_id)
        if item['email_id'] and not item['email_primary']:
            return RedirectResponse(navigation.return_to_record(request,'/documents/intake/'+str(item['email']['primary_intake_id'])),status_code=303)
        if item['document_id']:
            d.get(conn,request.state.user,item['document_id'])
            return RedirectResponse(navigation.return_to_record(request,'/documents/'+str(item['document_id'])),status_code=303)
        editable=item['state'] in ('waiting','attention') and item['claimed_by']==request.state.user['id'] and (item['claim_until'] or '')>tz.now_iso()
        candidates=rows(conn,"""SELECT id,original_name,revision FROM document_intake WHERE id<>? AND state='waiting' AND email_id IS NULL
            AND (claimed_by IS NULL OR claimed_by=? OR claim_until<=?) ORDER BY id LIMIT 30""",
                        (item_id,request.state.user['id'],tz.now_iso()))
        possible_duplicates=[doc for doc in rows(conn,'''SELECT DISTINCT d.* FROM document d JOIN document_intake i
            ON i.document_id=d.id WHERE i.content_key=? AND i.id<>? LIMIT 30''',(item['content_key'],item_id))
            if p.can_view(conn,request.state.user,doc)]
        conversation=sorting.replies(conn,item['email_id']) if item['email_id'] else []
        grouped_under=None
        if item['email_id'] and item['email']['thread_head_id']:
            head=conn.execute('SELECT primary_intake_id FROM document_intake_email WHERE id=?',(item['email']['thread_head_id'],)).fetchone()
            grouped_under={'intake_id':head[0]} if head else None
        repeats=sorting.repeats(conn,item['email_id']) if item['email_id'] else []
        suggestion=(routing.suggest(conn,item['email']['subject'],item['email']['body_text'],(item['labels'].get('type') or {}).get('value',''))
                    if item['email_id'] else None)
        return render(request,conn,'intake_review',status,item=item,values=item['draft'] if values is None else values,
                      conversation=conversation,grouped_under=grouped_under,repeats=repeats,routing=suggestion,
                      ai_available=intake_ai.available(conn),
                      editable=editable,candidates=candidates,error=error,possible_duplicates=possible_duplicates,
                      can_read_source=item['mime_type'] in intake.OCR_MIMES and (not item['email_id'] or bool(item['email_files'])),
                      claimant=conn.execute('SELECT username FROM admin_user WHERE id=?',(item['claimed_by'],)).fetchone(),now=tz.now_iso())

    async def posted(request):
        import hmac
        import auth
        from urllib.parse import parse_qs
        raw=await request.body()
        if len(raw)>65536: raise ValueError('Review form is too large.')
        data={k:v[-1] for k,v in parse_qs(raw.decode(),keep_blank_values=True).items()}
        if not request.cookies.get(auth.COOKIE_NAME) or not hmac.compare_digest(data.pop('csrf',''),csrf(request)):
            raise p.Denied('The form expired. Reload and try again.')
        return data

    @router.get('/documents/intake',response_class=HTMLResponse)
    def queue(request:Request):
        conn=get_conn()
        try: return queue_page(request,conn)
        except (ValueError,p.Denied) as exc: return HTMLResponse(str(exc),status_code=403 if isinstance(exc,p.Denied) else 400)
        finally: conn.close()

    @router.get('/documents/intake/settings',response_class=HTMLResponse)
    def settings_page(request:Request):
        conn=get_conn()
        try:
            user=intake.reviewer(conn,request.state.user)
            d.require(p.has_role(conn,user,'workflow_admin'))
            return render(request,conn,'intake_settings',config=intake.settings(conn),
                          gmail=gmail_settings.settings(conn),records_accounts=gmail_settings.records_accounts(conn),
                          bulk=intake.bulk_status(conn,user))
        except p.Denied as exc: return HTMLResponse(str(exc),status_code=403)
        finally: conn.close()

    @router.post('/documents/intake/sort')
    async def sort_queue(request:Request):
        conn=get_conn()
        try:
            data=await posted(request)
            action=data.get('action','sort')
            if action in ('on','off'):
                sorting.configure(conn,request.state.user,'yes' if action=='on' else '')
                return RedirectResponse('/documents/intake/settings?autosort='+action+'#sorting',status_code=303)
            counts=sorting.sort_queue(conn,request.state.user)
            return RedirectResponse('/documents/intake/settings?sorted_noise=%d&sorted_grouped=%d&sorted_labelled=%d#sorting'%(counts['noise'],counts['grouped'],counts.get('labelled',0)),status_code=303)
        except p.Denied as exc:
            return HTMLResponse(str(exc),status_code=403)
        except ValueError as exc:
            return HTMLResponse(str(exc),status_code=409 if isinstance(exc,d.Conflict) else 400)
        finally: conn.close()

    def routing_page(request,conn,status=200,error='',saved=''):
        routing.administrator(conn,request.state.user)
        routing.seed(conn)
        trial=request.query_params.get('try','')[:500]
        return render(request,conn,'intake_routing',status,keywords=routing.keywords(conn),units=routing.units(conn),
                      focal=routing.focal(conn),usage=routing.usage(conn),changes=routing.changes(conn),trial=trial,
                      trial_result=routing.suggest(conn,trial) if trial.strip() else None,error=error,saved=saved,
                      people=rows(conn,"SELECT u.id,COALESCE(NULLIF(r.name,''),u.username) AS name FROM admin_user u LEFT JOIN resource_person r ON r.id=u.rp_id WHERE u.active=1 ORDER BY name"))

    def digest_page(request,conn,status=200,error='',saved=False):
        user=intake.reviewer(conn,request.state.user)
        return render(request,conn,'intake_digest',status,pref=digest.preferences(conn,user),today=digest.summary(conn,user),
                      deliveries=digest.history(conn,user),email_available=digest.available(conn),error=error,saved=saved)

    @router.get('/documents/intake/digest',response_class=HTMLResponse)
    def digest_get(request:Request):
        conn=get_conn()
        try: return digest_page(request,conn,saved=request.query_params.get('saved')=='1')
        except p.Denied as exc: return HTMLResponse(str(exc),status_code=403)
        finally: conn.close()

    @router.post('/documents/intake/digest')
    async def digest_post(request:Request):
        conn=get_conn()
        try:
            data=await posted(request)
            digest.save(conn,request.state.user,data.get('revision',''),data.get('bell',''),data.get('email',''))
            return RedirectResponse('/documents/intake/digest?saved=1',status_code=303)
        except p.Denied as exc:
            return HTMLResponse(str(exc),status_code=403)
        except (ValueError,d.Conflict) as exc:
            if conn.in_transaction: conn.rollback()
            return digest_page(request,conn,409 if isinstance(exc,d.Conflict) else 400,error=str(exc))
        finally: conn.close()

    @router.get('/documents/intake/learning',response_class=HTMLResponse)
    def learning_get(request:Request):
        conn=get_conn()
        try:
            learning.viewer(conn,request.state.user)
            month=learning.month_of(request.query_params.get('month',''))
            return render(request,conn,'intake_learning',report=learning.report(conn,month),months=learning.months(conn))
        except p.Denied as exc: return HTMLResponse(str(exc),status_code=403)
        finally: conn.close()

    @router.get('/documents/intake/routing',response_class=HTMLResponse)
    def routing_get(request:Request):
        conn=get_conn()
        try: return routing_page(request,conn,saved=request.query_params.get('saved',''))
        except p.Denied as exc: return HTMLResponse(str(exc),status_code=403)
        finally: conn.close()

    @router.post('/documents/intake/routing')
    async def routing_post(request:Request):
        conn=get_conn()
        try:
            data=await posted(request)
            action=data.get('action','')
            user=request.state.user
            if action=='add': routing.add(conn,user,data.get('unit_id'),data.get('keyword'))
            elif action=='remove': routing.remove(conn,user,data.get('keyword_id','0'))
            elif action=='move': routing.move(conn,user,data.get('keyword_id','0'),data.get('unit_id'))
            elif action=='focal': routing.set_focal(conn,user,data.get('focal_id',''))
            elif action=='undo': routing.undo(conn,user,data.get('event_id','0'))
            else: raise ValueError('Choose a supported routing action.')
            return RedirectResponse('/documents/intake/routing?saved='+action+'#'+('changes' if action=='undo' else 'keywords'),status_code=303)
        except p.Denied as exc:
            return HTMLResponse(str(exc),status_code=403)
        except (ValueError,d.Conflict) as exc:
            if conn.in_transaction: conn.rollback()
            return routing_page(request,conn,409 if isinstance(exc,d.Conflict) else 400,error=str(exc))
        finally: conn.close()

    @router.post('/documents/intake/clear')
    async def clear_queue(request:Request):
        conn=get_conn()
        try:
            data=await posted(request)
            if data.get('action')=='restore':
                count=intake.bulk_restore(conn,request.state.user,data.get('event_id','0'))
                return RedirectResponse('/documents/intake/settings?restored=%d#clear'%count,status_code=303)
            count=intake.bulk_dismiss(conn,request.state.user,data.get('reason',''),data.get('before',''),data.get('confirm',''))
            return RedirectResponse('/documents/intake/settings?cleared=%d#clear'%count,status_code=303)
        except p.Denied as exc:
            return HTMLResponse(str(exc),status_code=403)
        except (ValueError,d.Conflict) as exc:
            user=intake.reviewer(conn,request.state.user)
            return render(request,conn,'intake_settings',409 if isinstance(exc,d.Conflict) else 400,config=intake.settings(conn),
                          gmail=gmail_settings.settings(conn),records_accounts=gmail_settings.records_accounts(conn),
                          bulk=intake.bulk_status(conn,user),clear_error=str(exc))
        finally: conn.close()

    @router.post('/documents/intake/settings')
    async def configure(request:Request):
        conn=get_conn()
        try:
            data=await posted(request)
            intake.configure(conn,request.state.user,data)
            return RedirectResponse('/documents/intake',status_code=303)
        except (ValueError,p.Denied) as exc:
            return HTMLResponse(str(exc),status_code=403 if isinstance(exc,p.Denied) else 400)
        finally: conn.close()

    @router.post('/documents/intake/settings/gmail')
    async def configure_gmail(request:Request):
        conn=get_conn()
        data={}
        try:
            gmail_settings.administrator(conn,request.state.user)
            data=await posted(request)
            gmail_settings.configure(conn,request.state.user,data)
            return RedirectResponse('/documents/intake/settings?gmail_saved=1#gmail',status_code=303)
        except p.Denied as exc:
            return HTMLResponse(str(exc),status_code=403)
        except ValueError as exc:
            # Preserve harmless form values; credentials are never accepted here.
            values={key:data.get(key,'') for key in ('mailbox','actor_id','enabled')}
            return render(request,conn,'intake_settings',400,config=intake.settings(conn),
                          gmail=gmail_settings.settings(conn),records_accounts=gmail_settings.records_accounts(conn),
                          gmail_values=values,error=str(exc),bulk=intake.bulk_status(conn,request.state.user))
        finally: conn.close()

    @router.post('/documents/intake/sync')
    async def sync(request:Request):
        conn=get_conn()
        try:
            await posted(request)
            sync_jobs.request_check(conn,request.state.user)
            return RedirectResponse('/documents/intake?checking=1',status_code=303)
        except (ValueError,p.Denied) as exc:
            return HTMLResponse(str(exc),status_code=403 if isinstance(exc,p.Denied) else 400)
        finally: conn.close()

    @router.post('/documents/intake/{item_id:int}/filing/retry')
    async def retry_filing(request:Request,item_id:int):
        conn=get_conn()
        try:
            await posted(request)
            sync_jobs.retry_file(conn,request.state.user,item_id)
            return RedirectResponse('/documents/intake?state=registered',status_code=303)
        except (ValueError,p.Denied) as exc:
            return HTMLResponse(str(exc),status_code=403 if isinstance(exc,p.Denied) else 409 if isinstance(exc,d.Conflict) else 400)
        finally:conn.close()

    def confirm_many(request,picks):
        """Register each picked item with its suggestions; one failure does not stop the others."""
        conn=get_conn()
        done,skipped=[],0
        try:
            for item_id,revision in picks:
                try: done.append(intake.confirm_suggestions(conn,request.state.user,item_id,revision)['number'])
                except p.Denied: raise
                except Exception:
                    if conn.in_transaction: conn.rollback()
                    skipped+=1
                    # Leave nothing claimed by a failed one-tap attempt.
                    conn.execute('UPDATE document_intake SET claimed_by=NULL,claim_until=NULL WHERE id=? AND claimed_by=? AND document_id IS NULL',
                                 (item_id,request.state.user['id']))
                    conn.commit()
            return done,skipped
        finally: conn.close()

    @router.post('/documents/intake/confirm')
    async def confirm_bulk(request:Request):
        try:
            data=await posted(request)
            picks=[(int(key.split(':')[1]),int(value)) for key,value in data.items() if key.startswith('item:')]
            if not picks: raise ValueError('Choose at least one item to confirm.')
            if len(picks)>BULK_CONFIRM_LIMIT: raise ValueError('Confirm up to %d items at a time.'%BULK_CONFIRM_LIMIT)
        except p.Denied as exc: return HTMLResponse(str(exc),status_code=403)
        except ValueError as exc: return HTMLResponse(str(exc),status_code=400)
        back=queue_return(request)
        try: done,skipped=await external.run(confirm_many,request,picks)
        except (external.Busy,external.Unconfirmed) as exc: return external.failure_response(request,back,exc)
        except p.Denied as exc: return HTMLResponse(str(exc),status_code=403)
        return RedirectResponse(with_params(back,confirmed_count=len(done),skipped=skipped),status_code=303)

    @router.get('/documents/intake/{item_id:int}',response_class=HTMLResponse)
    def review(request:Request,item_id:int):
        conn=get_conn()
        try: return review_page(request,conn,item_id)
        except p.Denied as exc: return HTMLResponse(str(exc),status_code=403)
        finally: conn.close()

    def handle(request,item_id,data):
        conn=get_conn()
        try:
            action=data.get('action','save');rev=int(data['revision']);user=request.state.user
            if action=='requeue': intake.requeue(conn,user,item_id,rev)
            elif action=='separate': sorting.separate(conn,user,item_id)
            elif action=='claim': intake.claim(conn,user,item_id,rev)
            elif action in ('register','register_next'):
                attachments=[(key.split(':')[1],value) for key,value in data.items() if key.startswith('attach:')]
                doc=intake.register(conn,user,item_id,rev,data,attachments)
                if action=='register_next':
                    origin=urlsplit(navigation.safe_return(request.query_params.get('return_to','')))
                    source=parse_qs(origin.query) if origin.path=='/documents/intake' else {}
                    state=source.get('state',['waiting'])[0]
                    state=state if state in ('waiting','attention') else 'waiting'
                    review=intake.review_filter(state,source.get('review',['all'])[0])
                    query=intake.queue_query(source.get('q',[''])[0])
                    lane=intake.lane_filter(state,source.get('lane',['all'])[0])
                    following=intake.next_review(conn,user,state,review,query,lane)
                    if following:
                        try:
                            intake.claim(conn,user,following['id'],following['revision'])
                            return RedirectResponse(navigation.return_to_record(request,'/documents/intake/'+str(following['id'])+'?registered=1'),status_code=303)
                        except d.Conflict: pass
                    destination='/documents/intake?'+urlencode({'state':state,'review':review,**({'lane':lane} if lane!='all' else {}),'q':query,'registered':'1'})
                    return RedirectResponse(destination,status_code=303)
                return RedirectResponse(navigation.return_to_record(request,'/documents/'+str(doc['id'])),status_code=303)
            elif action=='ai_read':
                intake.reviewer(conn,user)
                item=intake.get(conn,user,item_id)
                if not item['email_id']: raise ValueError('AI reading is for emails.')
                result=intake_ai.read(conn,item['email'],intake.reviewer(conn,user))
                outcome='not_needed' if result is None else result['state']
                return RedirectResponse(navigation.return_to_record(request,'/documents/intake/'+str(item_id)+'?ai='+outcome),status_code=303)
            elif action=='confirm':
                doc=intake.confirm_suggestions(conn,user,item_id,rev)
                return RedirectResponse(with_params(queue_return(request),confirmed=doc['number']),status_code=303)
            elif action in ('save','release','attention','dismiss','extract','reread','apply','read_fill','reread_fill'):
                saved=intake.save(conn,user,item_id,rev,data,action if action in ('release','attention','dismiss') else 'save')
                if action in ('extract','reread','read_fill','reread_fill'):
                    intake.extract(conn,user,item_id,saved['revision'],force=action in ('reread','reread_fill'),
                                   fill_empty=action in ('read_fill','reread_fill'))
                if action=='apply':
                    # Apply to empty inputs only; never overwrite a reviewer's corrections.
                    values=saved['draft']
                    for key,value in saved['suggestions'].get('suggestions',{}).items():
                        if key in intake.FIELDS and not values.get(key): values[key]=value
                    intake.save(conn,user,item_id,saved['revision'],values)
                if action in ('release','attention','dismiss'):
                    return RedirectResponse(navigation.safe_return(request.query_params.get('return_to','')) or '/documents/intake',status_code=303)
            else: raise ValueError('Choose a supported review action.')
            return RedirectResponse(navigation.return_to_record(request,'/documents/intake/'+str(item_id)),status_code=303)
        except (ValueError,KeyError) as exc:
            if conn.in_transaction: conn.rollback()
            if isinstance(exc,p.Denied): return HTMLResponse(str(exc),status_code=403)
            # Reload current permissions before displaying submitted content.
            return review_page(request,conn,item_id,error=str(exc),status=409 if isinstance(exc,d.Conflict) else 400,
                               values=None if data.get('action')=='confirm' else {k:v for k,v in data.items() if k in intake.FIELDS})
        except Exception:
            if conn.in_transaction: conn.rollback()
            return review_page(request,conn,item_id,error='Drive could not complete this action. Your saved review is retained; retry or enter details manually.',status=400)
        finally: conn.close()

    @router.post('/documents/intake/{item_id:int}')
    async def review_action(request:Request,item_id:int):
        try: data=await posted(request)
        except (ValueError,p.Denied) as exc: return HTMLResponse(str(exc),status_code=403 if isinstance(exc,p.Denied) else 400)
        # OCR and Drive checks execute off the event loop, with a connection owned
        # by that worker thread. No SQLite transaction spans external I/O.
        if data.get('action') in ('extract', 'reread', 'read_fill', 'reread_fill', 'register', 'register_next', 'confirm'):
            try:
                return await external.run(handle, request, item_id, data)
            except (external.Busy, external.Unconfirmed) as exc:
                return external.failure_response(request, f'/documents/intake/{item_id}', exc)
        return await asyncio.to_thread(handle,request,item_id,data)

    return router

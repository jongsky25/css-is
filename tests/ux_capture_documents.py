"""Screenshot audit of the Documents screens (not part of the normal suite).

The file name does not start with ``test_``, so ordinary pytest runs and CI skip it.
Run it explicitly to capture before/after evidence for docs/DOCUMENTS_SIMPLIFICATION_PLAN.md:

    .venv/bin/python scripts/cloud_workspace.py test tests/ux_capture_documents.py -p no:randomly

It seeds synthetic records into the isolated test database only, never sends anything,
and writes PNGs plus metrics.json to <temp dir>/ux-documents (normally /tmp/ux-documents).
Copy that folder elsewhere before rerunning; each run overwrites it.
"""
import json
import os
import tempfile
from urllib.parse import urlsplit

import documents as d
from tests.test_document_guidance_browser import browser  # noqa: F401  (fixture)
from tests.test_document_intake_friction import intake_http  # noqa: F401  (fixture)

OUT = os.path.join(tempfile.gettempdir(), 'ux-documents')
SUBJECTS = [
    ('IN', 'Letter', 'Request for updated health facility licensing data', 'Regional Office VII', '2026-10-23'),
    ('IN', 'Memorandum', 'Submission of Q4 accomplishment reports', 'Office of the Secretary', '2026-10-21'),
    ('IN', 'Invitation', 'Invitation to the national licensing summit', 'Health Facility Development Bureau', None),
    ('OUT', 'Memo', 'Reply on hospital licensing renewal backlog', 'BLHSD', '2026-10-30'),
    ('IN', 'Letter', 'Complaint regarding delayed clinic permit', 'Private citizen', '2026-10-19'),
    ('OUT', 'Advisory', 'Advisory on new laboratory standards', 'BLHSD', None),
    ('IN', 'Endorsement', 'Endorsement of dialysis center application', 'CHD Calabarzon', '2026-10-25'),
    ('IN', 'Letter', 'Clarification on ambulance service requirements', 'LGU Cebu City', None),
]
DESKTOP = ('register', 'desk', 'detail', 'inbox', 'overview', 'new')
THEMED = ('register', 'inbox-item', 'detail')  # also captured in the dark and high-contrast themes
METRICS_JS = '''() => {
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden'; };
  const q = s => [...document.querySelectorAll(s)].filter(vis);
  const controls = 'a[href],button,input:not([type=hidden]),select,textarea';
  return {height: document.documentElement.scrollHeight,
    overflow: document.documentElement.scrollWidth > innerWidth,
    buttons: q('button,[role=button],input[type=submit]').length,
    links: q('a[href]').length,
    fields: q('input:not([type=hidden]),select,textarea').length,
    first_screen_controls: q(controls).filter(e => e.getBoundingClientRect().top < innerHeight).length,
    headings: q('h1,h2,h3').map(h => h.tagName + ': ' + h.textContent.trim().slice(0, 60))};
}'''
# At the end of the page nothing can scroll out from under a fixed or sticky bar,
# so anything those bars still cover there is unreachable or unreadable.
COVERED_JS = '''() => {
  scrollTo(0, document.documentElement.scrollHeight);
  const hit = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const bars = [...document.querySelectorAll('.sf-float,.doc-review-actions')]
    .filter(b => ['fixed', 'sticky'].includes(getComputedStyle(b).position));
  const items = [...document.querySelectorAll('.documents a[href],.documents button,.documents input,'
    + '.documents select,.documents textarea,.documents p,.documents li')];
  const covered = [];
  for (const bar of bars) {
    const r = bar.getBoundingClientRect();
    for (const el of items) {
      if (bar.contains(el) || el.contains(bar)) continue;
      const e = el.getBoundingClientRect();
      if (el.checkVisibility() && e.width > 0 && e.height > 0 && hit(r, e)) covered.push(el.tagName + ': ' + el.textContent.trim().slice(0, 40));
    }
  }
  return covered;
}'''


def test_capture_documents_screens(browser, intake_http, admin):
    conn, user, _drive = intake_http
    os.makedirs(OUT, exist_ok=True)
    ids = []
    for n, (direction, typ, subject, sender, due) in enumerate(SUBJECTS):
        doc = d.register(conn, user, {'subject': subject, 'type': typ, 'direction': direction,
                                      'sender': sender, 'due_date': due})
        doc = d.mutate(conn, user, doc['id'], doc['revision'], 'verify', {'verification': 'verified', 'reason': 'Checked'})
        if n % 2 == 0:
            doc = d.mutate(conn, user, doc['id'], doc['revision'], 'lead',
                           {'user_id': user['id'], 'task': 'Draft the reply', 'reason': 'Owner'})
        ids.append(doc['id'])
    pages = {
        'register': '/documents', 'desk': '/documents/actions', 'shared-work': '/documents/actions?view=work',
        'overview': '/documents/dashboard',
        'new': '/documents/new', 'inbox': '/documents/intake', 'inbox-item': '/documents/intake/1',
        'detail': f'/documents/{ids[0]}', 'detail-out': f'/documents/{ids[3]}',
        'understanding': f'/documents/{ids[0]}/understanding', 'rules': '/documents/rules',
        'intake-settings': '/documents/intake/settings', 'intake-routing': '/documents/intake/routing',
    }
    metrics = {}
    for width in (390, 1280):
        context = browser.new_context(viewport={'width': width, 'height': 844})
        page = context.new_page()

        def serve(route):
            parts = urlsplit(route.request.url)
            if parts.hostname != 'office.test' or route.request.method != 'GET':
                route.abort()  # read-only: no POSTs, no outside hosts
                return
            response = admin.get(parts.path + ('?' + parts.query if parts.query else ''), follow_redirects=True)
            route.fulfill(status=response.status_code, body=response.content,
                          headers={k: v for k, v in response.headers.items()
                                   if k.lower() not in ('content-length', 'content-encoding', 'set-cookie')})
        page.route('**/*', serve)
        for name, url in pages.items():
            if width == 1280 and name not in DESKTOP:
                continue
            response = page.goto('http://office.test' + url)
            page.wait_for_timeout(300)
            info = page.evaluate(METRICS_JS)
            info['covered_at_end'] = page.evaluate(COVERED_JS)
            page.evaluate('scrollTo(0, 0)')
            info['status'] = response.status if response else None
            metrics[f'{name}@{width}'] = info
            page.screenshot(path=f'{OUT}/{name}-{width}.png', full_page=True)
            if width == 390 and name in THEMED:
                for theme in ('dark', 'contrast'):
                    page.evaluate(f'document.documentElement.dataset.theme = "{theme}"')
                    page.screenshot(path=f'{OUT}/{name}-{width}-{theme}.png', full_page=True)
        context.close()
    with open(f'{OUT}/metrics.json', 'w') as fh:
        json.dump(metrics, fh, indent=1)
    assert all(v['status'] == 200 for v in metrics.values()), metrics

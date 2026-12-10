"""Boot the real preview bundle and complete every staff-study task on its seeded data.

Writes the designed-path counts to <temp dir>/documents-study/walkthrough.json; the
numbers in docs/DOCUMENTS_STAFF_STUDY.md come from this test.
"""
import json
import os
import secrets
import signal
import subprocess
import sys
import tempfile
import time

import httpx

from tests.study_walkthrough import walk
from tests.test_preview_setup import load_script


def test_every_study_task_completes_on_the_preview(tmp_path):
    bundle = tmp_path / 'bundle'
    bundle.mkdir()
    load_script('deploy_preview_hf').stage(bundle)
    password = secrets.token_urlsafe(24)
    env = dict(os.environ, OFFICE_PREVIEW_PASSWORD=password, CSS_DB=str(tmp_path / 'unused.db'),
               HF_TOKEN='fake-test-token', SPACE_HOST='')
    with (tmp_path / 'server.log').open('w') as log:
        process = subprocess.Popen([sys.executable, str(bundle / 'scripts/preview_app.py')], cwd=bundle,
                                   env=env, stdout=log, stderr=log, start_new_session=True)
        try:
            with httpx.Client(base_url='http://127.0.0.1:7860', trust_env=False) as client:
                for _ in range(160):
                    assert process.poll() is None, (tmp_path / 'server.log').read_text()
                    try:
                        if client.get('/preview-health').status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(.25)
                else:
                    raise AssertionError('Preview did not start')
            from playwright.sync_api import sync_playwright
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(args=['--no-sandbox'])
                try:
                    results = walk(browser, 'http://127.0.0.1:7860', password)
                finally:
                    browser.close()
        finally:
            os.killpg(process.pid, signal.SIGINT)
            process.wait(timeout=15)
    assert [r['task'] for r in results] == [
        'Register For-information mail (one tap)', 'Find a named email in the Inbox',
        'Register mail that needs action (full review)', 'Register a walk-in letter (New document)',
        'Director: give the first instruction', 'Contributor: acknowledge an assigned letter']
    assert results[0]['taps'] == 2 and results[-1]['taps'] == 1 and results[-1]['typed_fields'] == 0
    out = os.path.join(tempfile.gettempdir(), 'documents-study')
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'walkthrough.json'), 'w') as fh:
        json.dump(results, fh, indent=1)
    assert 'Traceback' not in (tmp_path / 'server.log').read_text()

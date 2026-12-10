"""Scripted walk through the Documents staff-study tasks (docs/DOCUMENTS_STAFF_STUDY.md).

Runs against a preview seeded by documents_study_seed at a 390 px phone width and
counts, per task, the taps, typed fields and screen changes on the designed path.
These are the designed-path numbers the study compares real sessions with; they
are not observations of staff.
"""
import re

PHONE = {'width': 390, 'height': 844}


class Session:
    def __init__(self, browser, base, username, password):
        self.base = base
        self.context = browser.new_context(viewport=PHONE)
        self.page = self.context.new_page()
        self.page.goto(base + '/login')
        self.page.fill('input[name=username]', username)
        self.page.fill('input[name=password]', password)
        self.page.click('button[type=submit]')
        self.page.wait_for_url(lambda url: '/login' not in url)
        self.page.goto(base + '/documents/actions')  # "Documents" in the menu opens For me
        self.page.wait_for_load_state()
        self.taps = self.fields = self.screens = 0
        self.page.on('framenavigated', lambda frame: self._navigated(frame))

    def _navigated(self, frame):
        if frame == self.page.main_frame:
            self.screens += 1

    def tap(self, locator):
        locator.click()
        self.page.wait_for_load_state()
        self.taps += 1

    def choose(self, locator, text):
        value = locator.locator('option', has_text=text).first.get_attribute('value')
        locator.select_option(value=value)
        self.taps += 1

    def type(self, locator, text):
        locator.fill(text)
        self.fields += 1

    def result(self, task):
        out = {'task': task, 'taps': self.taps, 'typed_fields': self.fields, 'screen_changes': self.screens}
        self.taps = self.fields = self.screens = 0
        return out

    def close(self):
        self.context.close()


def walk(browser, base, password):
    page_of = {}
    results = []

    records = Session(browser, base, 'records@example.invalid', password)
    page = records.page
    # 1. Register For-information mail in one tap.
    records.tap(page.locator('a[href="/documents/intake"]:visible').first)
    records.tap(page.get_by_role('button', name=re.compile('^Confirm suggestions and register')))  # only the For-information email offers it
    assert page.get_by_text(re.compile('Registered|registered')).first.is_visible(), page.content()[:2000]
    results.append(records.result('Register For-information mail (one tap)'))
    # 2. Find a named email in the Inbox.
    page.goto(base + '/documents/actions'); page.wait_for_load_state(); records.result('reset')
    records.tap(page.locator('a[href="/documents/intake"]:visible').first)
    records.tap(page.get_by_role('button', name='Search Inbox'))
    records.type(page.locator('input[name=q]:visible').first, 'ambulance')
    page.locator('input[name=q]:visible').first.press('Enter'); page.wait_for_load_state(); records.taps += 1
    records.tap(page.get_by_role('link', name='Clarification on ambulance service requirements'))
    assert '/documents/intake/' in page.url
    results.append(records.result('Find a named email in the Inbox'))
    # 3. Register mail that needs action through the full review.
    page.goto(base + '/documents/actions'); page.wait_for_load_state(); records.result('reset')
    records.tap(page.locator('a[href="/documents/intake"]:visible').first)
    records.tap(page.get_by_role('link', name='Request for inputs on the draft licensing guidelines'))
    records.tap(page.get_by_role('button', name='Start or resume review'))
    for box in page.locator('input[type=checkbox][name$=_confirmed]:visible').all():
        records.tap(box)  # confirm each request and focus area read from the email
    records.tap(page.get_by_label('I checked the source and these details.'))
    records.tap(page.get_by_role('button', name='Register document', exact=True))
    assert re.search(r'/documents/\d+', page.url) or 'registered' in page.url, page.url
    results.append(records.result('Register mail that needs action (full review)'))
    # 4. Register a walk-in letter.
    page.goto(base + '/documents/actions'); page.wait_for_load_state(); records.result('reset')
    records.tap(page.locator('a[href="/documents/new"]:visible').first)
    records.type(page.locator('[name=subject]'), 'Letter on the rural health unit renovation')
    records.type(page.locator('[name=type]'), 'Letter')
    records.type(page.locator('[name=sender]'), 'Sample Municipality')
    records.tap(page.get_by_label('I checked the source and the details above.'))
    records.tap(page.get_by_role('button', name='Register correspondence'))
    page.wait_for_url(re.compile(r'/documents/\d+'))
    results.append(records.result('Register a walk-in letter (New document)'))
    records.close()

    director = Session(browser, base, 'director@example.invalid', password)
    page = director.page
    # 5. Give the first instruction on a letter.
    card = page.locator('[id^=document-step-]', has_text='Request for data on licensed dialysis centers').first
    director.tap(card.get_by_role('link', name='Give the routing instruction'))
    form = page.locator('#document-action-route_instruction')
    director.choose(form.locator('select[name=lead_id]'), 'contributor@example.invalid')
    director.choose(form.locator('select[name=unit_id]'), 'Study Division')
    director.type(form.locator('textarea[name=reason]'), 'Please prepare the data.')
    director.tap(form.get_by_role('button', name='Send instruction'))
    results.append(director.result('Director: give the first instruction'))
    page.goto(base + '/documents/actions'); page.wait_for_load_state()
    assert not page.locator('[id^=document-step-]', has_text='Request for data on licensed dialysis centers').count(), \
        'the instruction was not saved'
    director.close()

    contributor = Session(browser, base, 'contributor@example.invalid', password)
    page = contributor.page
    # 6. Acknowledge an assigned letter from For me.
    card = page.locator('[id^=document-step-]', has_text='Follow-up on the clinic permit complaint').first
    # The progress note is required, so acknowledging takes a typed note too.
    contributor.type(card.locator('input[name=outcome]'), 'Received, will prepare the draft.')
    contributor.tap(card.get_by_role('button', name='Acknowledge', exact=True))
    results.append(contributor.result('Contributor: acknowledge an assigned letter'))
    page.goto(base + '/documents/actions'); page.wait_for_load_state()
    card = page.locator('[id^=document-step-]', has_text='Follow-up on the clinic permit complaint').first
    assert not card.get_by_role('button', name='Acknowledge', exact=True).count(), \
        'the acknowledgement was not saved'
    contributor.close()
    return results

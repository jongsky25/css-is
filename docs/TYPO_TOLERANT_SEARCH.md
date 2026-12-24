# Typo-tolerant search pilot

Use the existing magnifying-glass search palette or the home search box. Type a keyword with a small spelling mistake: **reimbursment** can find **My travel claims**, **calender** can find **Office calendar**, and **jhon** can suggest a colleague named **John**, when that person is in the existing active staff directory.

Exact page and record matches remain first. Additional destinations are explicitly labeled **Close match**; search does not replace the query or automatically choose a person/action. Pick the intended result, or use arrows/Enter. Existing assistant offers and answer cards remain separate. The CSS hub's search remains scoped to CSS; **Search everything** opens the global palette with the same query.

When page suggestions have the same spelling cost, a match in the page
title comes before a mention in keywords. For example, **wellnss** suggests
**My wellness break** ahead of the home page. Both remain spelling suggestions.

A single eight-letter word with a misplaced double letter can also
suggest a page. For example, **welnesss** suggests **My wellness break**.
The letters must stay in the same order when repeated letters are
collapsed, with exactly two edits between words of equal length.
Search also checks simple plurals for single words of at least eight
letters. For example, **calendarrs** can match **Office calendar** ahead
of a help tour that mentions calendars. The additional checks apply only
to visible page titles. Names, records,
keywords and identifiers retain their existing spelling rules.

## What is searched approximately

- Page navigation: the current request's capability-filtered navigation catalog, using title, hint, keywords and section.
- Help: the same permission-filtered guide catalog used by `/help`, using its label/step text. Results show only the guide name and a generic Page guide hint, linking to its existing tour destination.
- Colleagues: the same linked, active, non-archived internal staff directory used by existing colleague lookup, using name, nickname, position and unit. Hints include only the existing permitted basic status; the bureau/team status switch is respected. No whereabouts notes, wellness details or new contact fields are exposed.

Documents/attachments, survey resource-person records, private calendar entries, tasks and requests retain their exact search behavior. They are not fuzzy candidates. This is spelling assistance, not semantic search or a natural-language answer service. An external search engine/model, provider key or additional hosting service is not needed. No query log, embedding or persisted index is added.

## Conservative matching and bounds

RapidFuzz 3.14.6's Optimal String Alignment distance allows adjacent-letter swaps, insertion, deletion or substitution. Alphabetic tokens of 4–8 characters allow at most one edit; tokens of 9+ allow at most two. Every query term must match, either literally or within its edit budget. Short fragments and numeric/identifier terms are never guessed. Unicode case/diacritic normalization can produce a labeled close match such as Jose → José.

At most **five close destinations** are offered, deduplicated by URL and excluded when that destination already matched exactly. The updated browser opts into suggestions with `/api/search?suggest=1`; callers without this flag retain exact-only API behavior. Live API exact records retain the existing 30-result total and five-per-source caps; close matches use only remaining room. A unique strongest match is promoted above the other literal results. A whole reference number or item code takes priority, followed by an exact title or navigation phrase and then a title prefix. Ties keep their ordinary grouping. Spelling suggestions cannot be the best match.

Approximate queries are limited to 128 characters/eight normalized tokens; candidate texts to 16,000 characters/1,024 unique words, and a request to 2,500 approximate candidates. More than **2,000 directory entries** disables approximate staff matching rather than searching a truncated directory; other bounded approximate sources and existing exact search remain available. Longer/unsupported queries still use existing exact search. Numeric identifiers are matched literally, including their punctuation.

The server ranks only already-authorized candidates, without cross-user caching. Each request uses the current authenticated actor and normal destination routes recheck access. Responses use no-store. A revoked/changed session must sign in again. Approximate matching grants no new capability.

## Fallback and browser behavior

If the search service or approximate matcher fails, existing local exact page navigation remains usable. Failed approximate matching logs a static warning without query/candidate text. If scripts fail to load, the navigation magnifier opens `/search` directly. The native `/search?q=…` page includes the same authorized record sources and a separate **Close matches** section, including when JavaScript is disabled. Use **Full results** to carry the query, scope and category from live search. The first page allows 20 results per record source. Larger groups have a continuation link. Documents continue in the permission-filtered register.

On phones, Full results shows the current category in one row. Tap **Category** to reveal the other choices. The **Send feedback** button follows the results. Larger displays show all category links. If scripts are unavailable the links start expanded, and phone users can still collapse them.

Choose a category to narrow a search before source limits apply. **All results** removes the category filter. **People** includes resource persons and colleagues. **My items** includes personal to-dos, requests and room bookings. Wellness results use the same 25 most recent claims shown on the wellness page. Search reads only the claim ID, date, time and status from that history. **Pages**, **Documents**, **Calendar**, **Activities** and **Help** each search their own area. The CSS box offers only Pages, People (resource persons) and Activities alongside All results. Search everything clears the category and opens global search. Clearing the query resets the category. Record searches use literal matching except for the whole phrases described below. They do not send records to the assistant.

## Choosing a profile

When a **Staff profile** and **CSS ratings** show the same full name,
global Search and Full results offer **Choose a profile**. The staff link
comes first. For example, try **Mira Luntian**, **Luntian** or **Luntian
Mira**. Search accepts the last word of a displayed name, alone or followed by
the rest of the name in order. It also recognizes surnames starting with
de, del, dela, delos, delas, de la, de los, de las, san and santa when a
given name precedes them. Try **De Leon** or **Delos Santos Marco**.
Keep the spelling and spacing used in the displayed name. For example,
**Delos** and **De Los** remain distinct. These shortcuts match display
names and do not establish identity.

Use the position and unit to distinguish people who share a name. The
links stay separate. Two different full names sharing only a surname
do not form a pair. A unique exact document reference still takes priority.
First-name prefixes, name fragments and spelling suggestions keep their
normal groups.

The People category includes both destinations. CSS search only shows the
reporting side. Report visibility is checked before pagination using the same
rule as the report page. A visible profile with no ratings explains that on
the report page. The directory retains its existing status privacy settings.
Selection counts still use the original Colleagues and People sections.

## Looking up a record inside a question

A complete registry number or travel filing code can appear in a short
request, such as **Track document BLHSD-IN-2026-000042** or **Nasaan na
ang claim TF-2610-0042?**. Use one code, with its original digits and
hyphens. A second number, an unknown qualifier, or a conflicting subject
prevents this shortcut. Pasted codes keep their usual literal search.
These examples use invented numbers.

The [lookup parser](../search_lookups.py) also recognizes an explicit
staff profile request with a full name and a travel filing title after
“travel claim for” or “travel claim para sa”. **Hanapin si Mariel Gubat**
looks for that exact full name in the staff directory. If a filing title
begins with “The”, the complete title takes priority over a shorter one.
A partial title can find a filing without earning the exact-match label.
No search expands the current category, record permissions or CSS scope.
While a code or profile lookup is pending, a quick Enter in the palette
does not send the text to Ask. A user can still choose Ask explicitly.

## Combining actions and subjects

Search can recognize a request even when the wording changes. Try
**Where are the free meeting rooms?** and **Please display my booked
conference rooms**. Both mention rooms. Availability opens the room
schedule and personal reservations open My bookings. **Check our unit
assessment results** opens team scores.

Search also recognizes indirect questions and phrases about shared
reports. **Saan ko makikita ang iskedyul ng trabaho ko?** opens the work
schedule. **How many answered our survey?** opens Participation. **Check
the trends in ratings** opens Trends. Ordering supplies leads to Supplies,
while placing an order for meeting food leads to the meal form. These
shortcuts do not place orders. Adding a name, reference, place or date
outside a supported request keeps the regular search behavior.

**Which rooms did I book?** opens personal bookings. **Reserve a meeting
room** cannot trigger that shortcut. **Where do I place a meal order?**
opens a new order, while **Show my meal order history** opens past orders.
**Paano ko papalitan ang aking larawan?** opens the user's own profile.
**Sino ang nasa tanggapan natin ngayon?** opens today's roster.

**Sa mga docs ko, ano ang due bukas?** opens tomorrow’s document actions.
**Which papers are due for my review this week?** opens the action list
for the week. **Which documents are due this week?** keeps the existing
record filter. An unrecognized qualifier such as “by the end of Friday”
prevents a dated shortcut. Search never assumes Friday means today.

The [vocabulary and page rules](../search_intents.py) are shared by the
search button and Full results. The vocabulary maps synonyms in English,
Filipino and Taglish to concepts. Search reads the longest known phrase
first, up to four words. Each page requires specific concepts and permits
a limited set of other concepts. Order can vary. A request for an action
and a request to view its history can lead to different pages.

Try **Which papers are pending review by me?** for document actions,
**Nasaan ang document tracker ng office?** for the register or
**Who is working sa office today?** for today's roster.
**Ilang staff ang nag-answer ng survey?** opens the participation report.
A request for a specific team or a different date can change the meaning,
so these shortcuts leave such requests to ordinary search.

**What paperwork requires my attention?** opens My next steps.
**Saan ko isusumite ang iskedyul sa trabaho?** opens the work arrangement
form. **How much wellness time remains for me?** opens Wellness.
Search only offers a page already available to that account.

**What paperwork needs my review today?** opens My next steps with
**Due today** selected. The date refers to each step's deadline. The same
page offers tomorrow, this week (Monday through Sunday in Manila), overdue
and all dates. It keeps the filter through pagination and the return link
from a record. A contribution uses its own deadline when set. Undated
steps stay out of dated views. The division and shared work queues keep
their own filters. **Documents due today** still searches records directly.

**Work arrangement ko this week** opens the employee's schedule. The
weekday list uses the approved filing in force for each day, including
weeks that cross a filing boundary. A pending change does not replace an
approved arrangement. Next week and requests about other people are
outside this shortcut.

The same matcher handles conversational wording such as **Check our
survey ratings by team**, **How have our scores changed over time?**
and **Patingin ng shared tasks ko**. A multiword page search can suggest
one spelling repair when an unfamiliar word has at least five letters
and is one edit away from an unambiguous concept. The rest of the words
must still form a complete request for a visible page. These repairs
never change the record query, deadline filter or Ask text.

A bare misspelling such as **documetns** offers the document register
first among equally close title suggestions. **My documetns** still
prefers personal document steps. The suggestions retain their spelling
labels and never earn a Best match badge.

The letter in **team A** is a unit label. Search keeps that qualifier
instead of promoting the general team report. Questions about current
open assignments or new notices can suggest their respective pages.
Opening one of those pages does not apply a date filter. Explicit due
dates remain subject to the existing deadline rules.

Only authorized navigation entries carry rules. The new shortcut stops at
120 characters or 16 words and declines unmatched words and conflicting
concepts. For example, **Which employees work from home tomorrow?** cannot
open today's roster through this shortcut. The existing page names, exact
references, filters, record search and spelling suggestions still use
their original matching logic. The shortcut keeps the original question
available to Ask and never submits a form or invokes an AI service.

For a phone check, tap Search and try each of the two room questions above.
Check the selected destination before pressing Enter. With People selected,
neither question should preselect a page. Return to All results and compare
the first link with Full results.

## Questions about daily work

| Try typing | Destination |
| --- | --- |
| What work is left for me? | Assigned work |
| Paano magsumite ng iskedyul sa trabaho? | Work arrangement form |
| Agenda ko today | Calendar |
| Latest office notices | Advisories |
| Change profile photo ko | My profile |
| Who is at the office today? | Today's roster |
| Remaining wellness hours ko | My wellness break |
| Ratings ng activities | Activity reports |
| Ilan ang sumagot sa sarbey? | Participation |
| Kailan maluwag ang silid-pulungan? | Room availability |
| Mga inireserba kong silid | My room bookings |
| Magpahanda ng pagkain para sa pulong | Meal request form |

These shortcuts open a page. They do not submit a form, compute a balance
or answer a question. Adding a specific date, person or reference outside
a supported phrase keeps the regular search and Ask behavior.

## Opening a page by name

Use **Open my tasks**, **Go to my calendar** or **Buksan ang kalendaryo** in the search box or Full results. The words after **open**, **go to** or **buksan ang** must match a complete page title or one of its known names. Search allows a final question mark and recognizes curly apostrophes in page names. The same account, scope and category restrictions apply.

Search for **my to-do list**, **my to do list** or **my todo list** to open
**My work**. This takes you to **Shared work → Needs my action**. You can
also type **Open my to-do list**. The spelling variants apply only to page
names and leave record searches unchanged.

### Finding everyday pages

The destinations in this section also recognize **show**, **show me**, **patingin ng**
and **patingin po ng** followed by a page name or recognized phrase.

| Destination | English | Filipino | Taglish |
| --- | --- | --- | --- |
| Documents waiting for you | My pending paperwork | Mga papeles na naghihintay sa akin | Patingin ng pending documents ko |
| My work | Tasks assigned to me | Mga gawaing dapat kong tapusin | Anong tasks ang dapat kong tapusin? |
| Office calendar | Upcoming meetings | Mga susunod na pulong | May meetings ba ako today? |
| Supplies | Request stationery | Kagamitan sa tanggapan | Saan magre-request ng office supplies? |

Choose the highlighted link to open the page. Calendar opens the agenda.
Supplies opens the page where you can make a request. Search sends the
original query to record lookup and preserves it for anyone who chooses Ask.

The server attaches [complete phrase patterns](../search_sources.py) only
to authorized pages. The browser and server match the same patterns
against the entire phrase. Names, references and qualifiers left over after
a match prevent the shortcut. Spelling suggestions can also check individual
multiword aliases of these pages when the first word matches exactly.
For example, **my documetns** offers Documents as a **Close match**.

### Questions about documents and expenses

Use global Search for the following requests. Choose **Ask** to keep the
question if you need more than the link.

| Task | English | Filipino or Taglish |
| --- | --- | --- |
| Track a document in the register | How do I trace my document? | Saan mag-track ng docs? |
| Review pending papers | Papers for my review | May pending docs ba ako? |
| Look up your travel claims | Where are my travel claims? | Travel claims ko nasaan na? |
| Find the supplies request page | Can I request office supplies? | Kailangan ko ng papel at panulat |

Opening a page leaves requests unsubmitted. For a particular document
or claim, search by its reference. A name, date or reference appended
to these phrases prevents a page shortcut.

### Profile photos and office announcements

| Destination | English | Filipino | Taglish |
| --- | --- | --- | --- |
| My profile | Edit profile picture | Palitan ang aking larawan | Palitan ang profile pic ko |
| Advisories | Office announcements | Mga anunsyo sa tanggapan | Mga office advisory |

Use global Search to open your profile and choose a photo there.
The Advisories result opens the page where you can find office notices.
Adding a person's name, a date or a reference to these phrases prevents
the shortcut from taking over a more specific search.

### Document tracking, travel claims and work schedules

Use global Search or Full results to open these pages. The same phrases
work if you press Enter as soon as you finish typing.

| Destination | English | Filipino | Taglish |
| --- | --- | --- | --- |
| Document records | Where can I track a document? | Maghanap ng dokumento | Search ng dokumento |
| My travel claims | Show my reimbursement claims | Gastos sa paglalakbay | Patingin ng travel reimbursements ko |
| My work arrangement | My work schedule | Iskedyul ng trabaho ko | Work schedule ko |
| File / change my schedule | Submit my work schedule | Magsumite ng iskedyul ng trabaho | Baguhin ang work schedule ko |

**Search ng dokumento** opens the register. **My documents** opens
documents waiting for you. To find one record, search for its reference
directly. Adding a reference or a person's name to these phrases prevents
the shortcut from taking over a more specific search.

**My schedule** opens the calendar. Include **work** to see your work
arrangement. Choosing a filing result opens the form without submitting it.

### Reports, attendance and bookings

Try a complete phrase to go directly to a page. For example, **team ratings**
opens Teams and **rating trends over time** opens Trends. The CSS search
box includes the report pages. Use global Search for the roster, wellness,
rooms and meals.

| Destination | English | Filipino or Taglish |
| --- | --- | --- |
| Activity report | Activity evaluations | Pagsusuri ng mga gawain |
| Teams | Scores by team | Ratings ng bawat team |
| Participation | Show survey participation | Pakikilahok sa sarbey |
| Trends | How are ratings changing over time? | Ano ang trend ng ratings? |
| Daily roster | Onsite staff | Sino naka WFH today? |
| My wellness break | Wellness hours left | Natitirang oras ng pahinga |
| Apply for a break | Request a wellness break | Mag-apply ng wellness break |
| Conference room | Available meeting slots | Bakanteng oras sa silid-pulungan |
| My room reservations | My booked rooms | Mga silid na pinareserba ko |
| Request meals | Submit a meal request | Humiling ng pagkain |
| My meal requests | Where are my food orders? | Nasaan ang mga hiniling kong pagkain? |

Opening an application or request form leaves it unsubmitted. To check an
existing request, use **my booked rooms** or **my meal orders**. The
roster opens on the current day. Ask stays available for questions, including
ones about another date.

### Roster and conference room questions

**Who is onsite?**, **Who is working from home?** and **Who is WFH?** open
the daily roster. **Is the conference room free?** and **Is the conference
room available?** open the room schedule so you can check the slots. Opening
the schedule does not reserve a room.

In the search button, press Enter to open the page or choose **Ask** to
send the original question. Adding a date or time, as in **Who is working
from home tomorrow?** or **Is the conference room free at 3 pm?**, keeps
Ask first. Opening a page requires no AI request.

### Filipino and Taglish commands

You can start with **ipakita ang**, **pakita ang** or **buksan ang**. You can add **po** before **ang**. Use one command followed by a complete page name or recognized phrase.

| Example | Destination |
| --- | --- |
| Ipakita po ang pending docs ko | Documents waiting for you |
| I-track ang dokumento | Document register |
| Mga naka-assign sa akin | My work |
| Sino ang nasa opisina ngayon? | Today's office roster |
| Ilang wellness hours ko? | My wellness break |
| Meeting ko bukas | Office calendar |
| Profile ko | My profile |
| Paano mag-file ng travel claim? | My travel claims |
| Mag request ng supplies | Supplies |
| Ulat ng activities | Activities report |

For supported phrases, **mag-request**, **mag request** and **magrequest** work the same way. Search also accepts **mag-book ng room**, **mag-file ng AWA** and **mag-file ng wellness**. These shortcuts open pages. For example, **meeting ko bukas** opens the usual agenda, without filtering it to tomorrow. Open Wellness to check your balance. Ask remains available for questions. The original words still go to record search, including any names, dates or reference numbers. Page shortcuts respect your access, search scope and category.

The [navigation examples](../tests/test_search_page_intent.py) compare the immediate Enter selection with the Best match on the full page. They are regression tests for specific phrases, independent of staff activity or AI response quality.

## Ranking and recovering from an empty search

Record search checks relevance before the five-row live limit and the twenty-row full page. In the directory, a whole name ranks above a name prefix, followed by a phrase inside the name and then a match in another field. Percent signs and underscores are literal characters. An activity title outranks an organizer or venue match. For equally strong calendar titles the nearest upcoming entry still comes first. The document register supplies its existing authorized selection, with exact numbers and subjects ranked ahead of mentions in other records. Opening the register itself keeps its normal cursor order.

Personal travel, work, inbox, meal, supply request and approval results also prioritize exact references and titles. The catalog ranks item codes and descriptions in its own query. Personal document steps keep their deadline order. The live API reserves room for strong matches when the combined results exceed 30. A tie at the top still suppresses the **Best match** label. Date and approval shortcuts retain their existing queue order.

When there are no matches, **Search all categories** removes the category filter and keeps the text and current scope. From CSS this still searches only CSS. **Edit search** returns to the query. For short text searches, up to two buttons offer individual words you typed. For longer phrases you can also retry the two words together, in the original order. These options stay available alongside Ask. The live API returns only word positions in `X-Search-Word-Indexes`. Suggestions use no candidate records and make no extra requests until chosen. Search tolerates one final question mark. Digits and other punctuation suppress word buttons. The full results page offers equivalent links with JavaScript disabled.

**Try again** repeats a failed or partial search. Rate limits keep the wait message and a genuinely empty personal queue keeps its own explanation.

## Measuring search outcomes

In **Admin → UX Insights**, use **Searches with no results** to identify categories worth investigating. Read each empty count alongside its total. Choose **Download search counts (JSON)** to review the selected window and version separately. This audited, admin-only file contains the date window, version filter, category names, total views and empty counts. It excludes individual events, names, queries, identifiers, feedback and selections. A category with one empty view out of one tells you little. Check common staff tasks with synthetic examples before changing ranking or aliases.

- A live box counts the first completed lookup per trimmed query and category during a page visit. Opening **Full results** counts a separate view. Additional pages, deadline and approval filters, partial responses, timeouts and rate limits do not count toward the category totals.
- **Results selected** counts taps, clicks and keyboard choices by result type, including results in a filtered queue. Opening Full results, changing a category or choosing Ask adds no selection. A selection alone cannot tell you whether the destination loaded or the task succeeded. The two cards have different populations, so dividing selections by views would be misleading.
- These browser events are best effort and require JavaScript. The category and selection metadata uses approved labels and counts only. It omits queries, titles, result IDs and destination links. Existing signed-in telemetry retains its user, session, screen, version and retention controls. The JSON and Markdown handoffs include these counts. Other list filters and historical events may still contain masked unmatched terms.

## Finding office records

| Filter | What you can find |
| --- | --- |
| Documents | The permitted register, including existing text search and status in the result. Inbox reviewers can look up waiting or attention items by file name or email subject. Enter a subject, number or “my desk” for your current steps. |
| My work | Work items you can open and tasks assigned to you. A restricted linked document can remove both from results. |
| Travel | Your filings by reference, title, place, date, type or status. |
| Supplies | Your requests by number, purpose, date or status. Eligible requesters can also find active items by name, code or catalog aliases. Item links open the filtered request form. |
| Meals | Your standalone and room-linked meal requests by title, reference, date or status. |
| Approvals | Pending wellness breaks and work arrangements routed to you, room requests for the Administrative Section, your document reviews and submitted supply requests in your current approval scope. |

Approvals link to a queue row or the record itself. Searching leaves decisions and read status unchanged. The new sources exclude financial amounts, stock counts, special meal instructions and wellness notes. Supply request purpose is matched only for its requester and omitted from the result. Access is checked again on the destination page.

The client drops responses after input clearing or query reuse, even without AbortController, and old failures cannot remove a newer loading indicator. Exact/near destination duplicates and stale No matching page placeholders are removed. Result labels remain escaped text. Changed scripts use application-version asset URLs so existing browser caches receive the update.

A delayed first-visit tour now rechecks for an open palette or a focused inline search field before starting, so it cannot steal search focus. Explicit tour replay and `?tour=1` still work; a deferred automatic tour remains eligible on a later visit.

## Personal deadlines and approvals

Open the magnifier and tap **Pending approvals**, **Due this week** or **Overdue claims**. You can also type the following phrases in Home, the palette or the full search page. Each result opens the existing record or approval row.

| Example search | What it checks |
| --- | --- |
| “my pending approvals”, “what needs my approval?”, “pending approvals ko” | The same personal Approvals queue described above. Requests you filed for someone else to approve stay in the relevant module. |
| “due this week”, “what’s due this week?”, “due ngayong linggo” | Your current document steps, active assigned tasks, open work items you lead and active travel filings due Monday through Sunday in Manila. Earlier days in the same week appear as overdue. |
| “due today”, “due bukas”, “due next week” | The same sources for the specified day or calendar week. The date range appears above the results. |
| “my overdue claims”, “overdue claims ko” | Your open or ready-to-sign travel filings with a filing deadline before today. The trip date has no effect. |
| “tasks due tomorrow”, “my overdue documents”, “claims due today”, “Which claims are due tomorrow?”, “Mga documents na due ngayong linggo” | Limit the date check to one type of record. |

For open shared work without a confirmed lead, the target appears for the creator. A document contribution uses its own deadline when set and otherwise inherits the document deadline. Undated, completed and cancelled work stays out of deadline results. Meeting dates, meal deliveries and supply request dates do not count as personal deadlines.

For personal claims you can also ask **Do I have a travel reimbursement
due tomorrow?** or **May deadline ba ang travel claim ko sa susunod na
linggo?**. The claim and the deadline must refer to one supported period.
A trip date alone cannot trigger the deadline filter. Two different
periods, another person's name or a filing code prevent the shortcut.

The [filter matcher](../search_rules.py) uses whole phrases, ignores case and repeated spaces and accepts a final question mark. The server uses the current Manila date on every request. The chosen category still limits the permitted sources. Other categories, CSS search and longer titles containing a phrase retain their usual search behavior. Recognized filters bypass spelling suggestions and Ask. Limited and partial searches show a warning instead of suggesting the queue is clear.

## Verification

Run the [search benchmarks](../evaluations/search/README.md#reproduce) to
compare the mobile search button and Full results. Report the 112 development
queries, [104 broader examples](../evaluations/search/README.md#independent-phrase-check),
[24 everyday page examples](../evaluations/search/pages.csv),
[33 report, attendance and booking examples](../evaluations/search/services.csv) and
[104 fresh queries](../evaluations/search/README.md#fresh-comparison-against-main)
separately. All five sets check link placement and access with synthetic data.

Focused coverage includes edit/length/numeric bounds, ranking/deduplication, current-role filtering before matching, revoked-session handling, scope isolation, status privacy, inactive/archived exclusion, non-candidate private records, oversized catalogs, matcher failure and native fallback. Real Chromium against a local application server exercises mobile exact-before-close ordering, keyboard navigation, CSS → global search, no-JavaScript links, markup-safe labels, delayed query reuse/clearing, search-service failure and deterministic delayed-tour focus protection.

Run the Chromium suite against isolated test data. The second command reuses twelve journeys in Linux WebKit and requires Playwright WebKit with its system dependencies.

```sh
.venv/bin/python scripts/cloud_workspace.py test tests/test_search*.py tests/test_colleague_status.py tests/test_tours.py tests/test_shared_accessibility.py tests/test_deploy_hf.py
.venv/bin/python scripts/cloud_workspace.py test tests/browser_search_webkit.py
```

For a phone review with test data, open Search, choose **Overdue claims** and select **Travel**. Open **Full results**, follow a claim and go back. Check that the query and category are intact. Try a title in the wrong category and use **Search all categories**. With scripts disabled, open the magnifier and submit the title from the full page. Linux WebKit does not cover hardware keyboards, VoiceOver or Safari on a physical phone.

A local synthetic rank-only check over 2,000 short staff candidates returned five suggestions in about 0.032 seconds; this is an engineering smoke check, not a production latency guarantee. The locked dependency audit found no known vulnerabilities. Complete normal/shuffled suites, offline AI checks, runtime image audit and exact live version verification remain release requirements. No production record/notification is created by testing this pilot.

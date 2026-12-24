"""The same navigation examples run against live search and the native fallback."""
from itertools import combinations
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect

import search_intents
import search_sources
import storage as st
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_search_typo_browser import context_for
from tests.test_work_channels_browser import live_app


# Only public navigation labels and invented commands, never recorded queries.
DESTINATIONS = {
    "Can I open the wellness request form?": "/wellness/apply",
    "Nasaan ang mga silid na ni-reserve ko?": "/rooms/mine",
    "Patingin ng sarili kong profile": "/me",
    "Where can I find the list of available meeting rooms?": "/rooms",
    "Which papers require my action this week?": "/documents/actions?deadline=week",
    "Saan ang form para mag-order ng pagkain?": "/meals/new",
    "The travel expenses I filed": "/travel",
    "Patingin ng mga empleyadong nasa opisina": "/work-arrangement/day",
    "Paperwork that needs my attention tomorrow": "/documents/actions?deadline=tomorrow",
    "Which papers need my review today?": "/documents/actions?deadline=today",
    "Mga dokumento na kailangan kong tingnan bukas": "/documents/actions?deadline=tomorrow",
    "Docs for my review this week": "/documents/actions?deadline=week",
    "Please open my work arrangement this week": "/work-arrangement",
    "Work schedule ko ngayong linggo": "/work-arrangement",
    "Could I file my work schedule here?": "/work-arrangement/file",
    "Saan ko isusumite ang iskedyul sa trabaho?": "/work-arrangement/file",
    "My work arrangement page": "/work-arrangement",
    "Open list of my pending tasks": "/documents/actions?view=work",
    "Paki-track ang dokumento ko": "/documents",
    "Aling dokumento ang dapat pang suriin?": "/documents/actions",
    "What do I have scheduled today?": "/calendar",
    "Our most recent office notices": "/advisories",
    "Saan mag-upload ng larawan ko?": "/me",
    "Staff participation in the survey": "/dashboard/participation",
    "Pwede ba akong mag-order ng pagkain?": "/meals/new",
    "Patingin ng mga nakaraang kahilingan ko sa pagkain": "/meals/mine",
    "What paperwork requires my attention?": "/documents/actions",
    "Show papers which need my action": "/documents/actions",
    "Paano ko mapapalitan ang retrato ko?": "/me",
    "Saan puwedeng ipasa ang work schedule ko?": "/work-arrangement/file",
    "Ano ang ratings ng bawat unit?": "/dashboard/teams",
    "What things do I need to finish?": "/documents/actions?view=work",
    "Our office activity scores": "/reports?type=2",
    "Ipakita kung paano nagbago ang ratings natin": "/dashboard/trends",
    "How much wellness time remains for me?": "/wellness",
    "Mga kahilingan ko sa pagkain dati": "/meals/mine",
    "Where can I get stationery?": "/supplies",
    "Gaano pa karaming oras ng pahinga ang natitira sa akin?": "/wellness",
    "Are there any papers that need my attention?": "/documents/actions",
    "Tingnan kung sino ang pumasok sa ating opisina": "/work-arrangement/day",
    "Gaano karaming oras ng pahinga ang natitira?": "/wellness",
    "How much of my wellness break time is left?": "/wellness",
    "Show me documents that require my review": "/documents/actions",
    "What paperwork needs my attention?": "/documents/actions",
    "Pakitingnan kung sinu-sino ang nasa tanggapan": "/work-arrangement/day",
    "Sino-sino ang mga kawani na naka-WFH?": "/work-arrangement/day",
    "Pa-track ng mga dokumento ko": "/documents",
    "Which tasks are not finished?": "/documents/actions?view=work",
    "How many staff have taken our survey?": "/dashboard/participation",
    "Order meals for our meeting": "/meals/new",
    "Mga nakaraang kahilingan para sa pagkain": "/meals/mine",
    "Paano makakakuha ng kagamitan sa aming tanggapan?": "/supplies",
    "Sino po ang nasa aming opisina ngayon?": "/work-arrangement/day",
    "Magkano ang nagastos ko sa paglalakbay?": "/travel",
    "Has there been a new announcement?": "/advisories",
    "My meal order": "/meals/mine",
    "Where do I find my current work arrangement?": "/work-arrangement",
    "Aling gawain ang kailangan ko pang gawin?": "/documents/actions?view=work",
    "Find my document in the office register": "/documents",
    "Ilang taong tumugon sa sarbey natin?": "/dashboard/participation",
    "Pakitingnan ang mga naka WFH ngayon": "/work-arrangement/day",
    "How much wellness time is left today?": "/wellness",
    "Nais kong mag-order ng pagkain para sa pulong": "/meals/new",
    "Check the history of my meal requests": "/meals/mine",
    "Show our onsite employees today": "/work-arrangement/day",
    "Pakicheck kung may bagong abiso": "/advisories",
    "Ano ang mga nakatakda kong pulong ngayon?": "/calendar",
    "Gusto ko sanang palitan ang aking larawan": "/me",
    "Ilang staff ang nag-answer ng survey?": "/dashboard/participation",
    "How many hours of wellness time are left for me?": "/wellness",
    "Saan mag submit ng request for office supplies?": "/supplies",
    "Can I see my tasks that are still open?": "/documents/actions?view=work",
    "Nasaan ang document tracker ng office?": "/documents",
    "Which papers are pending review by me?": "/documents/actions",
    "Who is working sa office today?": "/work-arrangement/day",
    "Which documents require my attention?": "/documents/actions",
    "Which assignments remain open?": "/documents/actions?view=work",
    "How many people filled out our survey?": "/dashboard/participation",
    "Show the food orders I placed": "/meals/mine",
    "Who is reporting onsite today?": "/work-arrangement/day",
    "Check my wellness break balance": "/wellness",
    "Where do I file a new supplies request?": "/supplies",
    "Who is in our office today?": "/work-arrangement/day",
    "Can I check our activity scores?": "/reports?type=2",
    "Where can I upload a new picture?": "/me",
    "What is on my agenda today?": "/calendar",
    "Sino ang nasa office ngayon?": "/work-arrangement/day",
    "Saan ako magpapahanda ng pagkain?": "/meals/new",
    "Show my previous food orders": "/meals/mine",
    "How have our ratings changed?": "/dashboard/trends",
    "Show me today's agenda": "/calendar",
    "Paano ko papalitan ang litrato ko?": "/me",
    "List my open tasks": "/documents/actions?view=work",
    "Which rooms did I book?": "/rooms/mine",
    "Can I submit my wellness request?": "/wellness/apply",
    "Show my meal order history": "/meals/mine",
    "Where do I place a food order?": "/meals/new",
    "Paano ko masusundan ang mga papeles?": "/documents",
    "Ilang tao ang tumugon sa aming talatanungan?": "/dashboard/participation",
    "Saan ko makikita ang schedule ng trabaho ko?": "/work-arrangement",
    "Could you show the document register?": "/documents",
    "May pulong ba ako today po?": "/calendar",
    "Sino ang nagtatrabaho ngayon sa bahay?": "/work-arrangement/day",
    "Saan ako hihiling ng oras ng pahinga?": "/wellness/apply",
    "Where can I place an order for meals?": "/meals/new",
    "How can I order supplies for the office?": "/supplies",
    "How many people answered our survey?": "/dashboard/participation",
    "Display the trends in our ratings": "/dashboard/trends",
    "Trends ng marka natin": "/dashboard/trends",
    "Tingnan ang gawaing nakatalaga sa akin": "/documents/actions?view=work",
    "Document tracker natin": "/documents",
    "How much of my wellness time is remaining?": "/wellness",
    "Can you list notices from the office?": "/advisories",
    "Can I locate my document tracker?": "/documents",
    "Saan ang mga papeles ko for review?": "/documents/actions",
    "Patingin po ng unfinished assignments ko": "/documents/actions?view=work",
    "Where do I view my work arrangement?": "/work-arrangement",
    "Please submit my new work schedule": "/work-arrangement/file",
    "Please display my agenda today": "/calendar",
    "Saan ko palitan ang profile pic?": "/me",
    "Can I view the latest office advisories?": "/advisories",
    "Check our unit assessment results": "/dashboard/teams",
    "Survey response report": "/dashboard/participation",
    "Patingin ng trend ng marka": "/dashboard/trends",
    "List activity scores please": "/reports?type=2",
    "Which employees are working remotely today?": "/work-arrangement/day",
    "Kumusta ang balance ko sa wellness?": "/wellness",
    "Can I request a wellness break please?": "/wellness/apply",
    "Where are the free meeting rooms?": "/rooms",
    "Please display my booked conference rooms": "/rooms/mine",
    "Maghanda ng meals para sa pulong": "/meals/new",
    "Find my food request history": "/meals/mine",
    "Where do I see my trip expenses?": "/travel",
    "Saan makakakuha ng kagamitan sa opisina?": "/supplies",
    "What's on my agenda today?": "/calendar",
    "Agenda ko mamaya": "/calendar",
    "Ano ang nakatakda sa akin ngayon?": "/calendar",
    "Change profile pic ko": "/me",
    "Recent office notices": "/advisories",
    "Office advisories natin": "/advisories",
    "Which assignments are left for me?": "/documents/actions?view=work",
    "Ano pang assignments ko?": "/documents/actions?view=work",
    "Ano ang dapat kong gawin?": "/documents/actions?view=work",
    "Saan ako magpasa ng iskedyul sa trabaho?": "/work-arrangement/file",
    "Who is in the office today?": "/work-arrangement/day",
    "Sinu-sino ang nasa tanggapan?": "/work-arrangement/day",
    "On-site ba ang staff ngayon?": "/work-arrangement/day",
    "How much wellness time is remaining?": "/wellness",
    "Ilan pang oras ang natitira sa wellness ko?": "/wellness",
    "Remaining wellness time ko": "/wellness",
    "Scores ng mga aktibidad": "/reports?type=2",
    "Ilan na ang sumagot sa survey?": "/dashboard/participation",
    "Kelan maluwag ang meeting room?": "/rooms",
    "Inireserba kong silid-pulungan": "/rooms/mine",
    "Magpahanda ng pagkain para sa pagpupulong": "/meals/new",
    "Where can I trace a document?": "/documents",
    "Paano ko masusundan ang galaw ng mga dokumento?": "/documents",
    "Saan ako mag-track ng document?": "/documents",
    "Which documents are pending my review?": "/documents/actions",
    "Alin sa mga papeles ang nasa akin?": "/documents/actions",
    "May pending na documents pa ba ako?": "/documents/actions",
    "Where can I find my travel reimbursements?": "/travel",
    "Nasaan na ang kahilingan kong mabayaran sa paglalakbay?": "/travel",
    "Nasaan ang mga travel claims ko?": "/travel",
    "May I order stationery?": "/supplies",
    "Kailangan ko ng mga gamit sa tanggapan": "/supplies",
    "Pwede mag-request ng office supplies?": "/supplies",
    "Change my profile photo": "/me",
    "Baguhin ang litrato ko": "/me",
    "I-update ang aking profile pic": "/me",
    "Show me office notices": "/advisories",
    "Mga pabatid ng opisina": "/advisories",
    "Patingin ng announcements sa office": "/advisories",
    "How do I look up a document?": "/documents",
    "Saan ko mahahanap ang mga dokumento?": "/documents",
    "Mag-search ng mga docs": "/documents",
    "Show me my travel reimbursement claims": "/travel",
    "Mga ginastos ko sa biyahe": "/travel",
    "Patingin po ng mga travel expenses ko": "/travel",
    "Show me my work schedule": "/work-arrangement",
    "Ipakita ang aking iskedyul ng trabaho": "/work-arrangement",
    "Schedule ko sa trabaho": "/work-arrangement",
    "Update my work arrangement": "/work-arrangement/file",
    "Magpasa ng iskedyul ng trabaho": "/work-arrangement/file",
    "Baguhin ang work schedule ko": "/work-arrangement/file",
    "Show me event evaluations": "/reports?type=2",
    "patingin ng mga marka ng bawat team": "/dashboard/teams",
    "pakikilahok sa survey": "/dashboard/participation",
    "How have scores changed over time?": "/dashboard/trends",
    "sino ang naka-onsite ngayong araw?": "/work-arrangement/day",
    "my remaining wellness hours": "/wellness",
    "mag-apply ng wellness": "/wellness/apply",
    "kailan bakante ang conference room?": "/rooms",
    "my reserved rooms": "/rooms/mine",
    "mag order ng pagkain": "/meals/new",
    "Nasaan ang mga food orders ko?": "/meals/mine",
    "Show me my pending papers": "/documents/actions",
    "patingin po ng mga dokumento ko": "/documents/actions",
    "docs na kailangan kong suriin": "/documents/actions",
    "Which assignments are assigned to me?": "/documents/actions?view=work",
    "mga gawaing itinalaga sa akin": "/documents/actions?view=work",
    "Anong tasks ang dapat kong tapusin?": "/documents/actions?view=work",
    "my next meeting": "/calendar",
    "ipakita ang susunod na pagpupulong": "/calendar",
    "May meeting ba ako mamaya?": "/calendar",
    "how do I order stationery?": "/supplies",
    "saan pwedeng humingi ng kagamitan sa tanggapan?": "/supplies",
    "paano magrequest ng office supplies?": "/supplies",
    "my tasks": "/documents/actions?view=work",
    "Open my tasks": "/documents/actions?view=work",
    "my to-do list": "/documents/actions?view=work",
    "my to do list": "/documents/actions?view=work",
    "my todo list": "/documents/actions?view=work",
    "Open my to-do list": "/documents/actions?view=work",
    "Go to my todo": "/documents/actions?view=work",
    "to-do list": "/documents/actions?view=work",
    "Go to   my calendar": "/calendar",
    "open my room bookings": "/rooms/mine",
    "Open my travel claims": "/travel",
    "Buksan ang mga dokumento ko": "/documents/actions",
    "buksan ang kalendaryo": "/calendar",
    "buksan ang mga gawain ko": "/documents/actions?view=work",
    "who is onsite": "/work-arrangement/day",
    "Who is onsite?": "/work-arrangement/day",
    "Who’s in the office?": "/work-arrangement/day",
    "who is working from home": "/work-arrangement/day",
    "Who’s working from home?": "/work-arrangement/day",
    "Who is WFH?": "/work-arrangement/day",
    "is the conference room free?": "/rooms",
    "Is the conference room available": "/rooms",
    "My schedule ?": "/calendar",
    # The benchmark stays frozen. Guard the new matches independently here.
    "pending docs ko": "/documents/actions",
    "i-track ang dokumento": "/documents",
    "ano ang mga gawain ko?": "/documents/actions?view=work",
    "mga naka-assign sa akin": "/documents/actions?view=work",
    "sino ang nasa opisina ngayon?": "/work-arrangement/day",
    "ilang wellness hours ko?": "/wellness",
    "meeting ko bukas": "/calendar",
    "profile ko": "/me",
    "paano mag file ng travel claim?": "/travel",
    "mag request ng supplies": "/supplies",
    "ulat ng activities": "/reports?type=2",
    # Additional phrasings outside the scored set.
    "Ipakita po ang mga pending docs ko": "/documents/actions",
    "PAKITA  ANG   DOCS KO": "/documents/actions",
    "Itrack ang mga dokumento": "/documents",
    "i track ang document": "/documents",
    "mga nakaassign sa akin": "/documents/actions?view=work",
    "ipakita ang tasks na naka assign sa akin": "/documents/actions?view=work",
    "buksan po ang profile ko": "/me",
    "ilang oras ang natitira sa wellness ko?": "/wellness",
    "mga pulong ko ngayon": "/calendar",
    "pakita po ang mga meeting ko bukas": "/calendar",
    "sino ang onsite ngayon?": "/work-arrangement/day",
    "mag-request ng office supplies": "/supplies",
    "magrequest ng supplies": "/supplies",
    "paano mag-file ng travel reimbursement?": "/travel",
    "ulat ng mga aktibidad": "/reports?type=2",
    "ipakita ang office calendar": "/calendar",
    "mag-book ng room": "/rooms",
    "mag-request ng pagkain": "/meals/new",
    "magfile ng wellness": "/wellness/apply",
    "mag-file ng AWA": "/work-arrangement/file",
    "naka-WFH": "/work-arrangement/day",
}


def test_all_concept_combinations_belong_to_only_one_destination():
    # Scope filtering must never turn an ambiguous request into a strong match.
    owners = {}
    for page, rules in search_intents.RULES.items():
        for required, optional in rules:
            assert required and set(required).isdisjoint(optional)
            assert set(required + optional).issubset(search_intents.VOCABULARY.values())
            for size in range(len(optional) + 1):
                for extra in combinations(optional, size):
                    signature = frozenset(required).union(extra)
                    assert owners.setdefault(signature, page) == page, signature


UNSUPPORTED = [
    "Nasaan ang mga resulta ng pagtatasa sa gawain?",
    "mga kailangan sa opisina",
    "My wellness break request form dated Friday",
    "Rooms ni-reserve ni Jo",
    "My current profile photo for Bea",
    "Apply for supplies and a wellness break",
    "Staff working from home next week",
    "Check paperwork for review today DOC-1834",
    "Which papers need my review today for Bea?",
    "Order meals for noon",
    "Mag-upload ng larawan ni Mara",
    "Paki-track ang dokumento ko BLHSD-IN-2026-000001",
    "Which staff participated in our survey last year?",
    "Open the work schedule page for Clara",
    "Patingin ng mga kahilingan ko sa pagkain bukas",
    "Show things",
    "Where can I get supplies for Friday?",
    "Request food for our meeting at noon",
    "Which papers require Ana's review?",
    "Paperwork that needs my attention tomorrow or today",
    "Saan ko ipasa ang iskedyul sa trabaho ni Ana?",
    "Ipakita kung paano nagbago ang ratings ng team A",
    "Gaano pa karaming oras ng pahinga ang natitira kay Bea?",
    "Are there any papers that need my attention before noon?",
    "Check the papers that need my attention DOC-477",
    "Tingnan kung sino ang pumasok sa ating opisina kahapon",
    "Check kung sino ang naka-WFH sa Cebu",
    "Which documents require my review and my travel claims?",
    "Which tasks are not finished by Paulo?",
    "Tingnan kung sino ang nasa opisina bukas",
    "Gaano karaming oras ng pahinga ang ginamit ko noong Lunes?",
    "How many staff have taken the survey for team A?",
    "Order food for our meeting on Monday",
    "Magkano ang ginastos ni Ana sa biyahe?",
    "Sino ang nasa ating opisina bukas?",
    "Have there been any announcements from Cebu?",
    "Show my current work schedule for Friday",
    "Find my document in the office register DOC-17",
    "Ilang taong sumagot sa sarbey kahapon?",
    "Pakicheck kung may bagong abiso sa Cebu",
    "List ng mga naka WFH bukas",
    "Show the status of Ana's meal orders",
    "How much wellness time is left next month?",
    "Who is working sa office tomorrow?",
    "Ilang staff ng team A ang nag-answer ng survey?",
    "Which documents need my review by Friday?",
    "How many hours of wellness time are left for Paolo?",
    "Which rooms are still open?",
    "Submit my office supply request and travel claim",
    "Gusto ko sanang palitan ang larawan ni Ana",
    "Which of my tasks are due today?",
    "List my open assignments for tomorrow",
    "Show me the new office announcements from last month",
    "Sino ang nasa office sa Cebu ngayon?",
    "Show our ratings for team A",
    "Can I upload a new picture for Mira?",
    "Reserve a meeting room",
    "Which rooms did I reserve last month?",
    "List my open tasks for Wednesday",
    "Paano ko papalitan ang larawan ni Paolo?",
    "Who is in the office today in Manila?",
    "Which of our teams scored highest?",
    "Submit a meal order and a wellness request",
    "Can you show me our survey responses from yesterday?",
    "Sino ang nasa bahay nagtatrabaho bukas?",
    "Order supplies for the office in Cebu",
    "Can you locate document DOC-2026?",
    "Where can I place an order for meals at 3 pm?",
    "Trends in ratings for unit B",
    "Saan ko makikita ang iskedyul ng trabaho ni Bea?",
    "How much of my wellness time expires on Friday?",
    "Order office supplies and meals",
    "Could you open open my calendar?",
    "Please display my agenda today in Manila",
    "Don't show my pending assignments",
    "Please open my work arrangement next week",
    "Hindi ko kailangan ng supplies",
    "Which employees work from home tomorrow?",
    "Which employees are onsite on 2026-10-21?",
    "Where do I see my trip expenses TF-2610-0121?",
    "Please show the meal requests of Bea",
    "Who is working onsite and remotely today?",
    "Meeting rooms and food requests",
    "Edit my calendar",
    "My office announcements from yesterday",
    "Find my food request history for Friday",
    "Book my wellness break at noon",
    "Show my pending work schedule and tasks",
    "Display the open room reservations",
    "Please show the document tracker for DOC-22",
]


def test_concept_shortcuts_require_a_complete_bounded_page_query():
    for query in UNSUPPORTED + ["po " * 16 + "my tasks", "please " * 20 + "my tasks"]:
        assert not any(search_intents.matches(rules, query.lower())
                       for rules in search_intents.RULES.values()), query
    row = {"title": "Work", "page_intents": search_intents.RULES["work"]}
    q = "can i see my outstanding tasks?"
    assert not search_sources.exact_page(row, q)
    assert not search_sources.exact_page(dict(row, mod="office", match="close"), q)
    assert search_sources.exact_page(dict(row, mod="office"), q)


# Keep the full-result lookups under the per-account search limit.
@pytest.mark.parametrize("offset", range(0, len(DESTINATIONS), 90))
def test_full_page_navigation_examples(viewer, offset):
    expected = dict(list(DESTINATIONS.items())[offset:offset + 90])
    actual = {}
    for query in expected:
        result = viewer.get("/search", params={"q": query})
        assert result.status_code == 200
        assert not result.context["limited"]
        top = result.context["groups"].get("Best match", [])
        actual[query] = top[0]["url"] if top else None
    assert actual == expected


def test_commands_cannot_broaden_search_or_match_incomplete_titles(viewer):
    for query, constraints in [(q, {}) for q in UNSUPPORTED] + [
        ("please display my agenda today", {"scope": "css"}),
        ("patingin po ng unfinished assignments ko", {"category": "documents"}),
        ("check our unit assessment results", {"category": "people"}),
        ("who is at the office tomorrow?", {}),
        ("agenda ko today sa Cebu", {}),
        ("remaining wellness hours ni Mira", {}),
        ("assigned tasks ko for Friday", {}),
        ("latest office notices ADV-2026", {}),
        ("magpahanda ng pagkain para sa pulong bukas", {}),
        ("ilan ang sumagot sa sarbey ng unit A?", {}),
        ("mga inireserba kong silid", {"category": "people"}),
        ("what work is left for me?", {"scope": "css"}),
        ("where are my travel claims?", {"scope": "css"}),
        ("papers for my review", {"category": "documents"}),
        ("request ng office materials", {"category": "people"}),
        ("how do I trace my document DOC-123?", {}),
        ("may pending docs ba ako sa Cebu?", {}),
        ("where are my travel claims TF-2610-1234?", {}),
        ("nasaan ang travel claims ni Mira?", {}),
        ("can I request office supplies for Monday?", {}),
        ("edit profile picture", {"category": "people"}),
        ("office announcements", {"scope": "css"}),
        ("palitan ang profile pic ni Mira", {}),
        ("mga anunsyo sa tanggapan kahapon", {}),
        ("office advisory ADV-123", {}),
        ("maghanap ng dokumento", {"category": "documents"}),
        ("gastos sa paglalakbay", {"scope": "css"}),
        ("submit my work schedule", {"category": "people"}),
        ("look up a document DOC-123", {}),
        ("show my reimbursement claims TF-2610-9999", {}),
        ("work schedule ko bukas", {}),
        ("magsumite ng iskedyul ng trabaho ni Mira", {}),
        ("team ratings", {"category": "people"}),
        ("my booked rooms", {"scope": "css"}),
        ("onsite staff", {"scope": "css"}),
        ("submit a meal request", {"category": "documents"}),
        ("sino naka WFH bukas?", {}),
        ("wellness hours left for Mira", {}),
        ("how are ratings changing over time for Paolo?", {}),
        ("free conference room slots at 3 pm", {}),
        ("my meal orders MR-101", {}),
        ("show me my pending papers", {"scope": "css"}),
        ("upcoming meetings", {"category": "people"}),
        ("my unfinished tasks", {"category": "documents"}),
        ("saan pwedeng humingi ng papel at panulat?", {"category": "help"}),
        ("open my tasks", {"scope": "css"}),
        ("who is working from home", {"scope": "css"}),
        ("is the conference room free?", {"category": "people"}),
        ("who is working from home tomorrow?", {}),
        ("is the conference room free at 3 pm?", {}),
        ("my to-do list", {"scope": "css"}),
        ("my todo list", {"category": "documents"}),
        ("open my to-do list for Friday", {}),
        ("open my tasks", {"category": "documents"}),
        ("open inbox", {}),
        ("ipakita po ang inbox", {}),
        ("ipakita ang mga gawain ko", {"scope": "css"}),
        ("mga naka-assign sa akin", {"category": "people"}),
        ("pakita ang buksan ang mga gawain ko", {}),
        ("mga naka-assign sa akin ni Mira", {}),
        ("i-track ang dokumento DOC-123", {}),
        ("sino ang nasa opisina bukas?", {}),
        ("meeting ko bukas sa Manila", {}),
        ("ilang wellness hours ni Mira?", {}),
        ("open my tas", {}),
        ("open my tasks for Friday", {}),
        ("open open my tasks", {}),
        ("show open my paperwork", {}),
        ("patingin ng docs ko DOC-123", {}),
        ("upcoming meetings with Mira", {}),
        ("tasks assigned to me by Paolo", {}),
        ("saan mag-request ng supplies para sa Cebu?", {}),
    ]:
        page = viewer.get("/search", params={"q": query, **constraints})
        assert not page.context["groups"].get("Best match")
        assert not any(r["url"] in ("/documents/actions?view=work", "/documents/intake")
                       for r in page.context["results"])


def test_css_reporting_scope_and_partial_page_title(viewer):
    reports = viewer.get("/search", params={"scope": "css", "q": "ratings ng bawat team"}).context
    assert reports["groups"]["Best match"][0]["url"] == "/dashboard/teams"
    assert all(item["mod"] == "css" for item in reports["results"])
    # The home page also mentions wellness. Favor the page title, without
    # labeling a fragment as an exact match.
    partial = viewer.get("/search", params={"q": "wellnes", "category": "pages"}).context
    assert partial["results"][0]["url"] == "/wellness"
    assert "Best match" not in partial["groups"]


def test_document_alias_typo_stays_a_suggestion_in_scope(viewer):
    params = {"q": "my documetns", "category": "pages"}
    full = viewer.get("/search", params=params).context
    assert "Best match" not in full["groups"]
    first = full["close_results"][0]
    assert (first["url"], first["match"]) == ("/documents/actions", "close")
    assert viewer.get("/search", params={**params, "scope": "css"}).context["hits"] == 0
    assert viewer.get("/search", params={**params, "category": "documents"}).context["hits"] == 0
    exact = viewer.get("/search", params={"q": "show my pending paperwork"}).context
    assert exact["groups"]["Best match"][0]["url"] == "/documents/actions"
    assert not any(r["url"] == "/documents/actions" for r in exact["close_results"])


def test_record_matching_stays_literal_and_ambiguous_titles_have_no_winner():
    page = {"title": "My tasks", "url": "/work", "section": "Office", "mod": "office"}
    record = {"title": "My tasks", "url": "/documents/7", "section": "Documents", "hint": "DOC-7"}
    query = "open my tasks"
    assert search_sources.match_strength(record, query) == 0
    assert search_sources.match_strength(dict(page, match="close"), query) == 0
    assert search_sources.group_results([page, record], query)["Best match"] == [page]
    tied = dict(record, title="Open my tasks")
    assert "Best match" not in search_sources.group_results([page, tied], query)


def _open_palette(page):
    # Until search.js initializes the dialog, tapping submits the native form.
    page.locator('#navSearchBtn[aria-controls="cmdk"]').tap()


def _fill_search(page, field, query):
    # A previous debounced lookup can finish after the next fill starts.
    def matches_query(response):
        url = urlsplit(response.url)
        return url.path == "/api/search" and parse_qs(url.query).get("q") == [query]

    with page.expect_response(matches_query) as lookup:
        field.fill(query)
    assert lookup.value.ok


def test_mobile_navigation_before_ask(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            asked = []
            page.route("**/api/ai/**", lambda r: (asked.append(r.request.url), r.abort()))
            page.goto(base + "/")
            _open_palette(page)
            field = page.locator("#cmdkInput")
            results = page.locator("#cmdkResults")
            selected = results.locator('a[aria-selected="true"]')
            # Synchronous input and selection measure what a quick Enter will do.
            actual = field.evaluate("""(input, queries) => Object.fromEntries(queries.map(q => {
                input.value = q;
                input.dispatchEvent(new Event('input', {bubbles: true}));
                const row = document.querySelector('#cmdkResults a[aria-selected=true]');
                return [q, row && row.getAttribute('href')];
            }))""", list(DESTINATIONS))
            assert actual == DESTINATIONS
            assert not page.evaluate("CSSSearch.search('Please display my agenda today', 'css').length")
            # Ask and ordinary keyword hits may remain. No shortcut should
            # silently strip qualifiers and preselect the unqualified page.
            for query in UNSUPPORTED:
                field.fill(query)
                assert not results.locator(".search-best").count(), query
            for query in ("ipakita po ang inbox", "sino ang nasa opisina bukas?",
                          "i-track ang dokumento DOC-123", "profile ko ni Mira",
                          "patingin ng docs ko DOC-123", "tasks assigned to me by Paolo",
                          "upcoming meetings with Mira", "show open my paperwork",
                          "palitan ang profile pic ni Mira", "mga anunsyo sa tanggapan kahapon",
                          "how do I trace my document DOC-123?", "may pending docs ba ako sa Cebu?",
                          "where are my travel claims TF-2610-1234?", "nasaan ang travel claims ni Mira?",
                          "can I request office supplies for Monday?"):
                assert not page.evaluate("q => CSSSearch.search(q).length", query), query
            assert not page.evaluate("CSSSearch.search('pending docs ko', 'css').length")
            assert page.evaluate("CSSSearch.search('ulat ng activities', 'css')[0].url") == "/reports?type=2"
            assert not page.evaluate("CSSSearch.search('office announcements', 'css').length")
            for name, query in (("photo", "Palitan ang profile pic ko"),
                                ("notices", "Mga anunsyo sa tanggapan"),
                                ("documents", "mga papeles na naghihintay sa akin"),
                                ("work", "tasks assigned to me"),
                                ("calendar", "May meetings ba ako today?"),
                                ("supplies", "Saan magre-request ng office supplies?")):
                _fill_search(page, field, query)
                expect(results.locator(".palette-loading")).to_have_count(0)
                expect(selected).to_have_attribute("href", {
                    "photo": "/me", "notices": "/advisories",
                    "documents": "/documents/actions", "work": "/documents/actions?view=work",
                    "calendar": "/calendar", "supplies": "/supplies",
                }[name])
                if query.endswith("?"):
                    expect(results.locator("a[data-ask]")).to_contain_text(query)
                page.screenshot(path=tmp_path / f"phrases-{name}.png")
            field.fill("Who is onsite tomorrow?")
            expect(selected).to_have_attribute("data-ask", "")
            _fill_search(page, field, "Who is onsite?")
            expect(selected).to_have_attribute("href", "/work-arrangement/day")
            expect(results.locator("[data-ask]")).to_have_count(1)
            page.screenshot(path=str(tmp_path / "search-onsite.png"))
            field.press("Enter")
            expect(page).to_have_url(base + "/work-arrangement/day")
            _open_palette(page)
            _fill_search(page, field, "my to-do list")
            expect(selected).to_have_attribute("href", "/documents/actions?view=work")
            expect(selected.locator(".pi-title")).to_have_text("My work")
            page.screenshot(path=tmp_path / "search-todo.png")
            field.press("Enter")
            expect(page).to_have_url(base + "/documents/actions?view=work")
            expect(page.locator('[data-tour="documents-work-views"] [aria-current="page"]')).to_have_text(
                "Needs my action")
            assert not asked
        finally:
            context.close()
            conn.close()


def test_phone_tracking_travel_and_schedules(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            asked = []
            page.route("**/api/ai/**", lambda route: (asked.append(route.request.url), route.abort()))
            page.goto(base + "/")
            _open_palette(page)
            field = page.locator("#cmdkInput")
            results = page.locator("#cmdkResults")
            selected = results.locator("a[aria-selected=true]")
            for name, query, target in [
                ("trace", "How do I trace my document?", "/documents"),
                ("pending", "May pending docs ba ako?", "/documents/actions"),
                ("travel", "Travel claims ko nasaan na?", "/travel"),
                ("supplies", "Can I request office supplies?", "/supplies"),
                ("claims", "Patingin ng travel reimbursements ko", "/travel"),
                ("schedule", "Work schedule ko", "/work-arrangement"),
                ("file", "Magsumite ng iskedyul ng trabaho", "/work-arrangement/file"),
                ("register", "Search ng dokumento", "/documents"),
                ("track", "Where can I track a document?", "/documents"),
            ]:
                assert not page.evaluate("q => CSSSearch.search(q, 'css').length", query)
                _fill_search(page, field, query)
                expect(results.locator(".palette-loading")).to_have_count(0)
                expect(selected).to_have_attribute("href", target)
                if query.endswith("?"):
                    expect(results.locator("a[data-ask]")).to_contain_text(query)
                page.screenshot(path=tmp_path / f"tracking-{name}.png")
            field.press("Enter")
            expect(page).to_have_url(base + "/documents")
            assert not asked
        finally:
            context.close()
            conn.close()


def test_phone_reports_attendance_and_bookings(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            asked = []
            page.route("**/api/ai/**", lambda route: (asked.append(route.request.url), route.abort()))
            page.goto(base + "/")
            _open_palette(page)
            field = page.locator("#cmdkInput")
            results = page.locator("#cmdkResults")
            selected = results.locator("a[aria-selected=true]")
            assert page.evaluate("CSSSearch.search('team ratings','css')[0].url") == "/dashboard/teams"
            assert not page.evaluate("CSSSearch.search('onsite staff','css').length")
            for name, query, target in [
                ("ratings", "Ratings ng bawat team", "/dashboard/teams"),
                ("roster", "Sino naka WFH today?", "/work-arrangement/day"),
                ("balance", "Natitirang oras ng pahinga", "/wellness"),
                ("apply", "Mag-apply ng wellness break", "/wellness/apply"),
                ("slots", "Free conference room slots", "/rooms"),
                ("bookings", "My booked rooms", "/rooms/mine"),
                ("new", "Humiling ng pagkain", "/meals/new"),
                ("history", "Nasaan ang meal requests ko?", "/meals/mine"),
            ]:
                _fill_search(page, field, query)
                expect(results.locator(".palette-loading")).to_have_count(0)
                expect(selected).to_have_attribute("href", target)
                if query.endswith("?"):
                    expect(results.locator("a[data-ask]")).to_contain_text(query)
                page.screenshot(path=tmp_path / f"services-{name}.png")
            field.press("Enter")
            expect(page).to_have_url(base + "/meals/mine")
            _open_palette(page)
            for query in ("Sino naka WFH bukas?", "Is the conference room free at 3 pm?"):
                field.fill(query)
                expect(selected).to_have_attribute("data-ask", "")
            assert not asked
        finally:
            context.close()
            conn.close()


def test_phone_roster_and_room_questions(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            asked = []
            page.route("**/api/ai/**", lambda route: (asked.append(route.request.url), route.abort()))
            field = page.locator("#cmdkInput")
            results = page.locator("#cmdkResults")
            selected = results.locator("a[aria-selected=true]")
            for query, qualified, name in [
                ("who is working from home", "Who is working from home tomorrow?", "roster"),
                ("is the conference room free?", "Is the conference room free at 3 pm?", "room"),
            ]:
                page.goto(base + "/")
                _open_palette(page)
                _fill_search(page, field, query)
                expect(results.locator(".palette-loading")).to_have_count(0)
                expect(selected).to_have_attribute("href", DESTINATIONS[query])
                expect(results.locator("a[data-ask]")).to_contain_text(query)
                page.screenshot(path=tmp_path / f"search-{name}.png")
                field.press("ArrowDown")
                expect(selected).to_have_attribute("data-ask", "")
                field.press("ArrowUp")
                field.press("Enter")
                expect(page).to_have_url(base + DESTINATIONS[query])
                _open_palette(page)
                field.fill(qualified)
                expect(selected).to_have_attribute("data-ask", "")
                expect(selected).to_contain_text(qualified)
            assert not asked
        finally:
            context.close()
            conn.close()


def test_taglish_home_keeps_original_query_and_ask_option(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            asked = []
            page.route("**/api/ai/**", lambda route: (asked.append(route.request.url), route.abort()))
            page.goto(base + "/")
            home = page.locator(".oc-search")
            field = home.locator(".gsearch-input")
            query = "Ilang wellness hours ko?"
            _fill_search(page, field, query)
            expect(home.locator("a[aria-selected=true]")).to_have_attribute("href", "/wellness")
            expect(home.locator("a[data-ask]")).to_contain_text(query)
            page.screenshot(path=str(tmp_path / "taglish-home.png"))
            field.press("Enter")
            expect(page).to_have_url(base + "/wellness")
            assert not asked
        finally:
            context.close()
            conn.close()


def test_phone_dated_steps_and_personal_work_week(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    st.set_setting(conn, "documents.enabled", "1")
    conn.commit()
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(base + "/")
            for query, path, selector, image in [
                ("What paperwork needs my review today?", "/documents/actions?deadline=today",
                 "#step-deadline", "steps"),
                ("Work arrangement ko this week", "/work-arrangement", ".wa-week", "week"),
            ]:
                _open_palette(page)
                field = page.locator("#cmdkInput")
                field.fill(query)
                field.press("Enter")
                expect(page).to_have_url(base + path)
                control = page.locator(selector)
                expect(control).to_be_visible()
                control.scroll_into_view_if_needed()
                for width in (320, 390, 1024, 390):
                    page.set_viewport_size({"width": width, "height": 844})
                    assert control.evaluate("e => e.getBoundingClientRect().right <= innerWidth")
                    assert control.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                page.screenshot(path=str(tmp_path / (image + ".png")))
                if image == "steps":
                    expect(control).to_have_value("today")
                    control.select_option("week")
                    page.get_by_role("button", name="Apply filters").tap()
                    expect(page.locator("#step-deadline")).to_have_value("week")
                    assert parse_qs(urlsplit(page.url).query)["deadline"] == ["week"]
                else:
                    expect(control.locator("time")).to_have_count(5)
        finally:
            context.close()
            conn.close()

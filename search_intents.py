"""Small, closed vocabulary for composing navigation requests.

The browser receives this vocabulary and only the rules attached to visible
pages. No query, record content or user-specific decision is cached here.
"""

# Use the longest recognized phrase (at most four words). Empty labels are
# grammatical glue. Keep ownership, actions, time and subjects meaningful.
_WORDS = {
    "": ("a an the any is are was do does can could would did i have has how what which where should "
         "when many much still else there on to for please po naman paki ang ng na mga ba pa sa para "
         "may mayroon meron paano saan nasaan kailan kelan ilan ilang anong ano aling alin gaano "
         "ako akong gusto nais sana sanang bang kumusta puwede pwede puwedeng pwedeng kindly want like|"
         "i would like|can you|could you|would you|that are|that is|ano pang|what's|which of|do we have|"
         "i need to|saan makikita|saan mahahanap|where can we|can we|could we|kung may|kung mayroon|kung meron|"
         "gusto ko|gusto kong|nais ko|nais kong|have there been|has there been|have we had"),
    "view": ("view see show list check display open find locate access listahan buksan ipakita pakita "
             "tingnan tignan hanapin mahahanap silipin patingin patingnan makita makikita malaman malalaman|"
             "take me to|let me see|pull up|bring up|go to|show me|show us|look for|"
             "paki-check|pakicheck|pakitingnan|pakipakita|pakibukas|pakihanap|"
             "saan ko makikita|paano ko makikita|saan ko malalaman|paano ko malalaman"),
    "mine": "my me mine ko kong akin aking|of my|by me|ba ako|ba akong|ko lang|ko lamang|ko pang|ko pa bang|ko pa rin",
    "page": "page form pahina",
    "group": "our namin natin ating aming tayo tayong|of our",
    "docs": "document documents doc docs paper papers paperwork dokumento dokumentong papeles",
    "track": ("track tracking tracker trace lookup register talaan subaybayan sundan susundan masusundan "
              "masusubaybayan mag-track|follow up|look up|mag track|in the office register|in our office register|"
              "in the register|in the tracker|on the register|on the tracker"),
    "review": ("review action pending awaiting waiting susuriin suriin asikasuhin kailangan dapat kailangang i-review "
               "rerepasuhin tapusin gawin nakabinbin nakabinbing aksyunan aksiyunan|"
               "act on|need to|for review|need to do|to review|to finish|to complete|need my review|"
               "require my review|need my attention|require my attention|for my review|for my action|"
               "waiting on me|waiting for me|for me to review|for me to do"),
    "tasks": ("task tasks assignment assignments assigned gawain gawaing tungkulin nakatalaga itinalaga naka-assign|"
              "naka assign|open assignments|open tasks|to-do list|to do list|todo list"),
    "left": ("unfinished outstanding remaining left natitira natitirang|hindi pa tapos|hindi ko pa tapos|"
             "di pa tapos|di ko pa tapos|still open|remain open|remains open|not yet done|not yet finished"),
    "work": "work trabaho|current work",
    "schedule": "schedule schedules scheduled iskedyul arrangement arrangements nakatakda nakatakdang",
    "file": ("submit file magsumite magsusumite magpasa magpapasa maghain maghahain magfile mag-file "
             "mag-submit|mag file|mag submit"),
    "edit": "update edit change replace upload baguhin babaguhin palitan papalitan i-update magpalit magpapalit|i update",
    "new": "new latest recent current bagong bago pinakabagong pinakahuling",
    "calendar": "agenda calendar kalendaryo|nasa kalendaryo|nasa calendar|nasa agenda",
    "meeting": "meeting meetings pulong pagpupulong miting",
    "today": "today ngayon today's|ngayong araw|as of today|sa araw na ito|right now",
    "profile": "profile",
    "photo": "photo picture pic larawan litrato retrato",
    "office": "office opisina tanggapan|from the office|from our office",
    "notice": ("advisory advisories announcement announcements notice notices updates bulletins "
               "pabatid anunsyo anunsiyo abiso"),
    "activity": "activity activities event events aktibidad",
    "scores": "rating ratings score scores evaluation evaluations assessment assessments marka pagtatasa pagsusuri",
    "report": "report reports results ulat resulta",
    "unit": "team teams unit units pangkat|by team|by unit|per unit|per team|bawat pangkat",
    "survey": "survey surveys sarbey talatanungan questionnaire",
    "response": ("answer answers answered responded responses response participation took taken completed "
                 "sumagot tumugon pakikilahok sagot tugon nag-answer nag-respond nagsagot|"
                 "nag answer|nag respond|nag-fill out|nag fill out|filled out|filled in|participated in|replied to|took part in"),
    "people": ("people staff colleagues employees kawani manggagawa empleyado tao taong coworkers|"
               "staff members|mga naka"),
    "trend": "trend trends pagbabago nagbago nagbabago changed changing|trend in|trends in|pagtaas at pagbaba",
    "who": "who sino sinu-sino|who's",
    "onsite": ("onsite on-site|nasa opisina|nasa tanggapan|nasa office|pumasok sa opisina|"
               "pumasok sa tanggapan|pumasok sa ating opisina|pumasok sa aming opisina|"
               "pumasok sa ating tanggapan|nasa ating opisina|nasa aming opisina|nasa ating tanggapan|"
               "nasa aming tanggapan|on site|in the office|at the office|in our office|at our office|"
               "reporting to the office|reporting onsite"),
    "remote": ("wfh remote remotely naka-wfh|from home|work from home|sa bahay|mula sa bahay|mula sa kanilang bahay|"
               "nasa bahay|sa kanilang bahay|sa sariling bahay|sa bahay nila"),
    "working": "working works nagtatrabaho naka|on duty",
    "wellness": "wellness pahinga",
    "hours": "time hours oras|hours of|time for|oras para sa",
    "balance": "balance",
    "available": "available availability free bakante bakanteng maluwag vacant",
    "break": "break",
    "request": "request apply book humiling hihiling mag-request magrequest mag-apply|mag request|mag apply|apply for",
    "room": "room rooms silid silid-pulungan|conference room|conference rooms|silid pulungan",
    "reserved": ("bookings booking booked reserved reservations reservation inireserba pinareserba "
                 "na-book reserbasyon|did i reserve|did i book|have i booked|have i reserved|i booked|i reserved"),
    "food": "meal meals food pagkain|kahilingan sa pagkain|kahilingan para sa pagkain",
    "order": ("order maghanda magpahanda magpapahanda mag-order magoorder mag-oorder|"
              "mag order|place an order|place the order"),
    "place": "place",
    "history": ("orders requests hiniling status history submitted previous past nakaraan nakaraang|"
                "status of|history of|i placed|i submitted|i requested|na-order ko|na order ko"),
    "trip": "travel trip biyahe paglalakbay",
    "expense": ("expenses expense costs gastos gastusin ginastos nagastos|magkano ang ginastos|"
                "magkano ang gastos|magkano ang nagastos|magkano ang gastusin"),
    "claim": "claims claim reimbursement reimbursements kahilingan",
    "supply": "supplies supply stationery kagamitan gamit",
    "obtain": "requisition makakakuha humingi pahingi",
}


def _vocabulary():
    words = {}
    for label, text in _WORDS.items():
        single, *phrases = text.split("|")
        for word in [*single.split(), *phrases]:
            if word in words or len(word.split()) > 4:
                raise ValueError(f"Invalid or duplicate search term: {word}")
            words[word] = label
    return words


VOCABULARY = _vocabulary()


# A rule needs all concepts in its first column and accepts only those
# plus its second column. Keep actions separate from personal history.
_RULES = {
    "document_register": [("docs track", "mine page office"), ("docs track group", "page office")],
    "documents": [("docs review", "mine")],
    "work": [("tasks", "mine review left"), ("tasks mine today", "review left"), ("work left", "mine")],
    "work_arrangement": [("work schedule", "mine")],
    "work_arrangement_file": [("work schedule file", "new mine page"), ("work schedule edit", "mine")],
    "calendar": [("calendar", "mine today meeting page"), ("meeting mine", "today schedule"),
                 ("meeting today", "schedule"), ("schedule mine today", "")],
    "my_profile": [("profile photo", "mine"), ("photo edit", "profile mine new")],
    "advisories": [("notice", "office new group"), ("notice new today", "office group")],
    "activities": [("activity scores", "group report")],
    "teams": [("unit scores", "group report")],
    "participation": [("survey response", "people report group")],
    "trends": [("trend scores", "report group office")],
    "work_arrangement_day": [
        ("onsite who", "working people office today group"), ("onsite people", "working office today group"),
        ("who working office", "people today group"),
        ("remote who", "working people today group"), ("remote people", "working today group"),
    ],
    "wellness": [("wellness hours", "available balance left mine break"),
                 ("wellness hours left", "mine break today available"),
                 ("wellness balance", "mine left available break today")],
    "wellness_apply": [("wellness request", "break mine hours file"),
                       ("wellness file", "break mine claim hours")],
    "rooms": [("room available", "meeting today")],
    "rooms_mine": [("room reserved", "meeting mine history")],
    "rooms_meals_mine": [("food order", "meeting new place"), ("food order meeting", "group new place"),
                         ("food request meeting", "group new"),
                         ("food request new", "")],
    "meals_mine": [("food history", "track request mine order meeting"), ("food request mine", "track")],
    "travel_mine": [("trip claim", "expense mine history"), ("trip expense", "mine history")],
    "supplies": [("supply", "office obtain request mine page"), ("supply order", "office mine"),
                 ("supply obtain office", "group"), ("supply request office", "group file new page"),
                 ("supply request file", "office mine page new"), ("supply request new", "office mine page")],
}

RULES = {key: [(required.split(), optional.split()) for required, optional in rules]
         for key, rules in _RULES.items()}


def concepts(query):
    """Mirror intentConcepts in search.js. Unknown words stop the entire match."""
    if not query or len(query) > 120:
        return set()
    words = query.replace("’", "'").removesuffix("?").split()
    if len(words) > 16:
        return set()
    result = set()
    i = 0
    while i < len(words):
        # In "team A" the letter identifies a specific unit, not an article.
        if words[i] == "a" and "unit" in result:
            return set()
        for end in range(min(i + 4, len(words)), i, -1):
            label = VOCABULARY.get(" ".join(words[i:end]))
            if label is not None:
                break
        else:
            return set()
        if label == "view" and result:
            return set()
        if label:
            result.add(label)
        i = end
    result.discard("view")
    return result


def matches(rules, query):
    terms = concepts(query)
    return bool(terms) and any(terms.issuperset(required)
                               and not terms.difference(required, optional)
                               for required, optional in rules)

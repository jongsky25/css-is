"""Small, closed vocabulary for composing navigation requests.

The browser receives this vocabulary and only the rules attached to visible
pages. No query, record content or user-specific decision is cached here.
"""

# Use the longest recognized phrase (at most four words). Empty labels are
# grammatical glue. Keep ownership, actions, time and subjects meaningful.
_WORDS = {
    "": ("a an the any is are was do does can could would did i have has how what which where should "
         "when many much still else there on to for please po naman paki ang ng na mga ba pa sa para "
         "may paano saan nasaan kailan kelan ilan ilang anong ano aling alin gaano "
         "ako akong gusto nais bang kumusta puwede pwede puwedeng pwedeng kindly want like|"
         "i would like|can you|could you|would you|that are|that is|ano pang|what's|which of|do we have|"
         "i need to|saan makikita|saan mahahanap"),
    "view": ("view see show list check display open find locate access listahan buksan ipakita pakita "
             "tingnan tignan hanapin mahahanap silipin patingin patingnan makita makikita|"
             "take me to|let me see|pull up|bring up|go to|show me|saan ko makikita|paano ko makikita"),
    "mine": "my me mine ko kong akin aking|of my|ba ako|ba akong|ko lang|ko lamang",
    "page": "page form pahina",
    "group": "our namin natin ating aming tayo tayong|of our",
    "docs": "document documents doc docs paper papers paperwork dokumento dokumentong papeles",
    "track": ("track tracking tracker trace lookup register talaan subaybayan sundan susundan masusundan "
              "masusubaybayan mag-track|follow up|look up|mag track"),
    "review": ("review action pending awaiting waiting susuriin suriin asikasuhin kailangan dapat kailangang i-review "
               "rerepasuhin tapusin gawin nakabinbin nakabinbing|"
               "act on|need to|for review|need to do|to review|to finish|to complete"),
    "tasks": ("task tasks assignment assignments assigned gawain gawaing nakatalaga itinalaga naka-assign|"
              "naka assign|open assignments|open tasks|to-do list|to do list|todo list"),
    "left": ("unfinished outstanding remaining left natitira natitirang|hindi pa tapos|hindi ko pa tapos|"
             "di pa tapos|di ko pa tapos"),
    "work": "work trabaho",
    "schedule": "schedule schedules iskedyul arrangement arrangements",
    "file": ("submit file magsumite magsusumite magpasa magpapasa maghain maghahain magfile mag-file "
             "mag-submit|mag file|mag submit"),
    "edit": "update edit change replace upload baguhin babaguhin palitan papalitan i-update magpalit magpapalit|i update",
    "new": "new latest recent current bagong bago pinakabagong pinakahuling",
    "calendar": "agenda calendar kalendaryo|nasa kalendaryo|nasa calendar|nasa agenda",
    "meeting": "meeting meetings pulong pagpupulong miting",
    "today": "today ngayon today's|ngayong araw|as of today|sa araw na ito",
    "profile": "profile",
    "photo": "photo picture pic larawan litrato",
    "office": "office opisina tanggapan|from the office|from our office",
    "notice": ("advisory advisories announcement announcements notice notices updates bulletins "
               "pabatid anunsyo anunsiyo abiso"),
    "activity": "activity activities event events aktibidad",
    "scores": "rating ratings score scores evaluation evaluations assessment assessments marka pagtatasa pagsusuri",
    "report": "report reports results ulat resulta",
    "unit": "team teams unit units pangkat|by team|by unit|per unit|per team|bawat pangkat",
    "survey": "survey surveys sarbey talatanungan questionnaire",
    "response": ("answer answers answered responded responses response participation took completed "
                 "sumagot tumugon pakikilahok sagot tugon"),
    "people": "people staff colleagues employees kawani manggagawa empleyado tao coworkers",
    "trend": "trend trends pagbabago nagbago nagbabago changed changing|trend in|trends in|pagtaas at pagbaba",
    "who": "who sino sinu-sino|who's",
    "onsite": ("onsite on-site|nasa opisina|nasa tanggapan|nasa office|pumasok sa opisina|"
               "pumasok sa tanggapan|pumasok sa ating opisina|pumasok sa aming opisina|"
               "pumasok sa ating tanggapan|on site|in the office|at the office|in our office|at our office"),
    "remote": ("wfh remote remotely naka-wfh|from home|work from home|sa bahay|mula sa bahay|mula sa kanilang bahay|"
               "nasa bahay|sa kanilang bahay|sa sariling bahay|sa bahay nila"),
    "working": "working works nagtatrabaho naka|on duty",
    "wellness": "wellness pahinga",
    "hours": "time hours oras",
    "balance": "balance",
    "available": "available availability free bakante bakanteng maluwag",
    "break": "break",
    "request": "request apply book humiling hihiling mag-request magrequest mag-apply|mag request|mag apply|apply for",
    "room": "room rooms silid silid-pulungan|conference room|conference rooms|silid pulungan",
    "reserved": ("bookings booking booked reserved reservations reservation inireserba pinareserba "
                 "na-book reserbasyon|did i reserve|did i book|have i booked|have i reserved|i booked|i reserved"),
    "food": "meal meals food pagkain",
    "order": ("order maghanda magpahanda magpapahanda mag-order magoorder mag-oorder|"
              "mag order|place an order|place the order"),
    "place": "place",
    "history": "orders requests hiniling status history submitted previous past nakaraan nakaraang",
    "trip": "travel trip biyahe paglalakbay",
    "expense": "expenses expense costs gastos gastusin ginastos",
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
    "document_register": [("docs track", "mine page"), ("docs track group", "page")],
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
        ("onsite who", "working people office today group"), ("onsite people", "working office today"),
        ("remote who", "working people today"), ("remote people", "working today"),
    ],
    "wellness": [("wellness hours", "available balance left mine break"), ("wellness balance", "mine left available")],
    "wellness_apply": [("wellness request", "break mine hours file"),
                       ("wellness file", "break mine claim")],
    "rooms": [("room available", "meeting today")],
    "rooms_mine": [("room reserved", "meeting mine history")],
    "rooms_meals_mine": [("food order", "meeting new place"), ("food request meeting", "new"),
                         ("food request new", "")],
    "meals_mine": [("food history", "track request mine order"), ("food request mine", "track")],
    "travel_mine": [("trip claim", "expense mine history"), ("trip expense", "mine history")],
    "supplies": [("supply", "office obtain request mine page"), ("supply order", "office mine")],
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

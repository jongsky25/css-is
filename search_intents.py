"""Small, closed vocabulary for composing navigation requests.

The browser receives this vocabulary and only the rules attached to visible
pages. No query, record content or user-specific decision is cached here.
"""

# Use the longest recognized phrase (at most four words). Empty labels are
# grammatical glue. Keep ownership, actions, time and subjects meaningful.
_WORDS = {
    "": ("a an the any is are was do does can could would did i have has how what which where "
         "when many much still else there on to for please po naman ang ng na mga ba pa sa para "
         "may paano saan nasaan kailan kelan ilan ilang anong ano aling alin gaano "
         "ako akong gusto nais bang kumusta puwede pwede puwedeng pwedeng kindly want like|"
         "i would like|can you|could you|would you"),
    "view": ("view see show list check display open find locate access buksan ipakita pakita tingnan tignan hanapin "
             "patingin patingnan makita makikita|bring up|go to|show me|saan ko makikita|paano ko makikita"),
    "mine": "my me mine ko kong akin aking|of my|ba ako|ba akong",
    "page": "page form pahina",
    "group": "our namin natin",
    "docs": "document documents doc docs paper papers paperwork dokumento dokumentong papeles",
    "track": "track tracking tracker trace lookup register talaan subaybayan sundan masusubaybayan|follow up",
    "review": ("review action pending awaiting waiting susuriin suriin asikasuhin kailangan dapat|"
               "act on|need to|for review|need to do"),
    "tasks": "task tasks assignment assignments assigned gawain gawaing nakatalaga itinalaga naka-assign|naka assign",
    "left": "unfinished outstanding remaining left natitira natitirang|hindi pa tapos|hindi ko pa tapos",
    "work": "work trabaho",
    "schedule": "schedule schedules iskedyul arrangement arrangements",
    "file": "submit file magsumite magpasa maghain magfile mag-file mag-submit|mag file|mag submit",
    "edit": "update edit change replace upload baguhin palitan i-update",
    "new": "new latest recent current bagong bago pinakabagong",
    "calendar": "agenda calendar kalendaryo",
    "meeting": "meeting meetings pulong pagpupulong",
    "today": "today ngayon|ngayong araw",
    "profile": "profile",
    "photo": "photo picture pic larawan litrato",
    "office": "office opisina tanggapan|from the office|from our office",
    "notice": ("advisory advisories announcement announcements notice notices updates bulletins "
               "pabatid anunsyo anunsiyo"),
    "activity": "activity activities event events aktibidad",
    "scores": "rating ratings score scores evaluation evaluations assessment assessments marka pagtatasa pagsusuri",
    "report": "report reports results ulat resulta",
    "unit": "team teams unit units pangkat",
    "survey": "survey surveys sarbey talatanungan",
    "response": "answer answers answered responded responses response participation took completed sumagot tumugon pakikilahok",
    "people": "people staff colleagues employees kawani empleyado",
    "trend": "trend trends pagbabago|trend in|trends in|pagtaas at pagbaba",
    "who": "who sino sinu-sino|who's",
    "onsite": "onsite on-site|nasa opisina|nasa tanggapan|pumasok sa opisina|on site|in the office|at the office",
    "remote": "wfh remote remotely naka-wfh|from home|work from home|sa bahay|mula sa bahay|nasa bahay",
    "working": "working works nagtatrabaho naka",
    "wellness": "wellness pahinga",
    "hours": "time hours oras",
    "balance": "balance",
    "available": "available availability free bakante bakanteng maluwag",
    "break": "break",
    "request": "request apply book humiling hihiling mag-request magrequest mag-apply|mag request|mag apply|apply for",
    "room": "room rooms silid silid-pulungan|conference room|conference rooms|silid pulungan",
    "reserved": "bookings booking booked reserved reservations reservation inireserba pinareserba na-book reserbasyon",
    "food": "meal meals food pagkain",
    "order": "order maghanda magpahanda mag-order|mag order|place an order|place the order",
    "history": "orders requests hiniling status history submitted",
    "trip": "travel trip biyahe paglalakbay",
    "expense": "expenses expense costs gastos gastusin",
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
    "work": [("tasks", "mine review left"), ("work left", "mine")],
    "work_arrangement": [("work schedule", "mine")],
    "work_arrangement_file": [("work schedule file", "new mine page"), ("work schedule edit", "mine")],
    "calendar": [("calendar", "mine today meeting page"), ("meeting mine", "today schedule"),
                 ("schedule mine today", "")],
    "my_profile": [("profile photo", "mine edit"), ("photo edit", "mine")],
    "advisories": [("notice", "office new group")],
    "activities": [("activity scores", "report")],
    "teams": [("unit scores", "group report")],
    "participation": [("survey response", "people report group")],
    "trends": [("trend scores", "report group")],
    "work_arrangement_day": [
        ("onsite who", "working people office today"), ("onsite people", "working office today"),
        ("remote who", "working people today"), ("remote people", "working today"),
    ],
    "wellness": [("wellness hours", "available balance left mine"), ("wellness balance", "mine")],
    "wellness_apply": [("wellness request", "break mine hours"), ("wellness file", "break mine")],
    "rooms": [("room available", "meeting today")],
    "rooms_mine": [("room reserved", "meeting mine")],
    "rooms_meals_mine": [("food order", "meeting new"), ("food request meeting", "new"), ("food request new", "")],
    "meals_mine": [("food history", "track request mine"), ("food request mine", "track")],
    "travel_mine": [("trip claim", "expense mine"), ("trip expense", "mine")],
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

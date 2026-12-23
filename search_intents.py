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
         "that i need to|that i have to|i need to|saan makikita|saan mahahanap|where can we|where can i find|can we|could we|"
         "kung may|kung mayroon|kung meron|kung paano|puwede ba akong|pwede ba akong|"
         "gusto ko|gusto kong|nais ko|nais kong|have there been|has there been|have we had|"
         "gaano karaming|gaano pang karaming|gaano pa karaming|gaano na karaming|ilan pang|ilang pang|"
         "how many more|how much more|how much of|which ones|which of the|i'd like to|can you tell me|could you tell me"),
    "view": ("view see show list check display open find locate access listahan buksan ipakita pakita "
             "tingnan tignan hanapin mahahanap silipin patingin patingnan makita makikita malaman malalaman|"
             "take me to|let me see|pull up|bring up|go to|show me|show us|look for|"
             "open list of|open ang list|open po ng list|"
             "let me check|show a list of|give a list of|list of|i want to see|i need to see|i need to check|"
             "paki-check|pakicheck|pakitingnan|pakipakita|pakibukas|pakihanap|pakitingin|paki check|paki tingnan|paki show|"
             "saan ko makikita|paano ko makikita|saan ko malalaman|paano ko malalaman|"
             "puwede ko bang makita|pwede ko bang makita|patingin naman ng|can i get|could i get"),
    "mine": ("my me mine ko kong akin aking|of my|by me|ba ako|ba akong|ko lang|ko lamang|"
             "ko pang|ko pa bang|ko pa rin|for myself|what do i have|sarili kong"),
    "page": "page form pahina",
    "here": "here",
    "group": "our namin natin ating aming tayo tayong|of our",
    "docs": "document documents doc docs paper papers paperwork dokumento dokumentong papel papeles",
    "track": ("track tracking tracker trace lookup register talaan subaybayan sundan susundan masusundan "
              "masusubaybayan mag-track|follow up|look up|mag track|i-track|i track|pa-track|pa track|paki-track|paki track|"
              "in the office register|in our office register|"
              "register of|in the register|in the tracker|on the register|on the tracker"),
    "review": ("review action pending awaiting waiting susuriin suriin asikasuhin kailangan dapat kailangang i-review "
               "rerepasuhin tapusin gawin nakabinbin nakabinbing aksyunan aksiyunan|"
               "act on|need to|for review|need to do|to review|to finish|to complete|"
               "for my review|for my action|"
               "waiting on me|waiting for me|for me to review|for me to do|"
               "i need to finish|i need to complete|i need to review|i need to do|"
               "need to review|have to do|kailangan pang|dapat pang|"
               "kailangan kong tingnan|kailangang tingnan|kailangan ng aksyon"),
    "things": "things",
    "tasks": ("task tasks assignment assignments assigned gawain gawaing tungkulin nakatalaga itinalaga naka-assign|"
              "naka assign|open assignments|open tasks|to-do list|to do list|todo list|to-do|to-do items|things to do"),
    "left": ("unfinished outstanding remaining remains remain left natitira natitirang|hindi pa tapos|hindi ko pa tapos|"
             "di pa tapos|di ko pa tapos|still open|remain open|remains open|not yet done|not yet finished|"
             "not done|not finished|hindi tapos|di tapos"),
    "work": "work trabaho|current work",
    "schedule": ("schedule schedules scheduled iskedyul arrangement arrangements nakatakda nakatakdang nakaiskedyul|"
                 "schedule page|arrangement page|pahina ng iskedyul"),
    "file": ("submit file isumite ipasa ihain ihahain isusumite ipapasa magsumite magsusumite "
             "magpasa magpapasa maghain maghahain magfile mag-file mag-submit i-submit submission pagsusumite|mag file|mag submit"),
    "edit": ("update edit change replace upload baguhin babaguhin palitan papalitan mapapalitan mababago "
             "i-update magpalit magpapalit mag-upload|i update|mag upload"),
    "new": "new latest recent current bagong bago pinakabagong pinakahuling|most recent",
    "calendar": "agenda calendar kalendaryo|nasa kalendaryo|nasa calendar|nasa agenda",
    "meeting": "meeting meetings pulong pagpupulong miting",
    "tomorrow": "tomorrow bukas",
    "week": "|this week|this week's|ngayong linggo|sa linggong ito|sa linggo na ito",
    "today": "today ngayon today's|ngayong araw|ngayong araw na ito|as of today|sa araw na ito|right now",
    "profile": "profile",
    "photo": "photo picture pic larawan litrato retrato",
    "office": "office opisina tanggapan|from the office|from our office",
    "news": "balita",
    "notice": ("advisory advisories announcement announcements notice notices updates bulletin bulletins "
               "pabatid anunsyo anunsiyo abiso"),
    "activity": "activity activities event events aktibidad",
    "scores": "rating ratings score scores evaluation evaluations assessment assessments marka pagtatasa pagsusuri",
    "report": "report reports results ulat resulta",
    "unit": ("team teams unit units pangkat|by team|by unit|per unit|per team|"
             "bawat pangkat|bawat unit|bawat team|each team|each unit"),
    "survey": "survey surveys sarbey talatanungan questionnaire",
    "response": ("answer answers answered responded responses response participation took taken completed "
                 "sumagot tumugon pakikilahok sagot tugon nag-answer nag-respond nagsagot|"
                 "nag answer|nag respond|nag-fill out|nag fill out|filled out|filled in|"
                 "participated in|participation in|replied to|took part in"),
    "people": ("people staff colleagues employees workers kawani manggagawa empleyado empleyadong "
               "tao taong coworkers|"
               "staff members|mga naka"),
    "trend": ("trend trends pagbabago nagbago nagbabago changed changing|trend in|trends in|"
              "changes in|takbo ng|pagtaas at pagbaba"),
    "who": "who sino sinu-sino|who's|sino-sino|kung sino|kung sinu-sino|kung sino-sino",
    "onsite": ("onsite on-site|nasa opisina|nasa tanggapan|nasa office|pumasok sa office|pumasok sa opisina|"
               "pumasok sa tanggapan|pumasok sa ating opisina|pumasok sa aming opisina|"
               "pumasok sa ating tanggapan|pumasok sa aming tanggapan|nasa ating opisina|"
               "nasa aming opisina|nasa ating tanggapan|"
               "nasa aming tanggapan|on site|in the office|at the office|in our office|at our office|"
               "reporting to the office|reporting onsite|at the workplace|in office"),
    "remote": ("wfh remote remotely naka-wfh|naka-work from home|from home|work from home|sa bahay|mula sa bahay|mula sa kanilang bahay|"
               "nasa bahay|sa kanilang bahay|sa sariling bahay|sa bahay nila"),
    "working": "working works nagtatrabaho naka|on duty",
    "wellness": "wellness pahinga",
    "hours": "time hours oras|number of hours|hours of|time for|oras para sa",
    "balance": "balance",
    "available": "available availability free bakante bakanteng maluwag vacant",
    "break": "break",
    "request": "request apply book humiling hihiling mag-request magrequest mag-apply|mag request|mag apply|apply for",
    "room": "room rooms silid silid-pulungan|conference room|conference rooms|silid pulungan",
    "reserved": ("bookings booking booked reserved reservations reservation inireserba pinareserba "
                 "na-book reserbasyon ini-book ni-reserve ipinareserba|did i reserve|did i book|have i booked|have i reserved|i booked|i reserved"),
    # "Noon" means "previously" here only alongside an explicit Filipino
    # request history phrase. Never interpret an English delivery time as past.
    "my_food_requests": "|kahilingan ko sa pagkain|kahilingan kong pagkain",
    "past": "noon dati",
    "food": "meal meals food pagkain",
    "food_request": "|kahilingan sa pagkain|kahilingan para sa pagkain",
    "order": ("order maghanda ipapahanda magpahanda magpapahanda mag-order magoorder mag-oorder|"
              "mag order|place an order|place the order"),
    "place": "place",
    "history": ("orders requests hiniling status history kasaysayan submitted previous past nakaraan nakaraang|"
                "status of|history of|i placed|i submitted|i have filed|i filed|i requested|na-order ko|na order ko"),
    "trip": "travel trip biyahe paglalakbay",
    "expense": ("expenses expense costs gastos gastusin ginastos nagastos|magkano ang ginastos|"
                "magkano ang gastos|magkano ang nagastos|magkano ang gastusin"),
    "claim": "claims claim reimbursement reimbursements kahilingan",
    "supply": "supplies supply stationery kagamitan gamit",
    "obtain": "requisition makakakuha humingi pahingi get obtain kunin|catalog of|catalogue of",
}


# Keep singular and plural clauses together. Only consume "that" or "which"
# here when a complete review phrase follows.
_WORDS["review"] += "".join(
    f"|{prefix}{verb} my {noun}"
    for prefix in ("", "that ", "which ")
    for verb in ("need", "needs", "require", "requires", "requiring")
    for noun in ("attention", "review", "action")
)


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
    "documents_today": [("docs review today", "mine")],
    "documents_tomorrow": [("docs review tomorrow", "mine")],
    "documents_week": [("docs review week", "mine")],
    "work": [("tasks", "mine review left"), ("tasks mine today", "review left"), ("work left", "mine"),
             ("tasks left", "today review"), ("things review", "mine left")],
    "work_arrangement": [("work schedule", "mine week")],
    "work_arrangement_file": [("work schedule file", "new mine page here"), ("work schedule edit", "mine")],
    "calendar": [("calendar", "mine today meeting page"), ("meeting mine", "today schedule"),
                 ("meeting today", "schedule group"), ("schedule mine today", "")],
    "my_profile": [("profile photo", "mine new"), ("profile mine", "page"), ("photo edit", "profile mine new")],
    "advisories": [("notice", "office new group"), ("notice new today", "office group"),
                   ("news new office", "group")],
    "activities": [("activity scores", "group report office")],
    "teams": [("unit scores", "group report office")],
    "participation": [("survey response", "people report group"),
                      ("people who survey response", "group")],
    "trends": [("trend scores", "report group office activity")],
    "work_arrangement_day": [
        ("onsite who", "working people office today group"), ("onsite people", "working office today group"),
        ("who working office", "people today group"), ("people office today", "group"),
        ("remote who", "working people today group"), ("remote people", "working today group"),
    ],
    "wellness": [("wellness hours", "available balance left mine break"),
                 ("wellness hours left", "mine break today available balance"),
                 ("wellness balance", "mine left available break today")],
    "wellness_apply": [("wellness request", "break mine hours file page"),
                       ("wellness file", "break mine claim hours page"),
                       ("wellness claim hours", "mine page")],
    "rooms": [("room available", "meeting today group")],
    "rooms_mine": [("room reserved", "meeting mine history")],
    "rooms_meals_mine": [("food order", "meeting new place page"), ("food order meeting", "group new place"),
                         ("food request meeting", "group new page"),
                         ("food request new", "page"), ("food_request new", "page meeting")],
    "meals_mine": [("food history", "track request mine order meeting"), ("food request mine", "track"),
                   ("my_food_requests", "history past track"), ("food mine history claim", ""),
                   ("food_request history", "mine track"), ("food_request mine past", "")],
    "travel_mine": [("trip claim", "expense mine history"), ("trip expense", "mine history")],
    "supplies": [("supply", "office obtain request mine page"), ("supply order", "office mine"),
                 ("supply obtain office", "group"), ("supply office group", ""),
                 ("supply claim office", "mine page"), ("supply request office", "group file new page"),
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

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
         "that i need to|that i have to|saan makikita|saan mahahanap|where can we|where can i find|can we|could we|"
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
    "claim": "claims claim reimbursement reimbursements",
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


# Conversational phrases still have to parse completely. Keep people, actions,
# dates and qualifiers out of the grammatical glue. In particular, do not
# discard unknown proper names, negation, or arbitrary "and/or" clauses.
_CONVERSATION = {
    "": ("yung nung itong nitong ay nga lang ulit lamang muna din rin nang pang"
         " maaari maaaring maari am were in of by kung with them"
         "|i've|could i|there's|i'd|i'm|where's|let me|i would like to"
         "|pa rin|nga po|i need the|i need a|puwede ko bang|pwede ko bang|ano yung|paki naman"
         "|gusto ko sanang|gusto kong malaman"
         "|ko sanang makita|the rest of|na ba ang|at kailan|kung anong|kung ano|po bang|please help me"
         "|ano kaya|anu-anong|isang|saang|ang mga ito"),
    "view": ("tingin pasilip titingnan pakisilip pakipatingin pa-check pa-view pakibuksan paki-view ipasilip pahanap pakiview balikan"
             "|can i look at|can i have|let me look at|let me view"
             "|i'd like to see|could i see|i want to check"
             "|i need to find|saan makikita ang|saan ko puwedeng makita"
             "|pakita nga|paki-open|paki open|pa check|patingin po|patingin sana|direct me to|take me|show me where|pa open"),
    "group": "atin grupo naming amin nating shared pinagsasaluhan pinagsasaluhang pinaghahatian"
             "|sa atin|sa amin|from our",
    "mine": "sarili|on my end|from me|anong araw ako|sa pangalan ko|akin na|sa akin|ko bang|para sa sarili ko",
    "here": "dito nakalagay",
    "calendar": "|office agenda|schedule of events|events calendar",
    "activity": "ganap kaganapan lakad aktibidades programa|mga gawain sa tanggapan|mga gawain ng tanggapan"
                "|gawain ng opisina|mga gawain sa opisina",
    "notice": "pahayag paskil paalala anunsyong patalastas|office news",
    "new": "lately recently posted huling inilabas pinakahuli bagong-bago nakapaskil pinakabago"
           "|bagong labas|kaka-post|na-post|ipinaskil|put out",
    "profile": "|staff profile|employee profile|personal profile|aking talaan ng kawani|aking talaan|talaan ng kawani"
               "|talaan ng mga kawani|personal na profile",
    "photo": "avatar|display picture|photo ang gamit|larawan ang gamit|picture i'm using|photo i'm using",
    "tasks": "nakatoka nakaatang|task list|shared task list|shared projects|shared tasks|shared task|team tasks"
             "|shared assignments|open shared tasks|assigned tasks|open team tasks|gawain ng grupo"
             "|gawain ng team|gawaing nakatalaga|mga nakatoka|mga nakatalagang gawain",
    "left": "incomplete|have open|hindi ko tapos|di ko tapos"
            "|hindi pa natatapos|hindi ko pa natatapos|di pa natatapos|di ko pa natatapos|yet to finish",
    "docs": "kasulatan kasulatang|document's|some papers|incoming and outgoing documents|document steps|document step",
    "track": "registry logbook log masundan ma-track nakatala nakatalang galaw nakalista rehistro usad naka-log masubaybayan"
             "|whereabouts of|record book|checking status|follow-up|we track|follow|progress",
    "review": "reviews actions repasuhin i-action aksyon aksiyon aaksyunan masuri maasikaso tugunan aksyong naghihintay"
              " aksiyong actionable|deal with|up for|attention needed|needs a response|need a response|response from me|due for my review"
              "|for me to act|take action|take action on|that i must|to work on|i must"
              "|waiting for my|requiring action|need action|needs action|to act on"
              "|for action|for my attention|na susuriin|are due for review|naghihintay ng pagsusuri|pagsusuri ko"
              "|kailangan nang|nangangailangan ng aksyon",
    # Expressing a need is neutral for page navigation. It can describe
    # a deadline only when combined with a claim, filing verb and period.
    "obligation": "|i need to",
    # Consume a whole relative period. Never ignore a stray "end" or
    # interpret "by the end of Friday" as a request for today.
    "today": "|end of today|for the day|bago matapos ang araw",
    "tomorrow": "|end of tomorrow",
    # Distinguish actions due for review from records that are themselves
    # due. Keep bare "are due" out of the dated action shortcuts.
    "record_due": "|are due|is due",
    "due": "due deadline deadlines takda|has to be in|have to be in|needs to be filed|to turn in|come due"
           "|are due for|is due for"
           "|need to be filed|due date|due dates|last day|must be filed|must be submitted|to be submitted|takdang araw|huling araw",
    "next_week": "|next week|next week's|susunod na linggo|sa susunod na linggo|sa darating na linggo|darating na linggo",
    "days": "days|anong araw|work days|working days|mga araw|araw ng pasok|office and remote days",
    "week": "|this current week|the current week|linggong ito|ngayong linggong ito|end of this week|loob ng linggong ito",
    "work": "pasok|for work",
    "schedule": "sched setup set-up|proposed hours|proposed schedule|set up|ayos ng pasok|working arrangement|work scheduling",
    "file": "magfa-file magpa-file i-file maipasa maisumite ifile isend ihabol"
            "|send in|turn in|put in|file for|mag file ng|i file|i-submit ang|mag-file ng",
    # A contrast between locations only belongs to one's own weekly
    # schedule. Keep "or" out of general grammar and out of today's roster.
    "location_choice": "|am i on site|am i onsite",
    "remote_choice": "|or working from home|or wfh|or remote",
    "onsite": "naka-onsite nakapasok papasok pumapasok|naka onsite|on location"
              "|working in person|working in office|reporting in person|in person|reporting for work",
    "working": "magtrabaho magtatrabaho nagwowork nagwo-work|scheduled to be|will be|at work",
    "remote": "|work-from-home|naka work from home|naka wfh|working remotely|work from home list|wfh list",
    "who": "anyone sinong sinu-sinong sino-sinong|sino ang mga|sino sa",
    "people": "personnel officemates kasamahan kawaning|staff member|staff list|team members|mga kasama|on the roster|on the list",
    "wellness": "pahingang pangkalusugan kalusugan|wellness leave"
                "|wellness credits",
    "hours": "hour hrs",
    "available": "avail magamit gamitin magagamit malaya i-reserve|puwedeng magpulong|puwedeng gamitin|to use|i-book|free to book|puwede pang gamitin"
                 "|puwede pang i-book|open for|can use|can book|can reserve",
    "balance": "balanse natira tira matitira unused|pa ang natitira",
    "request": "mag-aapply makakahiling magre-request pa-request magrerequest"
               " mag-aplay mag-a-apply magbook mag-book|put in for|put in a request|make a request"
               "|create a request|submit a request|file a request|make a new request|requesting|send my request",
    "room": "kwarto kuwarto|meeting space|conference hall",
    "reserved": "naipareserba nakalaan nakareserba nireserba naireserba naka-book pina-book"
                " binook reserbasyong naireserbang na-booking ipinagpareserba|in my name|have reserved|have booked|i've booked|i've reserved",
    "order": "umorder",
    "food": "snacks snack lunch refreshments catering meryenda merienda pagkaing",
    "history": ("earlier existing na-submit na-request ipinasa finile inihain hiling filings"
                " naisumite naifile nakalipas ni-file|i've filed|i've claimed back|i placed before|i've made before|i've made|made before|i made"
                "|i've requested|in the past|past orders|ni-request|ni request|na file|na-file"),
    "trip": "byahe trips travels pagbiyahe biyaheng",
    "application": "kahilingan bayad maibalik refund pagsasauli mabayaran"
                   "|pagbabalik ng bayad|pagbabalik ng gastos|pagbabayad ng gastos",
    "claim": "reimburse",
    "supply": "panulat ballpen|papel at panulat|ballpen at papel|office materials",
    "obtain": "makahihingi makakahingi hihingi makakuha kumuha kukuha",
    "survey": "|survey form|survey forms",
    "unit": "|kada team|kada pangkat|ayon sa pangkat|ayon sa team|by department|per department"
            "|bawat grupo|by group|individual teams|per group|across teams|broken down by team|team by team",
    "compare": "compare paghambingin|split into",
    "scores": "markang rated rate evaluated grado iskor|markang nakuha|score received|ratings received"
              "|nakuhang marka|ayon sa marka|naging marka|ibinigay na marka|evaluation forms|marks|gaano kataas|nang suriin",
    "office": "|mula sa tanggapan|mula sa opisina",
    "response": "nakasagot respondents participated lumahok"
                "|turned in|bilang ng sumagot",
    "count": "bilang count total karami|number of",
    "trend": ("improving tumataas bumababa ipinagbago pataas pababa pag-unlad"
              "|over time|through time|month to month|from month to month|over the months"
              "|over the years|from year to year|over the past months|sa paglipas ng panahon"
              "|habang tumatagal|bawat buwan|buwan-buwan|mula noon hanggang ngayon"
              "|been going|up or down|going up or down|gone up or down|tumaas ba o bumaba"
              "|pataas ba o pababa|nitong mga nakaraang buwan|gaano kalaki ang ipinagbago"
              "|past few months|through the years|historical trend"),
}


def _vocabulary():
    words = {}
    for label, text in (*_WORDS.items(), *_CONVERSATION.items()):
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
    "document_register": [("docs track", "mine page office history"),
                          ("docs track group", "page office history")],
    "documents": [("docs review", "mine")],
    "documents_today": [("docs review today", "mine due"), ("docs mine due today", "")],
    "documents_tomorrow": [("docs review tomorrow", "mine due"), ("docs mine due tomorrow", "")],
    "documents_week": [("docs review week", "mine schedule due"), ("docs mine due week", "")],
    "work": [("tasks", "mine review left group unit"), ("tasks mine today", "review left group unit"),
             ("work left", "mine"),
             ("tasks left", "today review"), ("things review", "mine left")],
    "work_arrangement": [("work schedule", "mine week new days office"), ("schedule mine week", "days"),
                         ("remote week mine", "days working work"), ("remote week working", "mine days office"),
                         ("remote week mine onsite", "working days office"),
                         ("days mine week", "work onsite remote office working"),
                         ("location_choice remote_choice week", "")],
    "work_arrangement_file": [("work schedule file", "new mine page here office"), ("work schedule edit", "mine")],
    "calendar": [("calendar", "mine today meeting page group office activity schedule"),
                 ("office schedule today", "group"),
                 ("activity today", "office group meeting mine schedule"), ("meeting mine", "today schedule"),
                 ("meeting today", "schedule group"), ("schedule mine today", "")],
    "my_profile": [("profile photo", "mine new here"), ("profile mine", "page here"),
                   ("photo edit", "profile mine new"), ("photo mine", "here new")],
    "advisories": [("notice", "office new group page"), ("notice new today", "office group"),
                   ("news new office", "group")],
    "activities": [("activity scores", "group report office"), ("activity scores office obtain", "group")],
    "teams": [("unit scores", "group report office survey compare")],
    "participation": [("survey response", "people report group count office who")],
    "trends": [("trend scores", "report group office activity survey"),
               ("trend survey scores group", "mine")],
    "work_arrangement_day": [
        ("onsite who", "working people office today group work"), ("onsite people", "working office today group"),
        ("who working office", "people today group"), ("people office today", "group"),
        ("remote who", "working people today group work"), ("remote people", "working today group"),
        ("remote today", "working group"), ("onsite today", "working group"),
    ],
    "wellness": [("wellness hours", "available balance left mine break"),
                 ("wellness hours left", "mine break today available balance"),
                 ("wellness balance", "mine left available break today")],
    "wellness_apply": [("wellness request", "break mine hours file page here"),
                       ("wellness break page", "mine"),
                       ("wellness file", "break mine claim application hours page"),
                       ("wellness claim hours", "mine page"), ("wellness application hours", "mine page")],
    "rooms": [("room available", "meeting today group office")],
    "rooms_mine": [("room reserved", "meeting mine history office")],
    "rooms_meals_mine": [("food order", "meeting new place page file"), ("food order meeting", "group new place file"),
                         ("food request meeting", "group new page mine file order"),
                         ("food request new", "page"), ("food_request new", "page meeting")],
    "meals_mine": [("food history", "track request mine order meeting past"), ("food request mine", "track past"),
                   ("my_food_requests", "history past track"), ("food mine history claim", ""),
                   ("food mine history application", ""),
                   ("food_request history", "mine track past"), ("food_request mine past", "")],
    "travel_mine": [("trip claim", "expense mine history application page work"), ("trip expense", "mine history"),
                    ("trip application", "expense mine history")],
    "supplies": [("supply", "office obtain request mine page"), ("supply order", "office mine"),
                 ("supply obtain office", "group"), ("supply office group", ""),
                 ("supply claim office", "mine page"), ("supply application office", "mine page"),
                 ("supply request office", "group file new page mine review"),
                 ("supply request file", "office mine page new"), ("supply request new", "office mine page")],
}

RULES = {key: [(required.split(), optional.split()) for required, optional in rules]
         for key, rules in _RULES.items()}


def concepts(query, *, deadline=False):
    """Mirror intentConcepts in search.js. Unknown words stop the entire match."""
    if not query or len(query) > 120:
        return set()
    # Allow a single clause comma after a word. Names, dates and codes
    # still have to parse, and record lookups receive the untouched text.
    words = query.replace("’", "'").removesuffix("?").replace(", ", " ").split()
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
        if label == "obligation" and not deadline:
            label = ""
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

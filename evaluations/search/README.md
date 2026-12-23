# Office Connect search accuracy

This benchmark asks whether a staff viewer can find a specific destination.
The target for each of the [112 examples](cases.csv) was chosen before the
first run on `f56043a6` (#940). Each of eight work areas has 14 cases.
Some phrases exercise known aliases, and others use natural wording, typos,
names, claim numbers or deadlines. The set is deliberately curated and does
not estimate the success rate of staff searches.

## Independent comparison

Three independent AI writers each supplied 100 new searches for
[PR #990](https://github.com/jongsky25/css-is/pull/990). They received
the tasks and expected destinations without the matcher, previous test
phrases or results. The inputs, fixtures and answer keys were frozen
before scoring. Normalized wording was unique against 2,177 earlier cases.
Each writer covered the same 25 tasks in English, Filipino and Taglish,
then 25 spelling, directory, filing, registry and deadline searches.
The sample does not represent staff usage frequencies.

We compared the original PR at `c115d68b` with `1230d241` using
the same 300 searches and isolated data. During the initial browser
batch an existing navigation test caught a conflict between personal
meal history and ordering. Both candidate runs restarted with that
correction before inspecting fresh scores or phrases.

| Interface | Before first | After first | Gained | Lost | Below first | Missing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mobile | 79 | 196 | 118 | 1 | 5 | 99 |
| Desktop | 79 | 196 | 118 | 1 | 5 | 99 |
| Full results | 81 | 198 | 118 | 1 | 3 | 99 |

The goal is 294/300 first choices per interface. Mobile first choices
were 35/75 in English, 44/75 in Filipino and 60/75 in Taglish.
Standalone registry or filing references scored 3/3. References
in requests scored 14/18. Claim deadlines scored 13/18.
In 49 missed navigation searches, a longest-phrase scan found one
word outside the vocabulary. A qualifier may be significant, so dropping
all unknown words would risk misrouting searches.

A separate retest of the original independent cases improved from
102/300 on mobile and desktop and 104/300 on Full results to 293/300
on each interface. Those examples guided development. Do not combine
them with the new sample.

The fresh comparison exposed a regression in supplies navigation.
Follow-up `a895f0bb` limits the filing-obligation interpretation of
“I need to” to deadline filters. All 24 cases containing that phrase
across the historical and both independent sets were replayed.
Each interface scored 23/24 and recovered the supplies link. A request
using “by the end of today” still missed. These results are separate
from the original measurement. The downloadable evaluation kit retains
the synthetic queries, ranks, runners, digests and replay instructions.

## Retest of 49 navigation misses

Before testing, we selected the 49 original mobile
misses with one unrecognized word from the latest 300. All 49 ranked
first on every interface in the complete retest at `91c05872`. Both
sets had informed development. These are regression measurements.

| Sample and interface | Original at `1230d241` | Complete retest | Including targeted replays |
| --- | ---: | ---: | ---: |
| Latest mobile | 196 | 293 | 295 |
| Latest desktop | 196 | 293 | 295 |
| Latest Full results | 198 | 293 | 295 |
| Older set on each interface | 293 | 293 | 293 |

Counts are first links out of 300. The retest includes the earlier
supplies fix. No previously returned destination dropped in rank.
Two title checks at `44bd4bd9` preserved both first choices. A later
attempt to handle “due for my review” also matched an ambiguous record
deadline. The existing boundary test caught this. The narrower rule
at `04e721a2` passed that test and a replay of the 49 targets plus
two more requests for document reviews and travel filing deadlines.
All 51 ranked first on each interface. The last column substitutes
only the replayed rows and keeps the other complete retest ranks.

On each interface three spelling suggestions still ranked below first
and two intended links were absent on the latest set. Use new wording
for the next independent test of the 294/300 goal.

## Round 12 with 300 new queries

The intended link came first in **250/300 mobile searches (83.3%)**
and **251/300 Full results searches (83.7%)**. Both missed the 98%
goal of 294 first choices. Version 13.16 at `b15ce301` ranked 202 and 203
first on these same queries. Neither interface lost a previously found
destination. These numbers measure link placement on synthetic data.

| First test | Count | Mobile first | Full results first |
| --- | ---: | ---: | ---: |
| English | 75 | 58 | 59 |
| Filipino | 75 | 52 | 52 |
| Taglish | 75 | 65 | 65 |
| Typos, names, travel, document numbers and deadlines | 75 | 75 | 75 |

The first implementation in `58d0124c` preceded the frozen phrases and
targets in `02477c6d`. [Batch A](round12a.csv), [batch B](round12b.csv)
and [batch C](round12c.csv) use separate accounts for the rate limit.
A separate script paired three variants of 25 tasks in each language
with randomized openings, using the first eight digits of the baseline
commit as the seed. It checked uniqueness against all 1,577 older cases
after removing punctuation, spaces and case distinctions. The same
developer wrote the synthetic task bank and the matcher. This was
a held-out sample, without independent staff authors. Some combinations
sound less natural than others. Staff usage frequencies were unavailable.

Every batch includes five typos, five people, four travel lookups, five
document numbers and six personal deadline queries. The expected dated
steps URLs were new to this release. In the isolated baseline runner the
test inventory admitted those URLs as targets so a missing shortcut could
be counted. The 13.16 matcher and result list stayed unchanged.
A question about vacant rooms ranked behind Ask on mobile and first
in Full results. Both interfaces missed the same 49 other destinations.

The scores in `732a23a8` predate the follow-up in `36730bc7`, which handles
more requests about forms, schedules, reservations and report wording.
Both interfaces scored 298/300 on the familiar set. A desktop Chromium
retest at 1366 × 900 using Control+K matched every mobile first link and
target rank. Regression tests require those gains to hold. Two
Filipino requests have ambiguous targets. An assessment of work can mean
an individual's performance or a report about activities. Office needs
can cover more than supplies. Both remain ordinary searches and count
against the score. Access probes are separate from these 300 cases.

The tests also require all 1,577 older requests to rank first. The
[original round 11 file](round11a.csv) preserves the unfiltered destination
for “what paperwork needs my review today?”. Current scoring requires
`/documents/actions?deadline=today`. Its paired Filipino and Taglish phrases
contain no date and keep the original link. The original design check
still compares the historic triples, while the navigation tests verify
the new filtered result. The two earlier round 2 requests keep their
original register and work arrangement targets.

## Two comparisons on 200 new queries each

The intended link ranked first for **189/200** and **187/200** on the
first attempts. Both missed the goal of 196/200 (98%). Mobile and Full
results agreed on every first-run rank. Both comparisons use the same
13.14 baseline (`ca35dbb1`). The two sets have different wording, so the
difference between their scores cannot tell us whether a change helped.

| Set | 13.14 | First test | Required on retest |
| --- | ---: | ---: | ---: |
| Round 10 [A](round10a.csv) and [B](round10b.csv) | 137/200 | 189/200 (94.5%) | 200/200 |
| Round 11 [A](round11a.csv) and [B](round11b.csv) | 138/200 | 187/200 (93.5%) | 199/200 or better |

Each set has 50 tasks phrased three ways, plus 10 typos, 10 names,
8 travel claims, 10 incoming or outgoing registry numbers and 12 deadline
queries. Each language column below reports first choices out of 50.
The remaining 50 cases all ranked first on both first tests.

| First test | English | Filipino | Taglish |
| --- | ---: | ---: | ---: |
| Round 10 | 44 | 46 | 49 |
| Round 11 | 44 | 46 | 47 |

The same developer wrote the synthetic cases and the rules. Each set was
fixed before running it against either version. These tests measure link
placement. They cannot establish the success rate of staff searches.

- Round 10 followed the fixes in `a0117466` for the three misses in
  [round 9](round9.csv). The queries and targets were fixed in `86106c40`.
  The eleven misses included review clauses, profile photos and reports.
- Round 11 followed the changes through `68f6eaad`. The queries and targets
  were fixed in `c653fbb0`. Thirteen misses included filing a schedule,
  tracking documents and questions about food requests.
- The follow-up in `c3d41e82` keeps the original targets and first-run
  scores. “What paperwork needs my review today?” still counts as a miss.
  The expected page lists all next steps. Opening it would lose the date.
  For explicit deadlines, search for “documents due today”.

Each batch also checks four restricted requests. A [separate test](../../tests/test_search_boundaries.py)
checks 12 ambiguous or unsupported queries and a restricted document by
number and title. These probes cannot add points to the accuracy score.
The next evaluation should use independently written tasks and check
which categories most often return no results in aggregate UX Insights.

## Seventh through ninth comparisons with fresh phrases

On the final [100 new phrases](round9.csv), the intended destination
ranked first **97/100 on both interfaces**, meeting the 95/100 target.
The [previous ten misses](round6.csv), including the surname-first staff
lookup, now all rank first. The original round six scores remain intact.

Each row compares the same 100 phrases on the baseline and on the first
implementation tested with that set. Only the ninth set was new to the
final implementation. Keep the earlier scores separate from retests.

| First test | Mobile search | Full results |
| --- | ---: | ---: |
| [Round 7](round7.csv) | 76 → 90 | 77 → 90 |
| [Round 8](round8.csv) | 64 → 93 | 65 → 93 |
| [Round 9](round9.csv) | 62 → 97 | 63 → 97 |

The first two sets fell short. The seventh exposed problems with phrasing
around the office register, open work and ordering meals. The eighth
highlighted shared meetings, survey participation and questions about
travel expenses. After the follow-ups, **all 300 queries across rounds
six through eight** rank first on both interfaces. The regression tests
require that result and preserve the original ranks in each CSV.

The final set scored 29/30 in English, 28/30 in Filipino and 30/30 in
Taglish. All four spelling cases, four names and two claim lookups ranked
first. Three intended links were missing on both interfaces.

- “gaano pa karaming oras ng pahinga ang natitira sa akin?” for `/wellness`
- “are there any papers that need my attention?” for `/documents/actions`
- “tingnan kung sino ang pumasok sa ating opisina” for `/work-arrangement/day`

### Method for rounds seven through nine

| Round | Search implementation | Phrases and targets frozen before scoring |
| --- | --- | --- |
| 7 | `0d19390c` | `45622d27` |
| 8 | `f3641584` | `f51bb6e4` |
| 9 | `b46337a6` | `6d043e10` |

The baseline was `06aba4ac` with the matching test harness and synthetic
fixtures copied into an isolated checkout. Each set covered the same 30
tasks in the three languages plus ten spelling and record lookups.
All 1,177 phrases are distinct after case, punctuation, space and
underscore normalization. Tasks and destinations can recur.

Tests used seed 311, a synthetic staff viewer and SQLite. Mobile counted
selectable results including Ask in touch-enabled Chromium after lookup.
Full results counted the first page including spelling suggestions.
No AI answer was requested. Both interfaces passed the four access
probes. The same author knew the rules and wrote the cases. These scores
measure link placement on curated phrases. Live staff success and task
completion remain unmeasured.

## Sixth comparison with fresh phrases

On [100 previously unused queries](round6.csv), the intended destination
ranked first **90 times on each interface**, meeting the 90/100 target.
On the same queries the production code ranked 70 first. Twenty missing
links moved to first and no link lost rank. The expected destination
appeared in the top three 91 times, up from 71.

| New queries | First on mobile | First on Full results |
| --- | ---: | ---: |
| English | 27/30 | 27/30 |
| Filipino | 28/30 | 28/30 |
| Taglish | 26/30 | 26/30 |
| Typos | 4/4 | 4/4 |
| Names | 3/4 | 3/4 |
| Claim title and reference | 2/2 | 2/2 |

Nine destinations remained missing on both interfaces. Two each involved
Office, Attendance and Documents. Reports, Expenses and Work accounted
for one each. For “Delos Reyes Celine”, the staff profile remained second
behind CSS ratings. Keep those ten cases for the next development cycle.

The [round five queries](round5.csv) informed this follow-up. All 16
remaining cases now rank first, including “calendarrs”, which previously
led to a help tour. The complete fourth and fifth sets are regression
checks. The original measurements are preserved in their CSVs.

### Method for rounds five and six

Both comparisons used the deployed 13.10 code at `73403bc1` as the
baseline, with only the evaluation harness and cases added in a separate
checkout. The sixth matcher commit was `c610f925`. The 100 new queries,
destinations and synthetic fixtures were frozen in `8aa2d448` before
scoring. No search rules changed after that point. The sets share 30 tasks
across three languages and include ten typo and record lookups. All 877
queries across the ten sets are distinct after normalization.

Each run used isolated SQLite data and seed 311. Mobile counted selectable
links, including Ask, in touch-enabled Chromium after lookup. Full results
counted the first server page and spelling suggestions. Both interfaces
passed the four access probes. No AI answer was requested. The author
knew the matcher. These synthetic measurements describe first-link
placement and do not estimate live staff success. Compare the two versions
on each set, since rounds five and six use different phrases.

## Fifth comparison with fresh phrases

The first change put all 18 [fourth-round misses](round4.csv) first
on both mobile and Full results. That brings the earlier 100 to 100/100.
Those cases guided the implementation. Their original scores are preserved.

On the [100 new queries](round5.csv), each interface improved from 68 to
84 first choices. Sixteen missing links moved to first and no query lost
rank. Of the remaining 16, 15 were missing and one was second. The help
tour outranked the actual calendar for “calendarrs”. The target was 90.

| Group | First on each interface |
| --- | ---: |
| English | 26/30 |
| Filipino | 25/30 |
| Taglish | 24/30 |
| Typos | 3/4 |
| Names | 4/4 |
| Claim title and reference | 2/2 |

The matcher was committed in `67a55ab5`. Commit `c1732c63` fixed the
phrases, destinations and fixtures before scoring. Commit `a6b58d0c`
preserves the results before further changes. Every query was distinct
from the preceding 677 after punctuation, whitespace and case normalization.

## Fourth comparison with fresh phrases

All **14 previous misses** now rank first on mobile and Full results.
The 100 [third-round examples](round3.csv) went from 86 to 100 first
choices. Those queries informed this change, so use them as regression
evidence. Their original ranks remain in the file.

For the [100 new examples](round4.csv), first choices increased from
**66 to 82** on both interfaces. This fell three short of the goal of
85. All 16 improvements went from missing to first. No query lost rank,
and all four permission probes passed on each interface in both versions.

| Group | First after on each interface |
| --- | ---: |
| English | 22/30 |
| Filipino | 23/30 |
| Taglish | 28/30 |
| Typos | 3/4 |
| Names | 4/4 |
| Claim title and reference | 2/2 |

The everyday requests scored 73/90 (81.1%). Both interfaces missed the
same 18 links. Five were for attendance, three each for work, documents
and reports, and two each for bookings and office. Mobile offered Ask
first on 17 of these. Examples worth investigating include “can you list
my open assignments?” and “paano ako magsusumite ng iskedyul ng trabaho?”.
The remaining spelling miss was “welnesss”.

### Fourth comparison method

- The baseline used `a64cec5e`. The [matcher](../../search_intents.py)
  changed in `b38d12f7` before the new queries were written. Commit
  `d6a6af89` froze the phrases, fixtures and destinations before scoring.
  Only evaluation files were added to the isolated baseline checkout.
  The same harness and seed 311 ran on both versions. Commit `2a739b91`
  records the observed ranks. No search changes followed scoring.
- The phrases differ from the earlier 577 after normalization. The three
  language groups cover the same 30 tasks. The author knew the application
  and its rules. These synthetic queries measure first-link placement,
  without an independent staff panel or real usage weights. Compare
  versions on the same set. The previous 86 and current 82 came from
  different questions.
- The [scoring rules](#what-runs) include the first server page and
  suggestions, plus every selectable mobile option after lookup.
  [Navigation tests](../../tests/test_search_page_intent.py) also cover
  quick selection and unsupported dates, references and combined tasks.

## Third comparison with new wording

[Shared search concepts](../../docs/TYPO_TOLERANT_SEARCH.md#combining-actions-and-subjects)
put the expected link first for **86 of 100 new phrases** on both interfaces.
This clears the goal of 85 on this sample. The two interfaces missed the
same 14 links. No link lost rank. No access probe failed.

| Interface | First before | First after | Top three before | Top three after | Missing before | Missing after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mobile Search | 22 | 86 | 25 | 86 | 75 | 14 |
| Full results | 25 | 86 | 25 | 86 | 75 | 14 |

| Group | First after on each interface |
| --- | ---: |
| English | 23/30 |
| Filipino | 26/30 |
| Taglish | 27/30 |
| Typos | 4/4 |
| Names | 4/4 |
| Claim title and reference | 2/2 |

The 90 natural-language queries alone scored 76/90 (84.4%). Attendance
and reports each account for three misses. Work, documents and office each
account for two. Bookings and expenses each account for one. Examples
include “how many answered our survey?” and “check the trends in ratings”.
Mobile offered Ask first on all 14 misses.

### Method and limits of round three

- Search was committed in `6d80bcdf` before the [new queries](round3.csv)
  were written. Commit `dc31805a` fixed the queries, intended URLs and
  synthetic fixtures before either run. The queries are distinct from
  the 477 earlier examples after case, punctuation and spacing normalization.
  They were authored with knowledge of the matcher. They cover familiar
  tasks and do not constitute an independent staff study.
- The same harness and score definition ran against `1823dfd0` and
  `6d80bcdf` with seed 311. Only test and evaluation files were copied
  to the isolated baseline checkout. Commit `2d92a2e7` replaces the zero
  placeholders with observed ranks. Search was unchanged by scoring.
  See [what runs](#what-runs) for the access probes, scope and limitations.
- The 100 [round two queries](round2.csv) informed the design. They improved
  from 30 to 98 first choices on mobile and 32 to 98 on Full results.
  “work arrangement ko this week” keeps its time qualifier and misses
  the schedule. The spelling suggestion for “documetns” still puts the
  document register third. These are regression results. The previous
  377 examples remained first on both interfaces.

## Second independent comparison

The [100 new queries](round2.csv) fell short of the target of 85 first
choices on each interface. Each gained nine first choices and lost no
ranks. All four access probes passed on each interface in both versions.

| Interface | First before | First after | Top three after | Missing after |
| --- | ---: | ---: | ---: | ---: |
| Mobile Search | 21 | 30 | 33 | 67 |
| Full results | 23 | 32 | 33 | 67 |

| Group | Queries | Mobile first after | Full first after |
| --- | ---: | ---: | ---: |
| English | 30 | 6 | 7 |
| Filipino | 30 | 6 | 6 |
| Taglish | 30 | 9 | 10 |
| Typos | 4 | 3 | 3 |
| Names | 4 | 4 | 4 |
| Claim title and reference | 2 | 2 | 2 |

Six missing destinations appeared first on both interfaces. Two surname
searches and one misspelling moved from second to first. Both interfaces
missed the same 67 links. These included 11 reports, 10 each for documents,
office, attendance and bookings, nine work requests and seven expenses.

For 59 of those 67 searches, mobile offered Ask first. Full results had
no selectable link for 57. Changing order alone cannot recover missing
links. The two first-place differences between interfaces were meeting
room questions where mobile placed Ask above the correct link. Both
interfaces put the register third for “documetns”.

### How the comparison was run

- Commit `93a9225e` froze the phrases, expected destinations and test
  accounts before the first run and before search changes. The initial
  ranking columns were zero placeholders. The starting search code is
  `bca9b8ba`. The updated search code is `1eb0b6d3`. Commit `4525d912`
  records the ranks. No updates to search used these observed results.
- Each language covers the same 30 tasks. The remaining ten queries
  cover spelling, four new synthetic colleagues and two personal travel
  claims. Normalized phrases differ from all 377 earlier examples. The
  queries are synthetic and were written with knowledge of Office Connect.
  This is a test of unseen examples, without an independent staff panel or
  weighting by real search frequency. The 100 and 104 sets differ in
  difficulty. Compare versions using the same set.
- The isolated tests used seed 311, the same fixed date, the same viewer
  permissions and the same routes and [scoring rules](#what-runs) on both
  versions. No assistant responses or physical devices were involved.

### Earlier examples after the update

[Daily work questions](../../docs/TYPO_TOLERANT_SEARCH.md#questions-about-daily-work)
and ranking changes addressed the 21 missing destinations and four lower
ranks from the [document and expense follow-up](#document-and-expense-follow-up).
On each interface, the earlier 104 improved from 79 to 104 first choices.
All 273 other development examples stayed first. These 377 examples now
serve as regression tests. Their original CSVs and first-run ranks remain
unchanged.

## Fresh comparison against main

On the [104 fresh queries](fresh.csv), the intended link ranked first
**65 times on each candidate interface (62.5%)**, up from 17 on main
(16.3%). Each interface gained 48 first-place links and lost no ranks.
Of those gains, 42 links had been missing and six had ranked second.

| Interface | Main first | Candidate first | Candidate top three | Candidate missing |
| --- | ---: | ---: | ---: | ---: |
| Mobile Search | 17 | 65 | 68 | 35 |
| Full results | 17 | 65 | 68 | 35 |

| Group | Queries | Mobile first, main → candidate | Full first, main → candidate | Missing on both after |
| --- | ---: | ---: | ---: | ---: |
| English | 28 | 4 → 18 | 3 → 18 | 9 |
| Filipino | 28 | 0 → 15 | 0 → 15 | 13 |
| Taglish | 28 | 1 → 15 | 1 → 15 | 13 |
| Typos | 8 | 7 → 7 | 7 → 7 | 0 |
| Names | 6 | 0 → 4 | 0 → 4 | 0 |
| Claim titles and references | 6 | 6 → 6 | 6 → 6 | 0 |

### Method and limits

Commit `1be5def4` fixed the phrases and expected destinations before either
run. The same test harness from `af21c0a7` ran against main (`079ba9d4`)
and the combined search changes (`4c16cec7`). Only evaluation files were
added to the isolated main checkout. Commit `d4033076` recorded observed
ranks. No search rules or targets changed in response to these results.

The cases cover 28 tasks in three languages plus 20 spelling and record
lookups. Queries differ from the previous 273 after case, punctuation and
whitespace normalization. They were also screened against literal strings
in the existing search tests. Four additional synthetic staff accounts
include compound and shared surnames. Three additional personal travel
claims have titles containing page terms. Each run also checked four
unscored access probes. No AI answer was requested.

This is a separate test of unfamiliar phrasing, authored with knowledge of
the app. It has no independent staff panel or usage weighting. It measures
the rank of a destination, not task completion. The 273 earlier examples
helped shape the matcher and are unsuitable for estimating live success.
Keep this new set as a regression check after the first run.

### Where the candidate still misses

- Documents and Expenses each have seven missing links. Office has six,
  Work and Attendance have five each, Bookings three and Reports two.
  “May pending docs ba ako?” and “Where are my travel claims?” both miss.
- All three phrasings of today's agenda miss. The same happens for
  remaining wellness time. Test more question forms in both languages.
- “De Leon”, “Del Rosario Bea” and “wellnss” rank second. “Who is at the
  office today?” ranks sixth on mobile and fifth in Full results. This
  is the only difference in candidate ranks between interfaces.
- Use a new set of independently written staff tasks before making a
  broader accuracy claim. Avoid collecting raw personal searches.

## Document and expense follow-up

Commit `2efc28fa` extends [document and expense questions](../../docs/TYPO_TOLERANT_SEARCH.md#questions-about-documents-and-expenses)
after the independent comparison. The [104 examples](fresh.csv), expected
links and recorded first-run ranks are unchanged. Treat this follow-up as
a regression check on known wording.

| Destination | Missing before | Recovered in Full results |
| --- | ---: | ---: |
| Document register | 3 | 3 |
| Documents waiting for review | 4 | 4 |
| My travel claims | 3 | 3 |
| Supplies | 4 | 4 |

On the same 104 queries, Full results went from 65 to 79 first-place
links (76.0%). All 26 document and expense requests ranked first.
The other 78 ranks were unchanged. Use the original 65/104 score when
describing the first test of unfamiliar wording.

The [navigation tests](../../tests/test_search_page_intent.py) exercise
additional variants on mobile and in Full results. They check that a page
shortcut respects category and CSS scope and leaves qualified requests
such as “Where are my travel claims TF-2610-1234?” to record search.
A direct link does not indicate whether any documents are pending or
any claim has been paid.

## Independent phrase check

On `f81fd18f` (#950), the original 112 development examples all ranked first
on both interfaces. On the [104 unfamiliar examples](holdout.csv), only
**24 ranked first on each interface**. Six more ranked second on each
interface. The same 74 targets were missing from both. These are separate
sets with different difficulty. The difference is not a change over time.

| Group | Queries | Mobile first | Full results first | Found on both | Missing on both |
| --- | ---: | ---: | ---: | ---: | ---: |
| English | 28 | 6 | 7 | 8 | 20 |
| Filipino | 28 | 0 | 0 | 0 | 28 |
| Taglish | 28 | 2 | 2 | 3 | 25 |
| Typos | 7 | 6 | 5 | 6 | 1 |
| Colleague lookups | 5 | 2 | 2 | 5 | 0 |
| Claim titles and codes | 8 | 8 | 8 | 8 | 0 |
| **Total** | **104** | **24** | **24** | **30** | **74** |

### How the set was chosen

The queries and intended links were frozen in `15a1b942` before the first
run. Only the two measured rank columns were appended. Each work area has
13 cases. Seven areas have four tasks each, phrased in English, Filipino
and Taglish, plus one spelling error. The Records area covers five name
lookups and eight claim lookups. The CSV uses the existing language column
for these groups. “Mixed” means Taglish. Each input is distinct from the
112 examples after removing punctuation, whitespace and case differences.

The tasks use the existing synthetic account and known destinations. The
phrases were authored with knowledge of the app. This was a separate test
of new wording, without real staff queries, an independent human panel or
a representative sample of traffic. Treat this as a regression set after
the first run. Reserve fresh examples for the next independent evaluation.

### Findings before the four-page update

- **Find the page before adjusting its rank.** Only 11 of the 84 matched
  language examples found their target. For 19 of the 28 tasks, all three
  phrasings missed. “Tasks assigned to me”, “mga gawaing nakaatang sa akin”
  and “tasks na binigay sa akin” all missed My work.
- **Start with document actions, shared work, the calendar and supplies.**
  Each target accounted for six misses. The [page matcher](../../search_sources.py)
  recognizes complete aliases and the [keyword search](../../static/js/search.js)
  expects every term to match. Test reusable Filipino and English vocabulary
  for these pages, keeping destination permissions and literal record matching.
- **Measure missing links separately from Ask.** Of the 74 misses, mobile
  put Ask first in 49, offered no choice in 18 and put another link first
  in seven. Full results returned no link in 66 and other links in eight.
  Moving Ask down would not recover any of these targets. No model was called.
- **Preserve the record lookups.** Both surfaces found all 13. Three name
  queries ranked the CSS report above the intended directory card. “Who works
  remotely today?” ranked second only on mobile, and “wellnes” ranked second
  only in Full results. Equal totals can hide different outcomes.

## Baseline

| Query group | Cases | Mobile first | Full results first | Top three on both | Missing on both |
| --- | ---: | ---: | ---: | ---: | ---: |
| English | 70 | 67 | 69 | 69 | 1 |
| Filipino | 14 | 12 | 12 | 12 | 2 |
| Mixed English and Filipino | 23 | 14 | 14 | 14 | 9 |
| Names and claim references | 5 | 3 | 3 | 5 | 0 |
| **All** | **112** | **96** | **98** | **100** | **12** |

The largest gap is mixed phrasing. Start with direct destination requests
such as “pending docs ko” and “mag request ng supplies”. For questions like
“ilang wellness hours ko?”, a link to Wellness is a useful destination, but
the benchmark cannot judge whether the user received a correct answer.

On mobile, Ask precedes the page for “who is working from home” and “is the
conference room free?”. Both interfaces show reporting profiles before staff
profiles for two exact names. The benchmark expects a colleague profile for
these tasks. A reporting task could reasonably prefer the other result.

## Filipino and Taglish navigation comparison

Commit `85b0053e` uses the same 112 queries, target links and scoring rules
as the baseline. A gain means that a previously missing destination appears
first. No query lost rank.

| Interface | First before | First after | Top three after | Missing after |
| --- | ---: | ---: | ---: | ---: |
| Mobile search | 96 | 107 | 111 | 1 |
| Full results | 98 | 109 | 111 | 1 |

All 14 Filipino and 23 mixed-language examples found their target first.
The changes were informed by these examples. These numbers describe this
set, without estimating how well unfamiliar questions will work. The
[navigation tests](../../tests/test_search_page_intent.py) separately exercise
21 additional phrasings beyond the benchmark and guard the new direct matches.

The one remaining miss is “my to-do list”. The two names still rank reporting
profiles above colleague profiles, and two English questions still place Ask
first on mobile. Calendar and Wellness matches open their pages. A high
rank does not establish a particular meeting date or remaining balance.

## Exact name comparison

Commit `86f2fb62` adds [profile choices](../../docs/TYPO_TOLERANT_SEARCH.md#choosing-a-profile).
Compared with the Filipino and Taglish revision `c2840911`, the same two
staff links moved from second to first on both interfaces. The other 110
queries kept their ranks. The targets and the original baseline are unchanged.

| Interface | First before | First after | Top three after | Missing after |
| --- | ---: | ---: | ---: | ---: |
| Mobile search | 107 | 109 | 111 | 1 |
| Full results | 109 | 111 | 111 | 1 |

The name tasks target the directory. Staff looking for ratings can choose
the second link. The [phone test](../../tests/test_search_profiles.py)
opens both destinations for a synthetic colleague with ratings. It also
covers the labels and keyboard selection. “My to-do list” still misses
its destination and two mobile questions still put Ask first.

## To-do list comparison

Commit `9c37a31c` adds [to-do list spellings](../../docs/TYPO_TOLERANT_SEARCH.md#opening-a-page-by-name)
to My work. Compared with `7ecb602a`, “my to-do list” moved from missing
to first on both interfaces. The other 111 queries retained their ranks.
The original baseline and targets are unchanged.

| Interface | First before | First after | Top three after | Missing after |
| --- | ---: | ---: | ---: | ---: |
| Mobile search | 109 | 110 | 112 | 0 |
| Full results | 111 | 112 | 112 | 0 |

On mobile, “who is working from home” and “is the conference room free?”
still place Ask first and the target page second. These scores measure link
placement on the fixed examples. They do not measure answer accuracy.

## Roster and room questions

Commit `6f0c55da` adds [two question shortcuts](../../docs/TYPO_TOLERANT_SEARCH.md#roster-and-conference-room-questions)
and common variants. Compared with `1a4dda0d`, “who is working from home”
and “is the conference room free?” moved from second to first on mobile.
All other ranks stayed the same. The baseline and target links are unchanged.

| Interface | First before | First after | Missing after |
| --- | ---: | ---: | ---: |
| Mobile search | 110 | 112 | 0 |
| Full results | 112 | 112 | 0 |

The [navigation tests](../../tests/test_search_page_intent.py) also exercise
Ask as the second option and check that questions about tomorrow or a
particular time keep Ask first. The benchmark measures link placement on
examples used during development. Use a separate set of unseen phrases
to assess how well the shortcuts generalize.

## Four-page comparison

Commit `4ca5ce4f` recognizes [everyday page requests](../../docs/TYPO_TOLERANT_SEARCH.md#finding-everyday-pages)
for Documents waiting for you, My work, Office calendar and Supplies. For
the before column, compare against `b64583db` (#952). The 112 and 104
query files and their expected links are unchanged.

| Query set | Mobile first before → after | Full first before → after | Missing after on both |
| --- | ---: | ---: | ---: |
| Original 112 | 112 → 112 | 112 → 112 | 0 |
| Broader 104 | 24 → 48 | 24 → 48 | 50 |
| Extra 24 | 0 → 24 | 0 → 24 | 0 |

Each of the four pages gained six first-place matches in the broader set.
The new first results include seven English, eight Filipino and eight
Taglish phrases, plus one spelling suggestion for “my documetns”. The
remaining 50 misses include 12 in Reports, 10 in Attendance and nine
in Bookings. A further six targets ranked second on each interface.

The [extra 24 requests](pages.csv) cover two English, two Filipino and two
Taglish examples per page. Their queries and destinations were saved in
`5d270da8` and measured before the change in `74568c3d`. These examples
and the 104-query results informed the implementation. The comparison
measures progress on known requests. Use new examples or staff feedback
for an independent assessment.

## Eleven-page comparison

Commit `c0be9655` adds [reports, attendance and bookings](../../docs/TYPO_TOLERANT_SEARCH.md#reports-attendance-and-bookings)
to the complete phrase matcher. It also favors page titles over hints when
two pages have equal strength in Full results. The comparison uses the
observed ranks on `46a9a1db` (#954) and keeps each expected link fixed.

| Query set | Mobile first before → after | Full first before → after | Missing after on both |
| --- | ---: | ---: | ---: |
| Original 112 | 112 → 112 | 112 → 112 | 0 |
| Broader 104 | 48 → 81 | 48 → 81 | 19 |
| Everyday pages 24 | 24 → 24 | 24 → 24 | 0 |
| Additional 33 | 3 → 33 | 3 → 33 | 0 |

All 39 examples in the three areas now rank first on both interfaces.
Of these, 31 were missing on both. “My booked rooms” moved from second
to first on both. “Who works remotely today?” moved up on mobile and
“wellnes” moved up in Full results. No target lost rank.

Four targets still rank second on both interfaces, one document search
and three colleague lookups. The 19 missing targets include five document
register searches, five travel claims, three work arrangement searches
and six profile or advisory searches.

The [additional examples](services.csv) cover each destination in English,
Filipino and Taglish. Commit `3cf86baf` fixed the queries and targets, and
`0c0d41db` recorded their pre-change ranks. These requests and the broader
set informed development. Use fresh phrases for an independent assessment.
A first-place link to a form or roster does not confirm a booking, submit a
request or answer a question about another day.

## Document tracking, travel claims and work schedules

Commit `0704915a` recognizes [requests for the register, claims and schedules](../../docs/TYPO_TOLERANT_SEARCH.md#document-tracking-travel-claims-and-work-schedules)
on mobile and in Full results. The comparison uses the observed ranks on
`68a40f16` (#957). All 273 queries and expected links are unchanged.

| Broader set | Queries | Mobile first before → after | Full first before → after |
| --- | ---: | ---: | ---: |
| Document register | 6 | 0 → 6 | 0 → 6 |
| My travel claims | 6 | 1 → 6 | 1 → 6 |
| View work arrangement | 3 | 1 → 3 | 1 → 3 |
| File or change schedule | 3 | 2 → 3 | 2 → 3 |
| Other destinations | 86 | 77 → 77 | 77 → 77 |
| **Total** | **104** | **81 → 95** | **81 → 95** |

Both interfaces recovered 13 missing links. “Search ng dokumento” also
moved the register from second to first, ahead of a guided tour. Three
colleague lookups still rank the staff profile second. Six requests still
miss their targets, three for changing a profile photo and three for
office announcements.

All 112 original examples, 24 everyday page requests and 33 service
requests stayed first on both interfaces. The [navigation tests](../../tests/test_search_page_intent.py)
also cover 12 additional examples across the four destinations. These
checks use synthetic wording and known targets. They measure link order
on the examples used for development. Use fresh wording or staff feedback
to assess generalization.

## Profile photos, announcements and staff search

Commit `1a2828b1` recognizes [photo and announcement requests](../../docs/TYPO_TOLERANT_SEARCH.md#profile-photos-and-office-announcements)
and extends [profile choices](../../docs/TYPO_TOLERANT_SEARCH.md#choosing-a-profile)
to a last name or a full name entered last word first. The comparison uses
observed ranks on `23fd23b3` (#958) with the same queries and destinations.

| Broader set | Queries | Mobile first before → after | Full first before → after |
| --- | ---: | ---: | ---: |
| Profile photo | 3 | 0 → 3 | 0 → 3 |
| Office announcements | 3 | 0 → 3 | 0 → 3 |
| Colleague names | 5 | 2 → 5 | 2 → 5 |
| All other queries | 93 | 93 → 93 | 93 → 93 |
| **Total** | **104** | **95 → 104** | **95 → 104** |

Six missing destinations appeared first. For “Luntian”, “Silangan” and
“Luntian Mira”, the staff profile moved from second to first. CSS ratings
remained a separate choice. The [profile tests](../../tests/test_search_profiles.py)
check hidden reports, distinct names with a shared surname, CSS scope,
keyboard selection and exact document reference priority.

All 112 original, 24 everyday page and 33 service examples stayed first
on both interfaces. The four sets contain 273 synthetic examples used
during development. The score measures the placement of the expected
link. It does not measure success on live traffic or unfamiliar wording.
For the next independent comparison, freeze fresh phrases and intended
links before running or changing the matcher.
## Reproduce

Use the [isolated cloud setup](../../docs/CLOUD_WORKSPACE.md). From the repo
root, use a dedicated scratch directory. Pytest clears its own `--basetemp`
on each run. Keep the output file outside that directory.

```sh
run=$(mktemp -d)
.venv/bin/python scripts/cloud_workspace.py test tests/test_search_accuracy.py \
  --basetemp="$run/tests" --junitxml="$run/tests.xml" -vv
.venv/bin/python scripts/check_release.py junit "$run/tests.xml"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --output "$run/results.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite holdout --output "$run/holdout.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite pages --output "$run/pages.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite services --output "$run/services.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite fresh --output "$run/fresh.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round2 --output "$run/round2.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round3 --output "$run/round3.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round4 --output "$run/round4.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round5 --output "$run/round5.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round6 --output "$run/round6.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round7 --output "$run/round7.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round8 --output "$run/round8.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round9 --output "$run/round9.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round10a --output "$run/round10a.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round10b --output "$run/round10b.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round11a --output "$run/round11a.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round11b --output "$run/round11b.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round12a --output "$run/round12a.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round12b --output "$run/round12b.csv"
.venv/bin/python scripts/search_accuracy.py "$run/tests" --suite round12c --output "$run/round12c.csv"
```

The tests run the twenty sets in separate fixtures to stay within the search
rate limit. The first report uses the development set by default. The second
compares the unfamiliar phrases with their first measured ranks on `f81fd18f`.
The third uses the original ranks for the four-page comparison. The fourth
uses the eleven-page comparison baseline for reports, attendance and bookings.
The fifth uses the first candidate ranks for the fresh comparison as its
regression baseline. For this set, `main_mobile` and `main_full` preserve
the earlier main ranks for each query. The last fifteen use the candidate
ranks from their respective comparisons and preserve earlier branch ranks in
`before_mobile` and `before_full`. The tests also require every link to rank first
apart from the two ambiguous round 12 requests described above.

Each report prints results by area and query group. Each CSV row includes the
expected link, the original ranks (`mobile`, `full`), current ranks
(`mobile_rank`, `full_rank`) and first choices (`mobile_first`, `full_first`).
Rank 1 means first. Rank 0 means the expected link was absent even if other
results appeared. An empty first choice means there were no selectable
results. The script exits unsuccessfully if a previously found destination
drops in rank or disappears. It still writes the comparison for review.

## What runs

- The [tests](../../tests/test_search_accuracy.py) use isolated synthetic
  databases. The Manila date is October 20, 2026. The staff account has
  sample travel filings, at least two colleagues with both directory and reporting
  profiles, and no records intake or administrator grant. Profile placeholders
  in the targets resolve to the corresponding synthetic user IDs.
- Mobile uses the actual search button in touch-enabled Chromium at 390 × 844.
  It waits for each record lookup to settle, then scores all selectable
  options in order, including Ask. It rejects assistant requests, browser
  errors and incomplete searches. This measures the list after loading.
  [Quick Enter](../../tests/test_search_page_intent.py) has separate coverage.
- Full results uses the signed-in `/search` route. It scores the first page
  in template group order, followed by spelling suggestions. No continuation
  pages are fetched. Both interfaces use All results. Rank is based on the
  first exact URL match, including its query string. Tour links are distinct.
- Each interface also checks four unscored probes for the records inbox,
  admin users, and a different account's travel claim by title and reference.
  Treat access failures as test failures regardless of the score.
- The test suite compares each query independently. Keep intended links
  fixed when comparing ranking changes. Review any change to an expected
  link or rank explicitly. Use synthetic examples only. Keep each account
  within the search rate limit, splitting future additions into separate
  isolated fixtures if necessary.

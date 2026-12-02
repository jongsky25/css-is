# Advisory fill-in, named reviewers and step emails: plan — December 2, 2026

Requests: Spot Feedback #226 (share with the Division Chief and Director automatically) and #227
(advisory 4 "doesn't have the content"). Owner decisions on December 2:

1. Keep all four designs, and strengthen the fill-in so nobody starts from scratch.
2. Name whose Division Chief and whose Director reviewed.
3. The Chief and Director can comment from the moment the advisory is made. They approve the frozen
   copy once the preparer sends it (owner chose the recommendation).
4. Everyone involved (the preparer, their section, the Chief and the Director) gets an email at
   every step (owner chose the recommendation, not an email to all staff).

## Cause of #227

Only Design 1 in the master has `{{title}}`, `{{message}}` and the other spaces. Designs 2–4 have only
`{{number}}`, so the text typed in the form was not placed anywhere.

## Change (candidate 10.60)

1. Relay script version 2: on a design without spaces, the text goes into one text box in the middle
   of the slide. A new `advisory_fill` action does the same for files made earlier ("Fill in my text").
2. The design picker says "Filled in for you" or "Blank layout: your text is added in the middle to start".
3. The advisory page, its history and its emails name the Division Chief and Director and say who
   approved, returned or issued it, and when. If either changes mid-review, the page says so.
4. The Chief and Director get comment access to the Slides file as soon as it is made.
5. Emails at every step (made, sent, Chief approved, returned, approved, issued, taken back,
   cancelled), giving the number, title, who acted, who acts next and a link. The person who must
   act gets the action email; everyone else involved gets an information email.

## Limits

1. The owner must paste script version 2 and deploy a new version (docs/ADVISORY_SLIDES_SETUP.md).
   Until then blank designs still open blank.
2. Emails go out only while the Documents sending switch is on (Documents setup page).
3. People whose accounts have no office email get no Slides access; the emails still reach them.

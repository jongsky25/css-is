"""Recognize bounded requests for a particular record, without granting access."""
import re
from dataclasses import dataclass

# Keep the original text for literal search unless the entire request fits.
# In particular, never repair a reference or pick one of several numbers.
_CODE = re.compile(r"blhsd-(?:in|out)-[0-9]{4}-[0-9]{6}|tf-[0-9]{4}-[0-9]{4,}")
_COMMON = frozenset("""
    i my me this for the what what's where where's is can you could do how about of
    please show find open pull up look retrieve get check track trace locate view search status reference
    number ref no no. code details follow follow-up on update latest current
    po paki naman nga ang ng na ba sa yung mga ko ito itong ano anong saan nasaan asan
    pakihanap hanapin buksan pakibukas pakibuksan ipakita pakita patingin tingnan tignan pakitingnan
    pakicheck paki-check pa-check pa-track patingnan pakitingin pakisilip pacheck patrack paki-track i-track kumusta kamusta
""".split())
_CONTEXT = {
    "documents": _COMMON | {"document", "docs", "doc", "papel", "dokumento", "dokumentong", "registry", "letter"},
    "travel": _COMMON | {"travel", "claim", "filing", "reimbursement", "biyahe", "trip"},
}
_PROFILE = re.compile(
    r"(?:(?:find|show(?: me)?|open|look up|view|patingin ng|tingnan ang|pakita ang) )?"
    r"(?:(?:the )?(?:staff |employee )?profile (?:of |for |ni )?(.+)|(.+?)(?:'s)? (?:staff |employee )?profile)"
)
_DIRECTORY = re.compile(
    r"(?:hanapin si (.+)|(?:find|look up|show) (.+) in the (?:staff |employee )?directory)"
)
_TITLE = re.compile(r"(?:(?:find|show|open|check) )?(?:my |yung )?travel (?:claim|filing) (?:for |para sa )(.+)")


@dataclass(frozen=True)
class Lookup:
    source: str
    text: str
    field: str
    verbatim_title: str = ""

    def select(self, rows):
        # Substring matches in a document's subject/body or in a staff
        # member's job title are not proof of the requested identity.
        # An article can belong to the actual title. Prefer that filing if
        # both "The North Forum" and "North Forum" exist in the viewer's rows.
        exact = self.text
        if self.verbatim_title and any(row["title"].lower() == self.verbatim_title for row in rows):
            exact = self.verbatim_title
        for row in rows:
            value = row.get(self.field, "").lower()
            if value == exact:
                yield {**row, "exact_lookup": True}
            elif self.field == "title" and self.source == "travel" and self.text in value:
                yield row


def parse(query):
    """Input is lowercased and whitespace-normalized by the search entry point."""
    if not query or len(query) > 120:
        return None
    phrase = query.replace("’", "'").rstrip(" ?!.")
    words = phrase.split()
    if not 1 <= len(words) <= 16:
        return None
    codes = [word for word in words if _CODE.fullmatch(word)]
    if codes:
        if len(codes) != 1 or query == codes[0]:
            return None  # Bare codes keep normal cross-source exact matching.
        code = codes[0]
        source = "travel" if code.startswith("tf-") else "documents"
        if all(w == code or w.rstrip(":") in _CONTEXT[source] for w in words):
            return Lookup(source, code, "reference")
        return None
    if any(c.isdigit() for c in phrase):
        return None
    profile = _PROFILE.fullmatch(phrase) or _DIRECTORY.fullmatch(phrase)
    if profile:
        name = profile[1] or profile[2]
        if len(name.split()) >= 2:
            return Lookup("colleagues", name, "title")
    title = _TITLE.fullmatch(phrase)
    if title and len(title[1].split()) >= 2:
        text = title[1].removeprefix("the ")
        if text != title[1] and len(text.split()) >= 2:
            return Lookup("travel", text, "title", verbatim_title=title[1])
        return Lookup("travel", title[1], "title")
    return None

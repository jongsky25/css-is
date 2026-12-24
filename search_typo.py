"""Bounded spelling suggestions over caller-authorized text, never a stored index."""
import re
import unicodedata

from rapidfuzz.distance import OSA

MAX_QUERY = 128
MAX_TERMS = 8
MAX_TEXT = 16000
MAX_WORDS = 1024
MAX_CANDIDATES = 2500
MAX_CLOSE = 5


def words(value):
    normalized = unicodedata.normalize('NFKD', value.casefold())
    normalized = ''.join(c for c in normalized if not unicodedata.combining(c))
    return re.findall(r'[^\W_]+', normalized, re.UNICODE)


def eligible(query):
    if len(query) > MAX_QUERY:
        return False
    terms = words(query)
    return (0 < len(terms) <= MAX_TERMS
            and any(t.isalpha() and len(t) >= 4 for t in terms))


def exact(query, text):
    return all(t in text.lower() for t in query.lower().split())


def close_score(query, text):
    if not eligible(query) or len(text) > MAX_TEXT or exact(query, text):
        return None
    if any(any(c.isdigit() for c in term) and term not in text.lower()
           for term in query.lower().split()):
        return None
    terms, targets = words(query), set(words(text))
    if not targets or len(targets) > MAX_WORDS:
        return None
    penalty = 0
    for term in terms:
        if any(term in target for target in targets):
            continue
        # Short fragments and numbers/identifiers must match literally.
        if not term.isalpha() or len(term) < 4:
            return None
        budget = 2 if len(term) >= 9 else 1
        distance = min((OSA.distance(term, target, score_cutoff=budget)
                        for target in targets if target.isalpha() and len(target) >= 4
                        and abs(len(term)-len(target)) <= budget), default=budget+1)
        if distance > budget:
            return None
        penalty += distance / len(term)
    return penalty


def _title_spelling(query, title):
    """Check shifted doubling and regular plurals on a single page-title word."""
    term = query.casefold()
    if not (8 <= len(term) <= MAX_QUERY and term.isalpha() and len(title) <= MAX_TEXT):
        return None
    # A help article may mention the plural of a page title. Give the
    # actual page equal spelling cost when the plural is just one edit off.
    targets = words(title)
    if term.endswith('s') and not term.endswith('ss'):
        for target in targets:
            if (target.isalpha() and len(target) >= 6 and not target.endswith('s')
                    and OSA.distance(term, target + 's', score_cutoff=1) == 1):
                return 1 / len(term)
    # Nine-letter words already have a two-edit budget in close_score.
    if len(term) == 8:
        collapsed = re.sub(r"(.)\1+", r"\1", term)
        for target in targets:
            if (len(target) == len(term) and OSA.distance(term, target, score_cutoff=2) == 2
                    and re.sub(r"(.)\1+", r"\1", target) == collapsed):
                return 2 / len(term)
    return None


def rank(query, candidates, excluded=()):
    """candidates: (row, allowed search text). No candidate data leaves this call."""
    if not eligible(query) or len(candidates) > MAX_CANDIDATES:
        return []
    denied = set(excluded)
    found = []
    for order, (row, text) in enumerate(candidates):
        if row['url'] in denied:
            continue
        score = close_score(query, text)
        title_hit = False
        if 'mod' in row and len(text) <= MAX_TEXT and not exact(query, text):
            title_score = _title_spelling(query, row['title'])
            if title_score is not None and (score is None or title_score <= score):
                score, title_hit = title_score, True
            elif score is not None:
                title_hit = close_score(query, row['title']) == score
        if score is not None:
            # For a misspelled subject alone, prefer the register over a
            # personal queue at the same cost. Never promote it to exact.
            topic = row.get("spelling_topic")
            subject = bool(title_hit and topic and query.isalpha()
                           and close_score(query, topic) == score)
            found.append((score, not title_hit, not subject, order, row))
    found.sort(key=lambda item: item[:4])
    out = []
    for _, _, _, _, row in found:
        if row['url'] in denied:
            continue
        denied.add(row['url'])
        out.append({**row, 'match': 'close'})
        if len(out) == MAX_CLOSE:
            break
    return out


def corrected_navigation(query, vocabulary):
    """Try one unambiguous spelling repair within a multiword page request.

    Use only a fixed vocabulary, never user names or record data. The caller
    still requires a complete page intent and labels it as a close match.
    """
    terms = query.removesuffix("?").split()
    if not 2 <= len(terms) <= MAX_TERMS or not all(t.isalpha() for t in terms):
        return None
    unknown = [i for i, word in enumerate(terms) if word not in vocabulary]
    if len(unknown) != 1:
        return None
    i = unknown[0]
    word = terms[i]
    if len(word) < 5:
        return None
    corrections = {label: target for target, label in vocabulary.items()
                   if label and target.isalpha() and len(target) >= 5
                   and abs(len(target) - len(word)) <= 1
                   and OSA.distance(target, word, score_cutoff=1) == 1}
    if len(corrections) != 1:
        return None
    terms[i] = next(iter(corrections.values()))
    return " ".join(terms)

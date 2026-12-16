"""Read the amount off an uploaded ticket, boarding pass or receipt (the AI step of the travel
prepare page). The file is looked at once and dropped: nothing here stores it. What comes back is
a suggestion the person confirms before it goes in an Appendix A row; a wrong or unreadable scan
costs them a few keystrokes, never a wrong filing.

Pure apart from `read()`, which makes the one Gemini call through ai_core."""
from __future__ import annotations
import re
from datetime import date
from decimal import Decimal, InvalidOperation

import ai_core
import storage as st

FEATURE = "travel_scan"
MAX_BYTES = 6 * 1024 * 1024
MIME_OK = ("image/jpeg", "image/png", "image/webp", "application/pdf")
KINDS = ("plane_ticket", "boarding_pass", "bus_boat_ticket", "taxi_receipt", "ridehail_receipt",
         "terminal_fee", "lodging_bill", "official_receipt", "fare_screenshot", "other")
MAX_AMOUNT = Decimal("1000000")
# Checklist rows whose uploads are tickets or receipts: an upload to one of these is also read for its amount.
READ_CODES = frozenset({"plane_ticket", "boarding_pass", "boat_bus_ticket", "terminal_fee", "taxi_receipt",
                        "ridehail_receipt", "lodging_bill", "extra_expense_invoice", "refund_or", "plane_fare_proof"})
# DM 2026-0521 pre-audit details. Optional: an older or shorter answer without them is still a valid reading, and a
# document that does not show one leaves it out.
SOURCES = ("app_or_email", "screenshot", "paper", "unknown")
CABINS = ("economy", "premium_economy", "business", "first", "unknown")
MAX_COUNT = 20

SYSTEM = (
    "You read Philippine travel documents for a government travel claim: airline e-tickets, "
    "boarding passes, bus or boat tickets, taxi and ride-hailing receipts (Grab, Move It, "
    "inDrive, Angkas), terminal fee receipts and hotel bills. Report only what is printed on "
    "the document. Never guess or calculate a figure that is not shown. If the document is not "
    "one of these or cannot be read, set readable to false."
)
PROMPT = (
    "Read this document. amount is the total the traveller paid for the trip or item, in pesos, "
    "as a plain number (no currency sign, no thousands separators). For an airline ticket use "
    "the total fare including taxes and fees. If the amount is in another currency, give it in "
    "that currency and name it in currency. date is the travel or receipt date as YYYY-MM-DD. "
    "origin and destination are the places travelled between (leave empty if none). "
    "vendor is the airline, operator or business. reference is the ticket, booking or receipt "
    "number. depart_time and arrive_time are the departure and arrival times as 24-hour HH:MM when the "
    "document prints them (leave empty if not shown). note is one short sentence on anything the person "
    "should double-check. Give these only when the document shows them, otherwise leave them out: for a taxi or "
    "ride-hailing receipt, stops is the number of drop-off points (1 for a single point-to-point trip), passengers "
    "the number of passengers, fare_split whether the fare is broken down per stop or passenger, and receipt_source "
    "whether it is the app's or email's own receipt (app_or_email), a screenshot, or a paper receipt. For an airline "
    "ticket, fare_brand is the fare type as printed (for example GO BASIC or Economy Supersaver), cabin the class, "
    "round_trip whether it covers both outbound and return flights, and booked_at when it was booked or issued as "
    "YYYY-MM-DD HH:MM. A screenshot of airline fare options is kind fare_screenshot: amount is the lowest regular "
    "economy fare shown and captured_at is the date and time visible on the screenshot as YYYY-MM-DD HH:MM."
)
SCHEMA = {"type": "OBJECT", "properties": {
    "readable": {"type": "BOOLEAN"},
    "kind": {"type": "STRING", "enum": list(KINDS)},
    "amount": {"type": "NUMBER"},
    "currency": {"type": "STRING"},
    "date": {"type": "STRING"},
    "origin": {"type": "STRING"},
    "destination": {"type": "STRING"},
    "vendor": {"type": "STRING"},
    "reference": {"type": "STRING"},
    "depart_time": {"type": "STRING"},
    "arrive_time": {"type": "STRING"},
    "note": {"type": "STRING"},
    "stops": {"type": "INTEGER"},
    "passengers": {"type": "INTEGER"},
    "fare_split": {"type": "BOOLEAN"},
    "receipt_source": {"type": "STRING", "enum": list(SOURCES)},
    "fare_brand": {"type": "STRING"},
    "cabin": {"type": "STRING", "enum": list(CABINS)},
    "round_trip": {"type": "BOOLEAN"},
    "booked_at": {"type": "STRING"},
    "captured_at": {"type": "STRING"},
}, "required": ["readable", "kind", "amount", "currency", "date", "origin", "destination",
                "vendor", "reference", "depart_time", "arrive_time", "note"]}

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_STAMP = re.compile(r"^\d{4}-\d{2}-\d{2} ([01]\d|2[0-3]):[0-5]\d$")


def sniff(raw: bytes) -> str:
    """The real type of an upload, from its first bytes (the browser's label is not trusted)."""
    if raw[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    if raw[:5] == b"%PDF-":
        return "application/pdf"
    return ""


def _text(v, n) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def clean(parsed) -> dict:
    """The model's answer as the page may show it. Nothing raises; a bad figure becomes 0."""
    p = parsed if isinstance(parsed, dict) else {}
    try:
        amount = Decimal(str(p.get("amount") or 0)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        amount = Decimal(0)
    if not (Decimal(0) < amount <= MAX_AMOUNT):
        amount = Decimal(0)
    cur = _text(p.get("currency"), 5).upper() or "PHP"
    if cur in ("PESO", "PESOS", "PHP", "P", "₱"):
        cur = "PHP"
    day = _text(p.get("date"), 10)
    try:
        if _DATE.match(day):
            date.fromisoformat(day)
        else:
            day = ""
    except ValueError:
        day = ""
    kind = p.get("kind") if p.get("kind") in KINDS else "other"
    readable = bool(p.get("readable")) and amount > 0
    return {"readable": readable, "kind": kind, "amount": float(amount), "currency": cur, "date": day,
            "origin": _text(p.get("origin"), 80), "destination": _text(p.get("destination"), 80),
            "vendor": _text(p.get("vendor"), 80), "reference": _text(p.get("reference"), 40),
            "depart_time": _hhmm(p.get("depart_time")), "arrive_time": _hhmm(p.get("arrive_time")),
            "note": _text(p.get("note"), 200), **_details(p)}


def _count(v):
    return v if isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= MAX_COUNT else None


def _stamp(v) -> str:
    v = _text(v, 16)
    if not _STAMP.match(v):
        return ""
    try:
        date.fromisoformat(v[:10])
    except ValueError:
        return ""
    return v


def _details(p) -> dict:
    """The optional DM 2026-0521 details, cleaned: None or "" when absent or unusable."""
    flag = lambda k: p.get(k) if isinstance(p.get(k), bool) else None      # noqa: E731
    return {"stops": _count(p.get("stops")), "passengers": _count(p.get("passengers")),
            "fare_split": flag("fare_split"), "round_trip": flag("round_trip"),
            "receipt_source": p.get("receipt_source") if p.get("receipt_source") in SOURCES else "",
            "cabin": p.get("cabin") if p.get("cabin") in CABINS else "",
            "fare_brand": _text(p.get("fare_brand"), 40), "booked_at": _stamp(p.get("booked_at")),
            "captured_at": _stamp(p.get("captured_at"))}


def validated_receipt(parsed) -> dict:
    """Reject malformed model fields before offering a receipt suggestion."""
    fields = set(SCHEMA["properties"])
    if not isinstance(parsed, dict) or set(parsed) - fields or not isinstance(parsed.get("readable"), bool):
        raise ai_core.AIBadResponse("Invalid document reading")
    if not parsed["readable"]:
        return {**clean({}), "note": "The document could not be read. Enter the details yourself."}
    required = ("kind", "amount", "currency", "date", "origin", "destination", "vendor", "reference", "note")
    if any(key not in parsed for key in required) or parsed["kind"] not in KINDS:
        raise ai_core.AIBadResponse("Incomplete document reading")
    value = parsed["amount"]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ai_core.AIBadResponse("Invalid document amount")
    if value == 0:
        # A boarding pass or a ticket that prints no price: a reading, not a malformed one (spot feedback #234).
        return {**clean({}), "note": "No amount is printed on this document. Type the amount you paid."}
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise ai_core.AIBadResponse("Invalid document amount") from exc
    if not amount.is_finite() or not (0 < amount <= MAX_AMOUNT):
        raise ai_core.AIBadResponse("Invalid document amount")
    limits = {"currency": 5, "date": 10, "origin": 80, "destination": 80,
              "vendor": 80, "reference": 40, "depart_time": 5, "arrive_time": 5, "note": 200}
    for key, limit in limits.items():
        value = parsed.get(key, "")
        if (not isinstance(value, str) or len(value) > limit or any(ord(c) < 32 for c in value)
                or "<" in value or ">" in value):
            raise ai_core.AIBadResponse("Invalid document text")
    currency = parsed["currency"].strip().upper()
    if currency not in ("PHP", "PESO", "PESOS", "P", "₱") and not re.fullmatch(r"[A-Z]{3}", currency):
        raise ai_core.AIBadResponse("Invalid document currency")
    if parsed["date"] and not _day(parsed["date"]):
        raise ai_core.AIBadResponse("Invalid document date")
    if any(parsed.get(key) and not _TIME.fullmatch(parsed[key]) for key in ("depart_time", "arrive_time")):
        raise ai_core.AIBadResponse("Invalid document time")
    _validated_details(parsed)
    return clean(parsed)


def _validated_details(parsed):
    """The optional details must be well formed when present; a wrong type rejects the whole reading, as any other
    malformed field does."""
    for key in ("stops", "passengers"):
        if key in parsed and _count(parsed[key]) is None:
            raise ai_core.AIBadResponse("Invalid document count")
    for key in ("fare_split", "round_trip"):
        if key in parsed and not isinstance(parsed[key], bool):
            raise ai_core.AIBadResponse("Invalid document flag")
    if "receipt_source" in parsed and parsed["receipt_source"] not in SOURCES:
        raise ai_core.AIBadResponse("Invalid receipt source")
    if "cabin" in parsed and parsed["cabin"] not in CABINS:
        raise ai_core.AIBadResponse("Invalid cabin")
    if "fare_brand" in parsed:
        v = parsed["fare_brand"]
        if not isinstance(v, str) or len(v) > 40 or any(ord(c) < 32 for c in v) or "<" in v or ">" in v:
            raise ai_core.AIBadResponse("Invalid document text")
    for key in ("booked_at", "captured_at"):
        if key in parsed and (not isinstance(parsed[key], str) or (parsed[key] and not _stamp(parsed[key]))):
            raise ai_core.AIBadResponse("Invalid document time")


def _hhmm(v) -> str:
    v = _text(v, 5)
    return v if _TIME.match(v) else ""


def _rejected(conn, iid, exc):
    """Log a reading the checks refused, with which check refused it: the validators' own fixed wording, never the
    model's text (spot feedback #234: the log said only "rejected_validation", so nobody could tell why)."""
    st.update_ai_interaction_outcome(conn, iid, "rejected_validation",
                                     error=f"{FEATURE}_rejected: {str(exc)[:60]}")


async def read(conn, user, ip, raw: bytes, mime: str) -> dict:
    """One Gemini call over the file. Returns clean(); raises ai_core.AIError when AI is off, over
    budget or failing, so the caller can tell the person to type the amount."""
    result, iid = await ai_core.ask_async(
        conn, user, FEATURE, PROMPT, ip=ip, system=SYSTEM, response_schema=SCHEMA,
        temperature=0.0, max_output_tokens=512, timeout=25.0, images=[(mime, raw)])
    try:
        return validated_receipt(result.get("parsed"))
    except ai_core.AIBadResponse as exc:
        _rejected(conn, iid, exc)
        raise


# ---- the DPO and the Certificate of Appearance (read on upload, checked against the filing) ----------------
# Only the fields below are asked for, no names. The answer is checked against what the filing says and the
# person is told what does not match; none of it is stored.

DOC_RECEIPT, DOC_DPO, DOC_APPEARANCE = "receipt", "dpo", "appearance"
DOC_FOR = {**{c: DOC_RECEIPT for c in READ_CODES}, "dpo": DOC_DPO, "cert_appearance": DOC_APPEARANCE}

DPO_SYSTEM = (
    "You read a Philippine Department Personnel Order (DPO) that authorises official travel. Report only what "
    "is printed on it. Never guess. Do not copy any person's name. If the file is not a DPO or cannot be read, "
    "set readable to false."
)
DPO_PROMPT = (
    "Read this order. dpo_no is the order number as printed. dpo_date is the date the order was issued, "
    "YYYY-MM-DD. travel_start and travel_end are the first and last dates of travel it authorises, YYYY-MM-DD "
    "(leave empty if not shown). funding_stated is true only if the order names a funding source for the trip "
    "(for example a fund, project or budget line), false if it does not. funding is that funding source in a "
    "few words (empty if none). note is one short sentence on anything the person should double-check."
)
DPO_SCHEMA = {"type": "OBJECT", "properties": {
    "readable": {"type": "BOOLEAN"}, "dpo_no": {"type": "STRING"}, "dpo_date": {"type": "STRING"},
    "travel_start": {"type": "STRING"}, "travel_end": {"type": "STRING"}, "funding_stated": {"type": "BOOLEAN"},
    "funding": {"type": "STRING"}, "note": {"type": "STRING"},
}, "required": ["readable", "dpo_no", "dpo_date", "travel_start", "travel_end", "funding_stated", "funding", "note"]}

APPEAR_SYSTEM = (
    "You read a Philippine government Certificate of Appearance for official travel. Report only what is "
    "printed on it. Never guess. Do not copy any person's name. If the file is not such a certificate or cannot "
    "be read, set readable to false."
)
APPEAR_PROMPT = (
    "Read this certificate. date_from and date_to are the first and last dates the certificate says the person "
    "appeared or attended, YYYY-MM-DD (use the same date twice for a single day; leave empty if not shown). "
    "note is one short sentence on anything the person should double-check."
)
APPEAR_SCHEMA = {"type": "OBJECT", "properties": {
    "readable": {"type": "BOOLEAN"}, "date_from": {"type": "STRING"}, "date_to": {"type": "STRING"},
    "note": {"type": "STRING"},
}, "required": ["readable", "date_from", "date_to", "note"]}


def _day(v) -> str:
    v = _text(v, 10)
    try:
        return v if _DATE.match(v) and date.fromisoformat(v) else ""
    except ValueError:
        return ""


def clean_dpo(parsed) -> dict:
    p = parsed if isinstance(parsed, dict) else {}
    no = _text(p.get("dpo_no"), 60)
    return {"readable": bool(p.get("readable")) and bool(no), "dpo_no": no, "dpo_date": _day(p.get("dpo_date")),
            "travel_start": _day(p.get("travel_start")), "travel_end": _day(p.get("travel_end")),
            "funding_stated": bool(p.get("funding_stated")) and bool(_text(p.get("funding"), 80)),
            "funding": _text(p.get("funding"), 80), "note": _text(p.get("note"), 200)}


def clean_appearance(parsed) -> dict:
    p = parsed if isinstance(parsed, dict) else {}
    a, b = _day(p.get("date_from")), _day(p.get("date_to"))
    if a and not b:
        b = a
    if b and not a:
        a = b
    if a and b and b < a:
        a, b = b, a
    return {"readable": bool(p.get("readable")) and bool(a), "date_from": a, "date_to": b, "note": _text(p.get("note"), 200)}


def _document_fields(parsed, schema, limits):
    if not isinstance(parsed, dict) or set(parsed) - set(schema["properties"]):
        raise ai_core.AIBadResponse("Invalid document reading")
    if not isinstance(parsed.get("readable"), bool):
        raise ai_core.AIBadResponse("Invalid document reading")
    if not parsed["readable"]:
        return False
    if set(parsed) != set(schema["required"]):
        raise ai_core.AIBadResponse("Incomplete document reading")
    for key, limit in limits.items():
        value = parsed[key]
        if (not isinstance(value, str) or len(value) > limit
                or any(ord(c) < 32 for c in value) or "<" in value or ">" in value):
            raise ai_core.AIBadResponse("Invalid document text")
    return True


def validated_dpo(parsed) -> dict:
    limits = {"dpo_no": 60, "dpo_date": 10, "travel_start": 10, "travel_end": 10,
              "funding": 80, "note": 200}
    if not _document_fields(parsed, DPO_SCHEMA, limits):
        return clean_dpo({"readable": False})
    if (not isinstance(parsed["funding_stated"], bool) or not parsed["dpo_no"].strip()
            or (parsed["funding_stated"] and not parsed["funding"].strip())):
        raise ai_core.AIBadResponse("Invalid DPO reading")
    for key in ("dpo_date", "travel_start", "travel_end"):
        if parsed[key] and not _day(parsed[key]):
            raise ai_core.AIBadResponse("Invalid DPO date")
    start, end = parsed["travel_start"], parsed["travel_end"]
    if start and end and end < start:
        raise ai_core.AIBadResponse("Invalid DPO date range")
    return clean_dpo(parsed)


def validated_appearance(parsed) -> dict:
    if not _document_fields(parsed, APPEAR_SCHEMA, {"date_from": 10, "date_to": 10, "note": 200}):
        return clean_appearance({"readable": False})
    start, end = parsed["date_from"], parsed["date_to"]
    if (not (start or end) or (start and not _day(start)) or (end and not _day(end))
            or (start and end and end < start)):
        raise ai_core.AIBadResponse("Invalid appearance dates")
    return clean_appearance(parsed)


async def read_doc(doc, conn, user, ip, raw: bytes, mime: str) -> dict:
    """The cleaned reading for one kind of upload (DOC_RECEIPT, DOC_DPO or DOC_APPEARANCE). Raises ai_core.AIError."""
    if doc == DOC_RECEIPT:
        return await read(conn, user, ip, raw, mime)
    if doc not in (DOC_DPO, DOC_APPEARANCE):
        raise ai_core.AIBadResponse("Unknown document type")
    system, prompt, schema, validate = ((DPO_SYSTEM, DPO_PROMPT, DPO_SCHEMA, validated_dpo) if doc == DOC_DPO
                                        else (APPEAR_SYSTEM, APPEAR_PROMPT, APPEAR_SCHEMA, validated_appearance))
    result, iid = await ai_core.ask_async(
        conn, user, FEATURE, prompt, ip=ip, system=system, response_schema=schema,
        temperature=0.0, max_output_tokens=512, timeout=25.0, images=[(mime, raw)])
    try:
        return validate(result.get("parsed"))
    except ai_core.AIBadResponse as exc:
        _rejected(conn, iid, exc)
        raise


def _key(no: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (no or "").upper())


def _fmt(d: str) -> str:
    try:
        return date.fromisoformat(d).strftime("%b %d, %Y").replace(" 0", " ")
    except ValueError:
        return d


def check(doc, reading: dict, filing) -> tuple:
    """(messages, fill) for a reading of the DPO or the Certificate of Appearance, set against the filing.
    messages are plain sentences for the person; fill is a DPO number / date to offer for the filing's own
    fields when they are empty or differ. A receipt reading has nothing to check here."""
    msgs, fill = [], None
    if doc == DOC_DPO:
        if not reading["readable"]:
            return ["Could not read a DPO number on that file, so nothing was checked."], None
        if not reading["funding_stated"]:
            msgs.append("The DPO does not seem to state the funding source. It must; ask for a corrected DPO.")
        if reading["dpo_no"] and not filing["dpo_no"]:
            fill = {"dpo_no": reading["dpo_no"], "dpo_date": reading["dpo_date"] if not filing["dpo_date"] else ""}
        elif reading["dpo_no"] and _key(reading["dpo_no"]) != _key(filing["dpo_no"]):
            msgs.append(f"The DPO reads {reading['dpo_no']}, but this filing says {filing['dpo_no']}.")
            fill = {"dpo_no": reading["dpo_no"], "dpo_date": reading["dpo_date"]}
        if reading["dpo_date"] and filing["dpo_date"] and reading["dpo_date"] != filing["dpo_date"]:
            msgs.append(f"The DPO is dated {_fmt(reading['dpo_date'])}, but this filing says {_fmt(filing['dpo_date'])}.")
            fill = {**(fill or {"dpo_no": ""}), "dpo_date": reading["dpo_date"]}
        elif reading["dpo_date"] and not filing["dpo_date"] and not fill:
            fill = {"dpo_no": "", "dpo_date": reading["dpo_date"]}
        a, b = reading["travel_start"], reading["travel_end"]
        if a and b and (filing["act_start"] < a or filing["act_end"] > b):
            msgs.append(f"The DPO covers {_fmt(a)} to {_fmt(b)}, but this activity runs {_fmt(filing['act_start'])} "
                        f"to {_fmt(filing['act_end'])}.")
    elif doc == DOC_APPEARANCE:
        if not reading["readable"]:
            return ["Could not read the dates on that certificate, so nothing was checked."], None
        a, b = reading["date_from"], reading["date_to"]
        if filing["act_start"] < a or filing["act_end"] > b:
            msgs.append(f"The certificate covers {_fmt(a)} to {_fmt(b)}, but this activity runs "
                        f"{_fmt(filing['act_start'])} to {_fmt(filing['act_end'])}.")
    if fill and not (fill.get("dpo_no") or fill.get("dpo_date")):
        fill = None
    return msgs, fill

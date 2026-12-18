"""Turn a chat message into a NAFDAC pack check and a plain-language reply.

Fixed rules decide the verdict (checker.py). This file only reads the message
and writes the answer. It never gives medical advice.
"""
from __future__ import annotations

import re
import time

from checker import GREEN, RED_CLONE, RED_MISSING, check
from greenbook import lookup

NUMBER = re.compile(r"\b([A-Za-z]{0,2}\d{1,2})\s*-\s*(\d{3,6})\b")
STRENGTH = re.compile(r"\b\d+(?:\.\d+)?\s?(?:mg|mcg|g|ml|iu|%)(?:\s?/\s?\d*\s?ml)?\b", re.I)
FORMS = ["tablet", "caplet", "capsule", "syrup", "suspension", "injection", "cream",
         "ointment", "drops", "powder", "solution", "gel", "suppository", "inhaler"]
FILLER = re.compile(r"\b(nafdac|no|number|reg|is|this|real|fake|check|please|pls|my|the|a|an|"
                    r"by|from|made|it|for|and|of|on|pack|says)\b|[?:,.!]", re.I)

# Words people add when they address the agent in ASI:One ("Talk to @authentick ...").
# They are not part of the pack, so remove them before reading the pack details.
MENTION = re.compile(r"@\S+")
ADDRESS = re.compile(r"^\s*(?:(?:hi|hello|hey|please|pls|kindly|talk\s+to|ask|contact|message|"
                     r"check|verify|authentick|nafdac[-\s]?pack[-\s]?check)\b[\s,:!.-]*)+", re.I)

HELP = ("Send the NAFDAC number and the name exactly as printed on the pack. "
        "Add the strength, form and company if you can.\n\n"
        "Example: `B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical`")


def strip_address(text):
    """Remove @mentions and leading 'Talk to / hi / check' words."""
    text = MENTION.sub(" ", text or "")
    return ADDRESS.sub(" ", text).strip()


def parse(text):
    """Pull the pack details out of a free-text message."""
    text = strip_address(text)
    m = NUMBER.search(text)
    if not m:
        return None
    number = f"{m.group(1)}-{m.group(2)}".upper()
    rest = text[:m.start()] + " " + text[m.end():]
    strength = STRENGTH.search(rest)
    if strength:
        rest = rest.replace(strength.group(0), " ")
    form = next((f for f in FORMS if re.search(rf"\b{f}s?\b", rest, re.I)), None)
    company = None
    parts = re.split(r"\b(?:made\s+by|manufactured\s+by|by)\b", rest.replace(",", " "), maxsplit=1, flags=re.I)
    if len(parts) == 2 and parts[1].strip():
        company = " ".join(FILLER.sub(" ", parts[1]).split()) or None
        rest = parts[0]
    name = " ".join(FILLER.sub(" ", rest).split())
    if not re.search(r"[A-Za-z]{2,}", name):
        name = ""
    return {"nafdac_number": number, "name": name or None,
            "strength": strength.group(0) if strength else None,
            "form": form, "manufacturer": company}


def _split(s):
    return [x.strip() for x in (s or "").split(";") if x.strip()]


def active_ingredients(rec):
    """Pair each ingredient with its strength when the register lists them one-to-one
    ('Paracetamol 325 mg, Pseudoephedrine Hydrochloride 30 mg'). Otherwise show both as given."""
    names, doses = _split(rec.get("ingredients")), _split(rec.get("strength"))
    if names and len(names) == len(doses):
        return [("Contains", ", ".join(f"{n} {d}" for n, d in zip(names, doses)))]
    rows = []
    if names:
        rows.append(("Active ingredients", ", ".join(names)))
    if doses:
        rows.append(("Strength", ", ".join(doses)))
    return rows


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def describe(rec):
    lines = [f"**NAFDAC's record for {rec['nafdac_number']}:** {rec['product']}",
             f"- Company: {rec['manufacturer']}"]
    lines += [f"- {label}: {value}" for label, value in active_ingredients(rec)]
    lines.append(f"- Form: {rec['form']}")
    if rec.get("description"):
        lines.append(f"- What the genuine product looks like: {rec['description']}")
    if rec.get("pack_size"):
        lines.append(f"- Pack: {rec['pack_size']}")
    lines.append(f"- Source: {rec['detail_url']}")
    return "\n".join(lines)


def answer(text, rows=None):
    """Return (title, body, actions). rows: test data instead of the live Greenbook."""
    pack = parse(text)
    if pack is None:
        return "Send me the pack details", HELP, []
    records = lookup(pack["nafdac_number"], rows)

    if not pack["name"]:
        # Number only: show what the register says so the user can compare.
        if not records:
            return ("Not found", f"NAFDAC has no record for **{pack['nafdac_number']}**. "
                    "Check you copied it exactly. If it is right, do not use the product.",
                    ["Buy from a licensed pharmacy.", "Report it to NAFDAC: call 0800-162-3322 or email sf.alert@nafdac.gov.ng."])
        return ("Compare your pack", describe(records[0]) +
                "\n\nIf your pack shows a different name, company or form, the number may be copied.",
                ["Send the name on your pack too, and I will compare it for you."])

    r = check(pack, records)
    notes = "".join(f"\n\nNote: {w}" for w in r["warnings"])
    if r["verdict"] == GREEN:
        checked = r["checked"]
        missing = [f for f in ("company", "strength", "form") if f not in checked]
        matched = _join(checked).capitalize()
        extra = (f" I did not check the {_join(missing)} because you didn't send "
                 f"{'it' if len(missing) == 1 else 'them'}. Add {'it' if len(missing) == 1 else 'them'} for a fuller check."
                 if missing else "")
        return ("Matches NAFDAC's record",
                f"{matched} on your pack match{'es' if len(checked) == 1 else ''} NAFDAC's record for "
                f"**{pack['nafdac_number']}**.{extra}\n\n"
                + describe(r["record"]) + notes +
                "\n\nThis confirms the registration, not the contents of the pack. "
                "Check the seal, expiry date and look of the product too.",
                ["Compare the pack's look with the description above."])
    if r["verdict"] == RED_CLONE:
        return ("Warning: details don't match",
                f"**{pack['nafdac_number']}** is a real NAFDAC number, but it belongs to a different product:\n\n"
                + "\n".join(f"- {p}" for p in r["problems"]) + "\n\n" + describe(r["record"]) + notes +
                "\n\nCounterfeiters often copy real numbers. Do not use this product until a pharmacist checks it.",
                ["Show the pack to a licensed pharmacist.",
                 "Report it to NAFDAC: call 0800-162-3322 or email sf.alert@nafdac.gov.ng."])
    return ("Not found",
            f"NAFDAC has no record for **{pack['nafdac_number']}**. Check you copied it exactly. "
            "If it is right, do not use the product.",
            ["Buy from a licensed pharmacy.", "Report it to NAFDAC: call 0800-162-3322 or email sf.alert@nafdac.gov.ng."])


def run(text, rows=None):
    started = time.perf_counter()
    title, body, actions = answer(text, rows)
    return {"title": title, "text": body, "actions": actions, "model": "rules + NAFDAC Greenbook",
            "latency_ms": int((time.perf_counter() - started) * 1000)}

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

HELP = ("Send the NAFDAC number and the name exactly as printed on the pack. "
        "Add the strength, form and company if you can.\n\n"
        "Example: `B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical`")


def parse(text):
    """Pull the pack details out of a free-text message."""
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
    return {"nafdac_number": number, "name": name or None,
            "strength": strength.group(0) if strength else None,
            "form": form, "manufacturer": company}


def describe(rec):
    lines = [f"**NAFDAC's record for {rec['nafdac_number']}:** {rec['product']}",
             f"- Company: {rec['manufacturer']}",
             f"- Strength: {rec['strength']}",
             f"- Form: {rec['form']}"]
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
        return ("Matches NAFDAC's record",
                f"Every detail you sent matches the registration for **{pack['nafdac_number']}**.\n\n"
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

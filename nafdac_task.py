"""Turn a chat message into a NAFDAC pack check and a plain-language reply.

Fixed rules decide the verdict (checker.py). This file only reads the message
and writes the answer. It never gives medical advice.
"""
from __future__ import annotations

import re
import time

from checker import GREEN, RED_CLONE, RED_MISSING, UNSURE, check
from greenbook import lookup, search, to_record

NUMBER = re.compile(r"\b([A-Za-z]{0,2}\d{1,2})\s*-\s*(\d{3,6})\b")
# How people really type it (review by @swiftbotlabs): "B4 4561" or "B44561". Only a letter+digit or
# two-digit prefix followed by 4-5 digits, so "10 tablets" or "500mg" never look like a number.
LOOSE_NUMBER = re.compile(r"\b([A-Za-z]\d|\d{2})\s?(\d{4,5})\b")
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

# Clear non-drug products only. Words that can also be a medicine form (cream, gel, lotion, shampoo,
# soap, drops) are left out on purpose, so a real medicine is never turned away. The guard also applies
# only when the register has no record of the number, so a medicine that IS found is always checked.
NON_DRUG = re.compile(r"\b(cosmetics?|make-?up|lipstick|lip\s?gloss|mascara|perfumes?|fragrance|"
                      r"deodorants?|toothpaste|hair\s+(?:relaxer|dye|oil|cream|food)|skin\s+light\w*|"
                      r"body\s+(?:cream|lotion|oil)|face\s+(?:cream|wash|mask)|moisturi[sz]er|"
                      r"food(?!\s+supplements?)|noodles?|biscuits?|beverages?|juice|soft\s+drink|energy\s+drink|seasoning|"
                      r"spices?|bottled\s+water|sachet\s+water|yog(?:h)?urt|chocolate|cereal|"
                      r"baby\s+food|infant\s+formula|cooking\s+oil|vegetable\s+oil|margarine|"
                      r"tomato\s+(?:paste|puree)|detergent|bleach|insecticide)\b", re.I)

NON_DRUG_TITLE = "Authentick checks medicines for now"
NON_DRUG_BODY = ("Authentick checks medicines for now; cosmetics and food are next.\n\n"
                 "NAFDAC registers those products in a separate list, so I can't tell you whether this one is "
                 "registered. Check the NAFDAC number printed on the pack with NAFDAC directly: "
                 "call 0800-162-3322 or email sf.alert@nafdac.gov.ng.\n\n"
                 "Got a medicine pack? Send its NAFDAC number and name, for example: "
                 "B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical")


def is_non_drug(text):
    return bool(NON_DRUG.search(strip_address(text)))


def non_drug_answer():
    return (NON_DRUG_TITLE, NON_DRUG_BODY, ["Medicines only for now: send a medicine pack's number and name."])


HELP = ("Send the NAFDAC number and the name exactly as printed on the pack. "
        "Add the strength, form and company if you can.\n\n"
        "Example: \"B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical\"")


def strip_address(text):
    """Remove @mentions and leading 'Talk to / hi / check' words."""
    text = MENTION.sub(" ", text or "")
    return ADDRESS.sub(" ", text).strip()


def parse(text):
    """Pull the pack details out of a free-text message."""
    text = strip_address(text)
    m = NUMBER.search(text) or LOOSE_NUMBER.search(text)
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


REPORT = "Report it to NAFDAC: call 0800-162-3322 or email sf.alert@nafdac.gov.ng."

SAFETY = ("**Before you use it, check the pack itself:**\n"
          "- [ ] Seal unbroken and packaging not tampered with\n"
          "- [ ] Expiry date printed and not passed\n"
          "- [ ] Looks like the genuine product described below\n"
          "- [ ] Bought from a licensed pharmacy or patent medicine store")


def _status(warnings):
    """Registration status goes at the top, not under the details (feedback from @gaurav)."""
    return "".join(f"> ⚠️ {w}\n\n" for w in warnings)


def _ask_strength(pack, rec):
    """Strength wasn't sent: ask for it directly instead of skipping it (feedback from @gaurav)."""
    dose = (_split(rec.get("strength")) or ["325 mg"])[0]
    example = f"{pack['nafdac_number']} {pack['name'] or rec['product']} {dose}"
    return (f"\n\n**What strength is printed on your pack?** Reply with it, e.g. \"{example}\", "
            "and I'll check that too.")


LIVE = object()   # marker: do the extra lookup live even though the number's rows were passed in
NAME_NOISE = set(FORMS) | {"tablets", "capsules", "caplets", "syrup", "suspension", "mg", "ml", "by", "the", "and", "for", "plus"}


def _name_words(name):
    return {w for w in re.findall(r"[a-z0-9]+", (name or "").lower().replace("&", " ")) if len(w) > 1 and w not in NAME_NOISE}


def real_registrations(pack, name_rows=None, limit=2):
    """On a mismatch, find what the pack's product is really registered as (idea borrowed from a ChatGPT test).
    name_rows: test rows; None searches the live Greenbook by the pack's product name."""
    want = _name_words(pack.get("name"))
    if not want:
        return []
    if name_rows is None:
        try:
            name_rows = search(pack["name"], timeout=6)
        except Exception:
            return []          # the main answer never waits on this extra lookup
    found = []
    for rec in (to_record(r) for r in name_rows):
        if rec["nafdac_number"] and rec["nafdac_number"].upper() != pack["nafdac_number"].upper() \
                and want <= _name_words(rec["product"]) and rec not in found:
            found.append(rec)
    return found[:limit]


def real_line(found, number):
    if not found:
        return ""
    # Some register rows give the brand as the company ("Ibucap"); only name a real company.
    def who(r):
        m = (r.get("manufacturer") or "").strip()
        return f" ({m})" if m and m.lower() not in (r.get("product") or "").lower() else ""
    parts = [f"**{r['nafdac_number']}**{who(r)}" for r in found]
    return (f"**What the genuine product should say:** NAFDAC registers {found[0]['product']} as "
            + " or ".join(parts) + f", not {number}.\n\n")


MAX_BATCH = 5
SHORT = {"Matches NAFDAC's record": "✅ Matches", "Warning: details don't match": "⚠️ Doesn't match",
         "Not in NAFDAC's online Greenbook": "❔ Not in online Greenbook", "Compare your pack": "ℹ️ Number registered", "Check the spelling on the pack": "🔍 Check the spelling",
         NON_DRUG_TITLE: "Medicines only"}


def split_packs(text):
    """Several packs in one message (a pharmacy checking stock): one part per NAFDAC number."""
    text = strip_address(text)
    starts = [m.start() for m in NUMBER.finditer(text)]
    if len(starts) < 2:
        return []
    return [text[a:b].strip(" ,;\n") for a, b in zip(starts, starts[1:] + [len(text)])]


def batch_answer(parts, rows=None):
    lines = ["| # | Pack | Result |", "|---|---|---|"]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=MAX_BATCH) as pool:   # all packs looked up at the same time
        titles = list(pool.map(lambda part: answer(part, rows, name_rows=[])[0], parts[:MAX_BATCH]))
    for i, (part, title) in enumerate(zip(parts[:MAX_BATCH], titles), 1):
        lines.append(f"| {i} | {part.replace('|', '/')} | {SHORT.get(title, title)} |")
    more = (f"\n\nI checked the first {MAX_BATCH}. Send the rest in another message." if len(parts) > MAX_BATCH else "")
    return (f"Checked {min(len(parts), MAX_BATCH)} packs",
            "\n".join(lines) + more +
            "\n\nSend any single pack on its own to see the full details and safety checks.",
            ["Set aside any pack marked Doesn't match and show it to a licensed pharmacist.", REPORT])


def answer(text, rows=None, name_rows=None):
    """Return (title, body, actions). rows: test data instead of the live Greenbook.
    name_rows: rows for the "real registration" lookup; defaults to rows in tests, a live search otherwise."""
    parts = split_packs(text)
    if parts:
        return batch_answer(parts, rows)
    pack = parse(text)
    if pack is None:
        return non_drug_answer() if is_non_drug(text) else ("Send me the pack details", HELP, [])
    records = lookup(pack["nafdac_number"], rows)
    if not records and is_non_drug(text):
        return non_drug_answer()
    # The online Greenbook doesn't list every registered product (tested: a real, sealed pack of
    # Caliscon, NAFDAC A4-0499, isn't in it), so "not found" must not be presented as "fake".
    not_found = ("Not in NAFDAC's online Greenbook",
                 f"**{pack['nafdac_number']}** isn't listed in NAFDAC's online Greenbook. That alone doesn't prove the "
                 "pack is fake: the Greenbook doesn't list every registered product yet.\n\n"
                 "First check you copied the number exactly. Then confirm another way before you use it:\n"
                 "- **Scratch code:** if the pack has a scratch-off PIN, scratch it and text or dial it as printed beside it. "
                 "That checks this exact pack.\n"
                 "- **Pharmacist:** ask a licensed pharmacist to confirm the registration.",
                 ["Use the pack's scratch-code check if it has one, or ask a licensed pharmacist.",
                  "Still unsure? " + REPORT])

    if not pack["name"]:
        # Number only: show what the register says so the user can compare.
        if not records:
            return not_found
        rec = records[0]
        warnings = check({"nafdac_number": pack["nafdac_number"], "name": rec["product"]}, records)["warnings"]
        return ("Compare your pack",
                _status(warnings) + describe(rec) +
                "\n\nIf your pack shows a different name, company or form, the number may be copied.",
                ["Send the name on your pack too, and I will compare it for you."])

    r = check(pack, records)
    if r["verdict"] == GREEN:
        checked = r["checked"]
        missing = [f for f in ("company", "strength", "form") if f not in checked]
        matched = _join(checked).capitalize()
        extra = (f" I did not check the {_join(missing)} because you didn't send "
                 f"{'it' if len(missing) == 1 else 'them'}." if missing else "")
        ask = _ask_strength(pack, r["record"]) if "strength" in missing else ""
        return ("Matches NAFDAC's record",
                f"{matched} on your pack match{'es' if len(checked) == 1 else ''} NAFDAC's record for "
                f"**{pack['nafdac_number']}**.{extra}\n\n"
                + _status(r["warnings"]) +
                "A match confirms the registration, not the contents of the pack.\n\n"
                + SAFETY + "\n\n" + describe(r["record"]) + ask,
                ["Tick off each check above against the pack in your hand.",
                 "If anything looks different, show it to a pharmacist. " + REPORT])
    if r["verdict"] == UNSURE:
        rec = r["record"]
        return ("Check the spelling on the pack",
                f"The pack name **{pack['name']}** is close to, but not the same as, the product NAFDAC registers as "
                f"**{pack['nafdac_number']}**: **{rec['product']}**.\n\n"
                "- If you typed it, check the spelling against the pack and send it again.\n"
                "- If the pack itself is spelled differently, treat it as a warning: look-alike names are a common "
                "counterfeit trick. Show it to a licensed pharmacist before you use it.\n\n"
                + _status(r["warnings"]) + describe(rec),
                ["Compare the name letter by letter with the pack in your hand.",
                 "If the pack is spelled differently, show it to a pharmacist. " + REPORT])
    if r["verdict"] == RED_CLONE:
        name_problem = any(p.startswith("Name:") for p in r["problems"])
        # Live search when running for real (rows is None, or the web API asks with name_rows=LIVE);
        # offline tests pass their own rows, or get no extra lookup at all.
        if not name_problem or (rows is not None and name_rows is None):
            found = []
        else:
            found = real_registrations(pack, None if name_rows in (None, LIVE) else name_rows)
        return ("Warning: details don't match",
                f"**{pack['nafdac_number']}** is a real NAFDAC number, but it belongs to a different product:\n\n"
                + "\n".join(f"- {p}" for p in r["problems"]) + "\n\n" + real_line(found, pack['nafdac_number']) +
                "**Do not use this product until a licensed pharmacist checks it.** "
                "Counterfeiters often copy real numbers.\n\n"
                + _status(r["warnings"]) + describe(r["record"]),
                ["Show the pack to a licensed pharmacist.", REPORT])
    return not_found


def run(text, rows=None):
    started = time.perf_counter()
    title, body, actions = answer(text, rows)
    return {"title": title, "text": body, "actions": actions, "model": "rules + NAFDAC Greenbook",
            "latency_ms": int((time.perf_counter() - started) * 1000)}

"""NAFDAC clone check: the rules that decide the verdict.

The user types what is printed on the pack. We look the NAFDAC number up in a
register (sample data for now, the live Greenbook later) and compare every
detail. Fixed rules decide the verdict; nothing here guesses or gives medical advice.
"""
import json
import re
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

GREEN = "MATCH"            # every detail on the pack agrees with the register
RED_CLONE = "MISMATCH"     # the number is real but belongs to a different product or company
RED_MISSING = "NOT_FOUND"  # no record for this number
UNSURE = "CHECK"           # the name is close to the register's but not the same: check the spelling


def norm_number(n):
    """NAFDAC numbers: upper case, no spaces (NAFDAC's own advice)."""
    return re.sub(r"\s+", "", (n or "")).upper()


def norm_text(s):
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    for w in ("ltd", "limited", "plc", "nig", "nigeria", "pharmaceuticals", "pharma", "industries", "co"):
        s = re.sub(rf"\b{w}\b", " ", s)
    return " ".join(s.split())


def norm_strength(s):
    """'500 mg' -> '500mg', '250mg/5ml' stays comparable."""
    return re.sub(r"\s+", "", (s or "").lower())


def similar(a, b):
    a, b = norm_text(a), norm_text(b)
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.8


def _brand(s):
    """The first word of a name, letters and digits only: 'Flu-Cof Tablets' -> 'flucof'."""
    words = (s or "").lower().split()
    return re.sub(r"[^a-z0-9]", "", words[0]) if words else ""


def name_match(pack_name, product):
    """'yes', 'near' or 'no'. A partial or look-alike name ('Flu' for 'Flu-Cof', 'Panadot' for 'Panadol')
    is 'near', never a clean match: look-alike names are a common counterfeit trick."""
    a, b = norm_text(pack_name), norm_text(product)
    if not a or not b:
        return "no"
    same_brand = _brand(pack_name) == _brand(product)
    close = a in b or b in a or SequenceMatcher(None, a, b).ratio() >= 0.8
    if same_brand and close:
        return "yes"
    if close or SequenceMatcher(None, _brand(pack_name), _brand(product)).ratio() >= 0.8:
        return "near"
    return "no"


def load_register(path=Path(__file__).with_name("sample_register.json")):
    data = json.loads(Path(path).read_text())
    return {norm_number(r["nafdac_number"]): r for r in data["records"]}


def _compare(pack, rec):
    problems = []
    if name_match(pack.get("name"), rec["product"]) == "no":
        problems.append(f"Name: pack says '{pack.get('name')}', NAFDAC says '{rec['product']}'.")
    if pack.get("manufacturer") and not similar(pack["manufacturer"], rec["manufacturer"]):
        problems.append(f"Company: pack says '{pack['manufacturer']}', NAFDAC says '{rec['manufacturer']}'.")
    if pack.get("strength") and norm_strength(pack["strength"]) not in norm_strength(rec["strength"]):
        problems.append(f"Strength: pack says '{pack['strength']}', NAFDAC says '{rec['strength']}'.")
    if pack.get("form") and norm_text(pack["form"]) not in norm_text(rec["form"]):
        problems.append(f"Form: pack says '{pack['form']}', NAFDAC says '{rec['form']}'.")
    return problems


def checked_fields(pack):
    """Which pack details were actually compared (name always; the rest only if sent)."""
    fields = ["name"]
    for key, label in (("manufacturer", "company"), ("strength", "strength"), ("form", "form")):
        if pack.get(key):
            fields.append(label)
    return fields


def _notes(rec, today):
    status = (rec.get("status") or "").strip()
    s = status.lower()
    expired = bool(rec.get("expires_at")) and date.fromisoformat(rec["expires_at"]) < today
    if s in ("active", "approved", ""):
        return [f"This registration expired on {rec['expires_at']}."] if expired else []
    if "renewal" in s:
        return [f"NAFDAC lists this registration as '{status}' (renewal in progress)."]
    return [f"NAFDAC lists this registration as '{status}'."]


def check(pack, register, today=None):
    """pack: dict with nafdac_number, name, and optionally strength, manufacturer, form.
    register: dict number -> record (sample data) or a list of records found live."""
    today = today or date.today()
    if isinstance(register, dict):
        rec = register.get(norm_number(pack.get("nafdac_number")))
        records = [rec] if rec else []
    else:
        records = register
    if not records:
        return {"verdict": RED_MISSING, "problems": ["No NAFDAC record has this number."],
                "warnings": [], "record": None, "checked": []}
    # One number can cover several pack sizes: the pack passes if it matches any of them.
    results = [(rec, _compare(pack, rec)) for rec in records]
    rec, problems = min(results, key=lambda x: (len(x[1]), name_match(pack.get("name"), x[0]["product"]) != "yes"))
    near = name_match(pack.get("name"), rec["product"]) == "near"
    warnings = _notes(rec, today)
    # A pack often names both the factory ("Manufactured by") and the brand owner NAFDAC registers ("For: ...").
    # When the product name matches, a company difference alone is a caution, not a sign of a copied number.
    company_only = [p for p in problems if p.startswith("Company:")]
    if company_only and len(company_only) == len(problems):
        warnings = [f"The pack names '{pack['manufacturer']}', but NAFDAC lists '{rec['manufacturer']}' as the "
                    "registered holder. Packs often name both the maker and the brand owner: check the pack also "
                    f"mentions {rec['manufacturer']}."] + warnings
        problems = []
    verdict = RED_CLONE if problems else (UNSURE if near else GREEN)
    return {"verdict": verdict, "problems": problems,
            "warnings": warnings, "record": rec, "checked": checked_fields(pack)}

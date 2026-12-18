"""Live lookup in NAFDAC's public Greenbook (read-only, no login).

Uses the same JSON the Greenbook's own search table loads.
"""
import html
import json
import re
import urllib.parse
import urllib.request

from checker import norm_number

URL = "https://greenbook.nafdac.gov.ng/"


def _clean(s):
    return html.unescape(re.sub(r"#+", "", s or "")).strip()


def to_record(row):
    """Map a Greenbook row to the fields checker.py compares."""
    return {
        "nafdac_number": row.get("NAFDAC"),
        "product": _clean(row.get("product_name")),
        "manufacturer": _clean(row.get("applicant_name")),
        "strength": _clean(row.get("strength")),
        "form": _clean(row.get("form_name")),
        "status": row.get("status") or "",
        "expires_at": (row.get("expiry_date") or "")[:10] or None,
        "description": _clean(row.get("product_description")).replace("\r\n", " "),
        "pack_size": _clean(row.get("pack_size")),
        "ingredients": _clean(row.get("ingredient_name")),
        "detail_url": f"{URL}products/details/{row.get('product_id')}",
    }


def search(term, length=25, timeout=15):
    q = urllib.parse.urlencode({"draw": 1, "start": 0, "length": length, "search[value]": term})
    req = urllib.request.Request(URL + "?" + q, headers={"X-Requested-With": "XMLHttpRequest",
                                                         "User-Agent": "nafdac-clone-check"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))["data"]


def lookup(nafdac_number, rows=None):
    """All Greenbook records whose number exactly equals the one on the pack."""
    want = norm_number(nafdac_number)
    rows = search(want) if rows is None else rows
    return [to_record(r) for r in rows if norm_number(r.get("NAFDAC")) == want]

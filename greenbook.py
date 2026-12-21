"""Live lookup in NAFDAC's public Greenbook (read-only, no login).

Uses the same JSON the Greenbook's own search table loads.
"""
import html
import json
import re
import threading
import time
import urllib.parse
import urllib.request

from checker import norm_number

URL = "https://greenbook.nafdac.gov.ng/"


def _clean(s):
    """Undo HTML escaping, then strip the Greenbook's '##' markers.
    Unescape first: removing '#' first breaks entities like &#039; (it showed as "4&039;s").
    Some fields are escaped twice (&amp;#039;), so unescape until stable."""
    s = s or ""
    for _ in range(3):
        u = html.unescape(s)
        if u == s:
            break
        s = u
    s = re.sub(r"#{2,}", " ", s)
    # Some register names end in stray underscores ("Avrocid Suspension_", seen on a real scan).
    return " ".join(s.split()).strip(" _")


def _description(row):
    """The register repeats the form on the first line ('Tablet\r\nOrange ...'): drop it."""
    raw = row.get("product_description") or ""
    lines = [l.strip() for l in re.split(r"[\r\n]+", raw) if l.strip()]
    form = _clean(row.get("form_name")).lower()
    if len(lines) > 1 and _clean(lines[0]).lower() == form:
        lines = lines[1:]
    return _clean(" ".join(lines))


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
        "description": _description(row),
        "pack_size": _clean(row.get("pack_size")),
        "ingredients": _clean(row.get("ingredient_name")),
        "detail_url": f"{URL}products/details/{row.get('product_id')}",
    }


CACHE_SECONDS = 3600   # remember an answer for an hour: repeat checks are instant, data stays fresh
_cache, _cache_lock = {}, threading.Lock()


def search(term, length=25, timeout=15):
    """Search the live Greenbook. Successful answers are remembered for an hour; failures never are."""
    key = (str(term).strip().lower(), length)
    with _cache_lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < CACHE_SECONDS:
            return hit[1]
    data = _fetch(term, length, timeout)
    with _cache_lock:
        if len(_cache) > 500:
            _cache.clear()
        _cache[key] = (time.time(), data)
    return data


def _fetch(term, length, timeout):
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

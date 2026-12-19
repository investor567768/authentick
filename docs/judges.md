# Check Authentick in 5 minutes

**Authentick catches fake medicines that carry a copied NAFDAC number.** It looks the number up live in NAFDAC's official Greenbook register and tells you whether the pack matches the product that number really belongs to.

- **Direct ASI:One link:** https://asi1.ai/ai/agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms
- **1-line example prompt:** `B4-4561 Ibucap Cold & Flu Syrup`
- **Agentverse:** https://agentverse.ai/agents/details/agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms/profile
- **Web checker (no sign-in, camera scan):** https://worker-production-4f78a131.up.railway.app
- **Code:** https://github.com/investor567768/authentick

---

## 1. The 30-second judge test (30 seconds)

1. Open the direct ASI:One link above.
2. Send: `B4-4561 Ibucap Cold & Flu Syrup`
3. Expect within seconds: **"Warning: details don't match"**. B4-4561 is a real NAFDAC number, but NAFDAC registers it to *Flu-Cof Tablets* by *Vixa Pharmaceutical*, not a syrup. The reply links the exact Greenbook record, says what the genuine product looks like, and gives the NAFDAC report line (0800-162-3322).

Measured on 19 Dec 2026 in a clean incognito ASI:One session: **reply in 1.1 to 1.2 seconds**, ending "Checked live on NAFDAC's Greenbook in 1.1 s - status: completed".

To see a genuine match, send: `B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical`

## 2. Why someone hires it (1 minute)

Counterfeiters print a **real** NAFDAC number copied from a different, legitimate product, so a number-only lookup says "registered" and the fake passes. NAFDAC itself warned about this in Public Alert No. 023/2026 (counterfeit Proguanil carrying NRN 04-6433, which belongs to Feroglobin B12).

General chat cannot do this job: it has no live access to NAFDAC's register. Authentick calls that registry on every message and returns a result anyone can verify by clicking the Greenbook link. It is hired by a patient or caregiver about to take a medicine, and by a pharmacy or patent-medicine shop checking stock before selling it.

## 3. Real execution you can check (2 minutes)

- **Live registry call:** `greenbook.py` queries `greenbook.nafdac.gov.ng` on each message (one HTTP call, no API key, no login).
- **Fixed rules decide the verdict, not an LLM:** `checker.py` compares name, company, strength and form with the official record. Five outcomes: match, mismatch, not in the online Greenbook, number only, need details.
- **Camera scan (web):** snap up to 3 sides of a pack; the text is read on the phone (photo never uploaded), then confirmed against NAFDAC's register. Tested on real packs: Avrocid (A4-4711, front + back) filled in number, name and company automatically and matched; Caliscon (A4-0499) read correctly and is honestly reported as not in the online Greenbook.
- **Same rules everywhere:** the web page calls the same code through `/api/check`, e.g. https://worker-production-4f78a131.up.railway.app/api/check?q=B4-4561%20Ibucap%20Cold%20%26%20Flu%20Syrup
- **Tests:** `python test_nafdac.py` (19 tests on real saved Greenbook rows), `python test_web_api.py`, and the organisers' `python test_smoke.py`.

## 4. Feedback we acted on

| Reviewer | What they found | What we changed |
|---|---|---|
| @gaurav | Status and safety advice were buried; strength not asked | Status first, safety checklist, asks for the strength (v2) |
| @steven-3 | Agent couldn't load in the test frame | Public no-sign-in web checker (v3) |
| @duc-34 | ASI:One sign-up wall blocked testing | Same web checker, linked from the README (v3) |
| @jikala | Typing pack details is hard; footer too technical | 3-photo camera scan, plain-words footer (v4) |
| @swiftbotlabs | "B4 4561" with a space wasn't found | Accepts "B4 4561" and "B44561" (v4) |

Real packs found two more bugs, both fixed in v4: a pack that names both maker and brand owner (Avrocid: "SKG-Pharma Ltd. For: Avro Pharma Ltd.") no longer triggers a false fake warning, and "not found" no longer says "do not use" because NAFDAC's online Greenbook doesn't list every registered product.

**Honest about users:** the Merry Shipmas platform counts outside ASI:One users itself (hashed, separate from testers and reviewers). Our own test messages and the reviewers above are not users. One friend tested the web scan on their own phone with the Avrocid pack (MATCH); the web page is not counted by the platform.

## 5. Built with Shelled AI

The first web checker (v3) and the scanner upgrade (v4) were built with app.shelled.ai. We tested Shelled's scanner code on real photos and fixed 5 problems it had, including batch and phone numbers being read as NAFDAC numbers. Full record: [`web/SHELLED_SCANNER.md`](../web/SHELLED_SCANNER.md). Shelled's original file is kept in `web/shelled/`.

---

## Where to look for each criterion

Wording below is the organisers' own (Fetch.ai "Get your agent hired").

| Criterion | Where to check |
|---|---|
| "Ship an agent inside ASI:One that real people actually hire to do a job" | Section 2; direct link at the top |
| "It has to execute real work (tools, APIs, interactive cards, or payments)" | Live NAFDAC Greenbook call in `greenbook.py`; section 3 |
| "deliver fast, every single time" | Section 1: 1.1 to 1.2 s replies; 15 s guard in `agent.py` |
| "a Specialist Tool Agent calling live external APIs or registries with verifiable results" | Every reply links the exact Greenbook record |
| "one reliable tool call in 4 to 12 seconds beats a slow chain" | One registry call per message, about 1 s |
| "Valid agent1q... address" | `agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms` |
| "Working direct ASI:One link ... paired with a 1-line example prompt" | Top of this page |
| "At least 1 real task ... executing end-to-end in under 20 seconds" | Section 1 |
| "Client-side hashed user telemetry wired via fetch_users_ping.py" | `fetch_users_ping.py`, called from `agent.py`; key loaded from env |
| "Completed 2/2/1 peer feedback loop" | 2 given, 5 received, 3 versions answering feedback (section 4) |
| Disqualifiers: "missing ChatAcknowledgement", hangs "past 30 seconds" | `agent.py` sends ChatAcknowledgement first and enforces the 15 s guard (starter code) |
| Disqualifier: "Pure Q&A prompt wrapper with zero real tool call" | Not a wrapper: verdicts come from fixed rules on live registry data |
| Disqualifier: "private API/login walls blocking peers and judges" | Web checker and `/api/check` need no login |

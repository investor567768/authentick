# Check Authentick in 5 minutes

**Authentick catches fake medicines that carry a copied NAFDAC number.** It looks the number up live in NAFDAC's official Greenbook register and tells you whether the pack matches the product that number really belongs to.

- **Direct ASI:One link:** https://asi1.ai/ai/agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms
- **1-line example prompt:** `B4-4561 Ibucap Cold & Flu Syrup`
- **Agentverse:** https://agentverse.ai/agents/details/agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms/profile
- **Web checker (no sign-in, camera scan):** https://worker-production-4f78a131.up.railway.app
- **Demo video (61 s):** https://x.com/kingChrys494/status/2134254354857140442
- **Code:** https://github.com/investor567768/authentick

---

## 1. The 30-second judge test (30 seconds)

1. Open the direct ASI:One link above.
2. Send: `B4-4561 Ibucap Cold & Flu Syrup`
3. Expect within seconds: **"Warning: details don't match"**. B4-4561 is a real NAFDAC number, but NAFDAC registers it to *Flu-Cof Tablets* by *Vixa Pharmaceutical*, not a syrup. It also says what the genuine product should carry: the real Ibucap Cold & Flu Syrup is registered as B4-6718. The reply links the exact Greenbook record, says what the genuine product looks like, and gives the NAFDAC report line (0800-162-3322).

Measured on 19 Dec 2026 in a clean incognito ASI:One session: a match replies in about **1.1 seconds**; this mismatch takes about **2.2 seconds** because it adds one lookup for the genuine number. The reply ends "Checked live on NAFDAC's Greenbook in … s - status: completed".

To see a genuine match, send: `B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical`

To check several packs at once (v5), send: `B4-4561 Flu-Cof Tablets, B4-4561 Ibucap Cold & Flu Syrup, A9-0000 Panadol`. It returns a short table in about 3 seconds.

## 2. Why someone hires it (1 minute)

Counterfeiters print a **real** NAFDAC number copied from a different, legitimate product, so a number-only lookup says "registered" and the fake passes. NAFDAC itself warned about this in Public Alert No. 023/2026 (counterfeit Proguanil carrying NRN 04-6433, which belongs to Feroglobin B12).

A general assistant answers from whatever it finds or remembers, and can guess: on 19 Dec 2026, ASI:One's general assistant, given the 3-pack message above, invented a rule ("A9 is a rare veterinary series") that is not in NAFDAC's register. Authentick never guesses. It calls that registry on every message and returns a result anyone can verify by clicking the Greenbook link. It is hired by a patient or caregiver about to take a medicine, and by a pharmacy or patent-medicine shop checking stock before selling it.

**Compared honestly with general AI:** we asked ChatGPT and Gemini the same question. Both found the right records, so Authentick's edge is not access. It is a specialist that gives the same rule-based answer every time in about 1 to 2 seconds, with no account, photos that never leave the phone, an official link in every answer, and an endpoint other apps and agents can rely on. Full comparison in the README ("How it's different"). ChatGPT also named the real Ibucap number, so Authentick now does that too.

## 3. Real execution you can check (2 minutes)

- **Live registry call:** `greenbook.py` queries `greenbook.nafdac.gov.ng` on each message (one HTTP call, no API key, no login).
- **Fixed rules decide the verdict, not an LLM:** `checker.py` compares name, company, strength and form with the official record. Outcomes: match, mismatch, check the spelling (a partial or look-alike name never gets a green match, v6), not in the online Greenbook, number only, medicines only (cosmetics and food, v5), need details.
- **Camera scan (web):** snap up to 3 sides of a pack; the text is read on the phone (photo never uploaded), then confirmed against NAFDAC's register. Tested on real packs: Avrocid (A4-4711, front + back) filled in number, name and company automatically and matched; Caliscon (A4-0499) read correctly and is honestly reported as not in the online Greenbook.
- **Same rules everywhere:** the web page calls the same code through `/api/check`, e.g. https://worker-production-4f78a131.up.railway.app/api/check?q=B4-4561%20Ibucap%20Cold%20%26%20Flu%20Syrup
- **Tests:** `python test_nafdac.py` (41 tests on real saved Greenbook rows, run before every push), `python test_web_api.py`, and the organisers' `python test_smoke.py`.

## 4. Feedback we acted on

| Reviewer | What they found | What we changed |
|---|---|---|
| @gaurav | Status and safety advice were buried; strength not asked | Status first, safety checklist, asks for the strength (v2) |
| @steven-3 | Agent couldn't load in the test frame | Public no-sign-in web checker (v3) |
| @duc-34 | ASI:One sign-up wall blocked testing | Same web checker, linked from the README (v3) |
| @jikala | Typing pack details is hard; footer too technical | 3-photo camera scan, plain-words footer (v4) |
| @swiftbotlabs | "B4 4561" with a space wasn't found | Accepts "B4 4561" and "B44561" (v4) |
| Outside code review (OpenAI) | A close or partial name could still give a green result | Look-alike names get "Check the spelling on the pack", never a match (v6) |


Real packs found two more bugs, both fixed in v4: a pack that names both maker and brand owner (Avrocid: "SKG-Pharma Ltd. For: Avro Pharma Ltd.") no longer triggers a false fake warning, and "not found" no longer says "do not use" because NAFDAC's online Greenbook doesn't list every registered product.

**Honest about users:** the Merry Shipmas platform counts outside ASI:One users itself (hashed, separate from testers and reviewers). Our own test messages and the reviewers above are not users. One friend tested the web scan on their own phone with the Avrocid pack (MATCH); the web page is not counted by the platform.

## 5. How it's different, and its honest limits

We tested this honestly on 19 Dec 2026. We asked ChatGPT and Gemini: *"Is this medicine real? The pack says 'Ibucap Cold & Flu Syrup' with NAFDAC number B4-4561."* **Both did well:** they found that B4-4561 belongs to Flu-Cof Tablets and that the real Ibucap is B4-6718, and told us not to use it. ChatGPT finding the real number was a good idea, so Authentick now does it too.

So Authentick's edge is not that nobody else can check. It is how it does the job:

| | NAFDAC Greenbook | ChatGPT / Gemini | Authentick |
|---|---|---|---|
| Says "this number belongs to a different product" | No, you compare yourself | Yes, if its web search finds the record | Yes, every time (fixed rules) |
| Same answer every time | Yes | No, depends on the model and its search | Yes |
| Speed | Manual search | Asked us for 3 more photos first (ChatGPT) | About 1 second in ASI:One |
| Account needed | No | Yes | No (web), ASI:One for chat |
| Photos | None | Uploaded to their servers | Read on the phone, never uploaded |
| Other apps and agents can rely on it | No API | Not as a dependable service | ASI:One agent + `/api/check` |
| Links the exact official record | Yes | Sometimes | Every answer |

### Honest limits

- **A perfect copy passes.** If a fake copies both the number and the exact product name, Authentick cannot tell. Only the pack's scratch-code check (where printed), a pharmacist or a lab test can.
- **NAFDAC's online Greenbook is incomplete.** A real, sealed Caliscon pack (A4-0499) is not in it. "Not in the online Greenbook" is therefore shown as a reason to check another way, never as proof of a fake.
- **It confirms the registration, not the contents.** It cannot see expiry, storage damage or what is inside the pack.
- **It depends on the Greenbook being online.** If NAFDAC's site is down or slow, Authentick says it couldn't finish rather than guessing (15-second guard).
- **The scanner can misread** small, curved, shiny or blurry print. Every value is shown for the user to confirm, and a name that can't be confirmed against NAFDAC's register is labelled as a guess.
- **English only, text only** for now: no voice and no local languages yet.
- **Users:** the Merry Shipmas platform counts ASI:One users; people using the web checker are not counted.

## 6. Built with Shelled AI

The first web checker (v3) and the scanner upgrade (v4) were built with app.shelled.ai. Shelled's scanner added rotated and high-contrast reading, fuzzy name matching and register-based filling; we integrated it and tuned it on real packs. Details: [`web/SHELLED_SCANNER.md`](../web/SHELLED_SCANNER.md). Shelled's original file is kept in `web/shelled/`.

---

## Where to look for each criterion

Wording below is the organisers' own (Fetch.ai "Get your agent hired").

| Criterion | Where to check |
|---|---|
| "Ship an agent inside ASI:One that real people actually hire to do a job" | Section 2; direct link at the top |
| "It has to execute real work (tools, APIs, interactive cards, or payments)" | Live NAFDAC Greenbook call in `greenbook.py`; section 3 |
| "deliver fast, every single time" | Section 1: about 1.1 s (match) to 2.2 s (mismatch); 15 s guard in `agent.py` |
| "a Specialist Tool Agent calling live external APIs or registries with verifiable results" | Every reply links the exact Greenbook record |
| "one reliable tool call in 4 to 12 seconds beats a slow chain" | One registry call per message (a second only on a name mismatch), about 1 to 2 s |
| "Valid agent1q... address" | `agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms` |
| "Working direct ASI:One link ... paired with a 1-line example prompt" | Top of this page |
| "At least 1 real task ... executing end-to-end in under 20 seconds" | Section 1 |
| "Client-side hashed user telemetry wired via fetch_users_ping.py" | `fetch_users_ping.py`, called from `agent.py`; key loaded from env |
| "Completed 2/2/1 peer feedback loop" | 2 given, 5 received, 3 versions answering feedback (section 4) |
| Disqualifiers: "missing ChatAcknowledgement", hangs "past 30 seconds" | `agent.py` sends ChatAcknowledgement first and enforces the 15 s guard (starter code) |
| Disqualifier: "Pure Q&A prompt wrapper with zero real tool call" | Not a wrapper: verdicts come from fixed rules on live registry data |
| Disqualifier: "private API/login walls blocking peers and judges" | Web checker and `/api/check` need no login |

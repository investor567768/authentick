# Authentick

**Catch fake medicines that carry a copied NAFDAC number.**

Authentick is a Fetch.ai agent on ASI:One, with a free web checker that can scan the pack. It looks the pack's NAFDAC number up live in NAFDAC's official Greenbook register and tells you whether the pack matches the product that number really belongs to.

| | |
|---|---|
| **Judges: check it in 5 minutes** | [docs/judges.md](docs/judges.md) |
| **Demo video (61 s)** | https://x.com/kingChrys494/status/2134254354857140442 |
| **Open in ASI:One** | https://asi1.ai/ai/agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms |
| **1-line example prompt** | `B4-4561 Ibucap Cold & Flu Syrup` |
| **Web checker (no sign-in, camera scan)** | https://worker-production-4f78a131.up.railway.app |
| **Agentverse** | https://agentverse.ai/agents/details/agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms/profile |
| **Agent address** | `agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms` |

## The problem

Counterfeiters in Nigeria print a **real** NAFDAC number on fake packs, copied from a different, legitimate product. A number-only lookup says "registered", so the fake passes. NAFDAC itself warns about this: Public Alert No. 023/2026 reports counterfeit Proguanil carrying NRN 04-6433, a number that actually belongs to Feroglobin B12.

## What Authentick does

1. **Reads the pack.** Type the NAFDAC number and name, or scan up to 3 sides of the pack on the web checker (camera or gallery).
2. **Checks NAFDAC live.** One read-only call to NAFDAC's public Greenbook register: no login, no API key.
3. **Compares, with fixed rules.** Name, company, strength and form on your pack against the official record, and replies with one of:
   - **Matches NAFDAC's record**, saying exactly which details were compared
   - **Warning: details don't match**: the number is real but belongs to another product, plus **what the genuine product should carry** (for example "NAFDAC registers Ibucap Cold & Flu Syrup as B4-6718, not B4-4561")
   - **Not in NAFDAC's online Greenbook**: a reason to check another way, not proof of a fake
   - **Compare your pack**: number only, so it shows the registered product to compare against
4. **Gives proof and next steps.** Every reply links the exact Greenbook record, describes what the genuine product looks like, lists a safety checklist (seal, expiry, look, licensed seller), and on a warning gives NAFDAC's report line (0800-162-3322, sf.alert@nafdac.gov.ng).

Authentick only reports what NAFDAC's register says. It does not give medical advice.

## Why someone hires Authentick

Who hires it: a **patient or caregiver** about to take a medicine; a **pharmacy or patent-medicine shop** checking many packs at intake, where one wrong answer puts bad stock on the shelf; and **apps and other agents** (health apps, e-pharmacies, delivery platforms) that need a dependable, rule-based check they can build on rather than a chat answer that changes each time.

It is a **Specialist Tool Agent**: each message triggers one live call to an external registry (NAFDAC's Greenbook) and returns a **verifiable result** that links the exact official record. Replies arrive in about **1 second** for a match and about **2 seconds** for a mismatch (which adds the genuine-number lookup), measured in ASI:One on 19 Dec 2026. The same check is available to other apps and agents through the ASI:One agent and the read-only `/api/check` API.

## Try it

**30-second test:** open the ASI:One link above and send `B4-4561 Ibucap Cold & Flu Syrup`. Within seconds Authentick warns that B4-4561 is a real number registered to Flu-Cof Tablets by Vixa Pharmaceutical, not this syrup, says the genuine Ibucap carries B4-6718, and links the NAFDAC record.

| You send | Authentick replies |
|---|---|
| `B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical` | Matches NAFDAC's record |
| `B4-4561 Ibucap Cold & Flu Syrup` | Warning: B4-4561 belongs to Flu-Cof Tablets; the genuine Ibucap is B4-6718 |
| `B4-6718` | Shows the registered product so you can compare your pack |
| `B4 4561 Flu-Cof Tablets` | Same as B4-4561 (spaces and missing dashes are accepted) |

On the web checker, tap **Scan the pack**, photograph the front and the side with "NAFDAC Reg. No.", then **Use these details**. Tested on real packs: Avrocid (A4-4711) filled in number, name and company automatically and matched.

## How it's different from asking ChatGPT or searching the Greenbook

We tested this honestly on 19 Dec 2026. We asked ChatGPT and Gemini: *"Is this medicine real? The pack says 'Ibucap Cold & Flu Syrup' with NAFDAC number B4-4561."* **Both did well:** they found that B4-4561 belongs to Flu-Cof Tablets and that the real Ibucap is B4-6718, and told us not to use it. ChatGPT naming the real number was a good idea, so Authentick now does it too.

So Authentick's edge is not that nobody else can check. It is how it does the job:

| | NAFDAC Greenbook | ChatGPT / Gemini | Authentick |
|---|---|---|---|
| Says "this number belongs to a different product" | No, you compare yourself | Yes, if its web search finds the record | Yes, every time (fixed rules) |
| Same answer every time | Yes | No, depends on the model and its search | Yes |
| Speed | Manual search | ChatGPT asked for 3 more photos first | One message, about 1 to 2 seconds |
| Account needed | No | Yes | No (web checker); ASI:One account for chat |
| Photos | Not supported | Uploaded to their servers | Read on the phone, never uploaded |
| Other apps and agents can rely on it | No API | Not as a dependable service | ASI:One agent + `/api/check` |
| Links the exact official record | Yes | Sometimes | Every answer |

## Fetch.ai challenge requirements

| Requirement (organisers' wording) | Where to check |
|---|---|
| "Valid agent1q... address" | `agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms` |
| "Working direct ASI:One link ... paired with a 1-line example prompt" | Links table at the top |
| "At least 1 real task ... executing end-to-end in under 20 seconds" | Live Greenbook lookup in `greenbook.py`; about 1 to 2 s in ASI:One |
| "Client-side hashed user telemetry wired via fetch_users_ping.py" | `fetch_users_ping.py`, called from `agent.py`; key loaded from env |
| Immediate ChatAcknowledgement and the 15-second guard | `agent.py` (built on the official NERDCONF shipmas-starter) |
| "Completed 2/2/1 peer feedback loop" | 2 reviews given, 5 received, 3 versions answering feedback (below) |

A full criterion-by-criterion table is in [docs/judges.md](docs/judges.md).

## Feedback and versions

| Reviewer | What they found | What changed |
|---|---|---|
| @gaurav | Status and safety advice were buried; strength not asked | Status first, safety checklist, asks for the strength (v2) |
| @steven-3 | The agent couldn't load in the test frame | Public no-sign-in web checker (v3) |
| @duc-34 | ASI:One's sign-up wall blocked testing | Same web checker, linked at the top (v3) |
| @jikala | Typing pack details is hard; footer too technical | Camera and gallery scan, plain-words footer (v4) |
| @swiftbotlabs | "B4 4561" with a space wasn't found | Accepts "B4 4561" and "B44561" (v4) |

**v6 (20 Dec 2026): never a green result for a look-alike name**

- A partial or look-alike name ("Flu" for "Flu-Cof", "Panadot" for "Panadol") now gets a yellow "Check the spelling on the pack" result instead of a match. Look-alike names are a common counterfeit trick, and one misleading green result is the worst failure a medicine checker can have. Prompted by an outside code review of this repo.

**v5 (19 Dec 2026): check several packs at once, and an honest reply for non-medicines**

- Pharmacies can send up to 5 packs in one ASI:One message and get a short table back.
- Cosmetics and food get "Authentick checks medicines for now; cosmetics and food are next" instead of a confusing "not found".

**v4 (19 Dec 2026): scan the pack, and say what the genuine pack should carry**
- Scan up to 3 sides of a pack with the camera or pick photos from the gallery. The text is read on the phone (tesseract.js served from our own domain), so photos are never uploaded and no paid service is needed. Each side adds what it shows (front: the name; the "NAFDAC Reg. No." side: the number and company).
- Scanned values are confirmed against NAFDAC's register: if the registered name or company is printed anywhere on the pack, NAFDAC's spelling is used. A fake with a copied number won't have the real product's name on its pack, so this can't hide a fake. Every value is shown for the user to confirm.
- On a name mismatch, one extra live lookup finds what the pack's product is really registered as ("NAFDAC registers Ibucap Cold & Flu Syrup as B4-6718, not B4-4561"). Idea borrowed from testing ChatGPT on the same pack.
- Found with a real Avrocid pack ("Manufactured by SKG-Pharma Ltd. For: Avro Pharma Ltd."): NAFDAC registers the brand owner, so a company difference alone, with the right product name, is now a caution, not a fake warning. A wrong product name still gets the red warning.
- Found with a real Caliscon pack (A4-0499): it isn't in NAFDAC's online Greenbook at all. "Not found" no longer says "do not use"; it explains the Greenbook is incomplete and points to the pack's scratch-code check or a pharmacist.
- From @swiftbotlabs: numbers typed as "B4 4561" or "B44561" work ("500mg" or "10 tablets" are never mistaken for a number).
- From @jikala: photo scan instead of typing, and the agent's last line is plain words ("Checked live on NAFDAC's Greenbook in 1.1 s").
- Scanner upgraded with Shelled AI (see below), plus our own tuning on real packs: address lines are never read as the name, and an unclear name is left empty rather than guessed.

**v3 (18 Dec 2026): a public web checker, built with Shelled AI**
- No-sign-in web page: 3-step form, the same results as the agent, tick-box safety checklist, NAFDAC call and email report buttons, recent checks, and share links (copy or WhatsApp) that re-run the check.
- Read-only JSON API `/api/check?q=...` (`web_api.py`), so the page and the agent use the same rules.

**v2 (18 Dec 2026): feedback from @gaurav, plus fixes found by testing v1 in ASI:One**
- Registration status (for example "Ongoing Renewal") shows first; Authentick asks for the strength when it's missing; safety checks are a clear checklist.
- "Talk to @authentick B4-6718" was read as a pack named "Talk to" and gave a false warning: @mentions and "Talk to / hi / check" are now ignored.
- Register text is cleaned ("4&039;s" now reads "4's"), strengths are paired with their ingredients, and a match says exactly which details were compared.
- Runs 24/7 on Railway.

**v1 (18 Dec 2026):** first working agent on ASI:One with a live NAFDAC Greenbook lookup.

## Built with Shelled AI

The web checker (v3) and the scanner upgrade (v4) were built with app.shelled.ai. Shelled's scanner added rotated and high-contrast reading, fuzzy name matching and register-based filling. We integrated it into the live checker and tuned it on real packs. Details: [`web/SHELLED_SCANNER.md`](web/SHELLED_SCANNER.md); Shelled's original file is kept in `web/shelled/`, and its v3 plan in `web/SHELLED_PROMPT_WIZARD.md`.

## Code

| File | What it does |
|---|---|
| `agent.py` | uAgents chat-protocol agent (official NERDCONF shipmas-starter): instant acknowledgement, 15-second guard, calls the NAFDAC task |
| `nafdac_task.py` | Reads the chat message and writes the reply, including the genuine-number line |
| `greenbook.py` | Read-only live lookup in NAFDAC's Greenbook, with text cleaning |
| `checker.py` | Fixed rules that compare pack details with the official record |
| `web_api.py` | Public read-only `/api/check` API (rate-limited) and the web page |
| `serve.py` | Starts the API and the agent together on Railway |
| `fetch_users_ping.py` | Organisers' telemetry: hashes the sender on our server before posting |
| `web/src/` | Web checker: `App.jsx` (screens), `packReader.js` (reads the NAFDAC number, name and company from photos) |
| `web/dist/` | Production bundle, including the self-hosted text reader in `dist/ocr/` |
| `docs/judges.md` | 5-minute guide for judges |
| `test_nafdac.py`, `test_web_api.py`, `test_smoke.py` | 22 offline tests on real saved Greenbook rows, 6 API tests, and the organisers' smoke tests |

### Run it yourself

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   (then set your own AGENT_SEED)
python test_nafdac.py
python serve.py
```

## What's next

- **Creams, cosmetics and food.** NAFDAC keeps these in a separate non-drug register; connecting it would extend the same copied-number check beyond medicines.
- **Pharmacy intake.** Check a whole delivery in one go, with a saved record of each check.
- **More languages and voice**, starting with Yoruba, Hausa and Igbo.

## Honest limits

- **A perfect copy passes.** If a fake copies both the number and the exact product name, Authentick cannot tell. Only the pack's scratch-code check (where printed), a pharmacist or a lab test can.
- **NAFDAC's online Greenbook is incomplete.** A real, sealed Caliscon pack (A4-0499) is not in it, so "not in the online Greenbook" is shown as a reason to check another way, never as proof of a fake.
- **It confirms the registration, not the contents.** It cannot see expiry, storage damage or what is inside the pack.
- **It depends on the Greenbook being online.** If NAFDAC's site is down or slow, Authentick says it couldn't finish rather than guessing.
- **The scanner can misread** small, curved, shiny or blurry print. Every value is shown for the user to confirm, and a name that can't be confirmed against NAFDAC's register is labelled as a guess.
- **English and text only** for now: no voice and no local languages yet.
- **Users:** the Merry Shipmas platform counts ASI:One users; people using the web checker are not counted. Our own tests and peer reviewers are not users.

Built solo by @memphisc404 for NERDCONF Merry Shipmas 2026.

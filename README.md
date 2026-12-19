# Authentick

**Catch fake drugs that use a copied NAFDAC number.**

Authentick is a Fetch.ai agent on ASI:One. Send it the NAFDAC number and details printed on a medicine pack. It looks the number up live in NAFDAC's official Greenbook register and tells you whether the pack matches the product that number really belongs to.

- **Judges: check it in 5 minutes:** [docs/judges.md](docs/judges.md)
- **Use it on the web (no sign-in):** https://worker-production-4f78a131.up.railway.app
- **Open in ASI:One:** https://asi1.ai/ai/agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms
- **Try it in ASI:One:** `Talk to @authentick B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical`
- **Agent address:** `agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms`
- **Agentverse:** https://agentverse.ai/agents/details/agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms/profile

## Why someone hires Authentick

General chat can't do this job: it has no live access to NAFDAC's register, so it can't tell you whether the number on *your* pack belongs to *your* product. Authentick is a **Specialist Tool Agent** that calls a live external registry (NAFDAC's Greenbook) and returns a **verifiable result** with a link to the exact official record, in about 1 second of work and under 6 seconds end to end in ASI:One.

Who hires it: a patient or caregiver about to take a medicine, and a pharmacy or patent-medicine shop checking stock before selling it.

**30-second judge test:** open the ASI:One link above and send `B4-4561 Ibucap Cold & Flu Syrup`. Authentick should warn within seconds that B4-4561 is a real number registered to Flu-Cof Tablets by Vixa, not this product, and link the NAFDAC record.

## How it's different from asking ChatGPT or searching the Greenbook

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

## Honest limits

- **A perfect copy passes.** If a fake copies both the number and the exact product name, Authentick cannot tell. Only the pack's scratch-code check (where printed), a pharmacist or a lab test can.
- **NAFDAC's online Greenbook is incomplete.** A real, sealed Caliscon pack (A4-0499) is not in it. "Not in the online Greenbook" is therefore shown as a reason to check another way, never as proof of a fake.
- **It confirms the registration, not the contents.** It cannot see expiry, storage damage or what is inside the pack.
- **It depends on the Greenbook being online.** If NAFDAC's site is down or slow, Authentick says it couldn't finish rather than guessing (15-second guard).
- **The scanner can misread** small, curved, shiny or blurry print. Every value is shown for the user to confirm, and a name that can't be confirmed against NAFDAC's register is labelled as a guess.
- **English only, text only** for now: no voice and no local languages yet.
- **Users:** the Merry Shipmas platform counts ASI:One users; people using the web checker are not counted.

## The problem

Counterfeiters in Nigeria print a **real** NAFDAC number on fake packs, copied from a different, legitimate product. A number-only lookup says "registered", so the fake passes. NAFDAC itself warns about this: Public Alert No. 023/2026 reports counterfeit Proguanil carrying NRN 04-6433, which actually belongs to Feroglobin B12.

## What Authentick does

1. Reads the NAFDAC number, product name, company, strength and form from your message.
2. Queries NAFDAC's public Greenbook register live (no login, no API key).
3. Compares what is on your pack with the official record and replies with one of:
   - **Matches NAFDAC's record**
   - **Warning: details don't match** (the number is real but belongs to another product or company)
   - **Not found** in NAFDAC's register
4. Every reply links to the exact Greenbook record and describes what the genuine product looks like, so you can compare the physical pack.
5. On a warning it tells you what to do: show the pack to a licensed pharmacist and report it to NAFDAC (0800-162-3322, sf.alert@nafdac.gov.ng).

Authentick only reports what NAFDAC's register says. It does not give medical advice.

## Example

| You send | Authentick replies |
|---|---|
| `B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical` | Matches NAFDAC's record |
| `B4-4561 Ibucap Cold & Flu Syrup` | Warning: B4-4561 is registered to Flu-Cof Tablets by Vixa, not this product |
| `B4-6718` | Shows the registered product so you can compare your pack |

## Fetch.ai challenge requirements

| Requirement | Where to check |
|---|---|
| Valid agent1q address | `agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms` (Agentverse link above) |
| Direct ASI:One link + 1-line prompt | `@authentick` / `B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical` |
| At least 1 real task under 20 seconds | Live NAFDAC Greenbook lookup in `greenbook.py`; measured in ASI:One: reply in under 6 s, agent latency about 1 s |
| Telemetry via fetch_users_ping.py | `fetch_users_ping.py`, called from `agent.py` |
| Immediate ChatAcknowledgement + 15 s guard | `agent.py` (built on the official shipmas-starter) |

## Versions

**v4 (19 Dec 2026): scan the pack instead of typing**
- On a mismatch, Authentick now also says what the pack's product is really registered as ("NAFDAC registers Ibucap Cold & Flu Syrup as B4-6718, not B4-4561"), in the agent and on the web page. Idea borrowed from testing ChatGPT on the same question.
- Choose pack photos from the phone gallery (up to 3 at once), not only the camera.
- On a mismatch, Authentick now also says what the genuine product should carry ("NAFDAC registers Ibucap Cold & Flu Syrup as B4-6718, not B4-4561"). Idea borrowed from testing ChatGPT on the same pack. One extra live lookup, only on a name mismatch.
- Pick pack photos from the gallery (up to 3 at once) as well as the camera.
- Scanner upgraded with Shelled AI: reads sideways and faint photos, matches names despite OCR letter errors, and accepts "A4.4711" / "A44711". We tested Shelled's code on real packs and fixed 5 problems it had (see `web/SHELLED_SCANNER.md`), including batch numbers being read as NAFDAC numbers.
- Scan up to 3 sides of a pack (front for the name, the side with "NAFDAC Reg. No." for the number and company). The page merges what each side shows, then checks NAFDAC's register: if the registered name or company is printed anywhere on the pack, it uses NAFDAC's spelling. A fake with a copied number won't have the real product's name on its pack, so this can't hide a fake. Asked for in @jikala's review; tested on a real Avrocid pack (front + back): A4-4711, Avrocid and Avro Pharma Limited filled in automatically.
- Found with that real Avrocid pack: it says "Manufactured by SKG-Pharma Ltd. For: Avro Pharma Ltd." and NAFDAC registers the brand owner. A company difference alone (with the right product name) is now a caution, not a fake warning, and the scanner reads the company after "For:" / "Marketed by". A wrong product name still gets the red warning.
- From @swiftbotlabs' review: numbers typed as "B4 4561" or "B44561" now work in the agent and on the web page ("500mg" or "10 tablets" are never mistaken for a number).
- From @jikala's review: the agent's last line is now plain words ("Checked live on NAFDAC's Greenbook in 0.9 s") instead of a technical status line.
- The scanner no longer takes the product name from address lines or the strength from the ingredients list, and leaves a field empty rather than guess.
- "📷 Scan the pack": take or choose a photo of the pack and the page reads the NAFDAC number, brand name, company and form, then pre-fills the check. Typing the number off a small, curved pack was the hardest step for real users.
- The text is read on the phone (tesseract.js, served from our own domain), so the photo is never uploaded and no API key or paid service is needed.
- Every value read from the photo is shown for the user to confirm or fix before checking, and a mismatch found from a scan reminds the user to rule out a misread word first.
- Tested on a real pack (Caliscon antacid, NAFDAC Reg. No. A4-0499, DM Pharmaceuticals): number, brand and company read correctly in about 2 seconds.
- Found by that same real pack: A4-0499 is not in NAFDAC's online Greenbook at all (we searched the Greenbook by name too). So "not found" no longer says "do not use": it now says the Greenbook doesn't list every registered product, and points to the pack's scratch-code check or a pharmacist. Same change in the ASI:One agent and the web page.

**v3 (18 Dec 2026): a public web checker, built with Shelled AI**
- New no-sign-in web page at https://worker-production-4f78a131.up.railway.app: 3-step form, the same five results as the agent, tick-box safety checklist, NAFDAC call/email report buttons, recent checks, and share links (copy or WhatsApp) that re-run the check.
- Built in app.shelled.ai from our spec (code in `web/src`, Shelled's plan in `web/SHELLED_PROMPT_WIZARD.md`), served by the same Railway service as the agent.
- New read-only JSON API `/api/check?q=...` (`web_api.py`) so the page and the agent use the same rules.
- Answers @steven-3's review: the agent couldn't load inside the test frame; the web page can be opened by anyone.

**v2 (18 Dec 2026): peer feedback from @gaurav + fixes found by testing v1 in ASI:One**
- From @gaurav's review: the registration status (e.g. "Ongoing Renewal") now shows at the top, not under the details.
- From @gaurav's review: if you didn't send the strength, Authentick now asks for it directly ("What strength is printed on your pack?") with an example.
- From @gaurav's review: the safety checks are now a clear checklist (seal, expiry, look, licensed seller) instead of a plain sentence.
- "Talk to @authentick B4-6718" was read as a pack named "Talk to" and gave a false warning. @mentions and "Talk to / hi / check" are now ignored.
- "1 x 4&039;s" now reads "1 x 4's" (the register escapes some text twice).
- The genuine-product description no longer starts with a stray form word.
- Strengths are paired with their ingredients ("Paracetamol 325 mg, ...").
- A match now says exactly which details were compared, and which were not sent, instead of "every detail matches".
- Runs 24/7 on Railway (no longer on a laptop).

**v1 (18 Dec 2026):** first working agent on ASI:One with a live NAFDAC Greenbook lookup.

## Code

| File | What it does |
|---|---|
| `agent.py` | uAgents chat protocol agent (official NERDCONF shipmas-starter), calls the NAFDAC task |
| `nafdac_task.py` | Parses the chat message and writes the reply |
| `greenbook.py` | Read-only live lookup in NAFDAC's Greenbook |
| `checker.py` | Compares pack details with the official record |
| `web_api.py` | Public read-only check API + serves the web page |
| `web/src/packReader.js` | Finds the NAFDAC number, brand, company and form in text read from a photo |
| `web/` | Authentick web checker built with Shelled AI (`src/`) and its production bundle (`dist/`) |
| `test_nafdac.py` | 14 offline tests using two real Greenbook rows, including the v2 fixes |

## Run it yourself

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   (then set your own AGENT_SEED)
python test_nafdac.py
python agent.py
```

Built solo by @memphisc404 for NERDCONF Merry Shipmas 2026.

# Scanner v4: built with Shelled, tested on real packs

**Date:** 19 Dec 2026 · **Tool:** app.shelled.ai (project "Authentick Mobile-First React TypeScript Web", gpt-5.6-luna, agent mode)

## What we asked Shelled
Real-pack tests found 3 bugs in `web/src/packReader.js`: the product name was missed even with 3 photos (logo text read "Avroad" for "Avrocid"), the NAFDAC number was sometimes missed (sideways or blurry photos; dash read as dot, space or nothing), and not every field filled. We sent the whole file plus the brief and asked for `prepareImages`, `fuzzyFind`, `fillFromRegister` and a looser number reader.

## Where Shelled shone
- `prepareImages`: normal, rotated 90 and 270, and high-contrast copies of each photo.
- `fuzzyFind`: matches a word despite 1 or 2 OCR letter errors ("Avroad" finds "Avrocid").
- `fillFromRegister`: uses NAFDAC's spelling only for fields actually printed on the pack.
- Number reader accepts "A4.4711", "A4 4711" and "A44711".

## What broke, and how we fixed it (found by testing Shelled's file on real photos)
1. **Batch and phone numbers read as NAFDAC numbers** ("B32619" became "B3-2619"). That would look up the wrong product and show a false warning. Fix: a number without a dash is only trusted right after "NAFDAC Reg. No.".
2. **A barcode printed above the label won** on the Caliscon pack ("00042550" beat "A4-0499"). Fix: a number after the label scores higher than one before it.
3. **Misread prefixes accepted** on a sideways photo ("AD-4711"). Fix: prefixes must be letter+digit or two digits, so the next rotation is tried.
4. **Name and company didn't fill on the real Avrocid pack**: "Avrocid Suspension" is split across lines and the pack says "Ltd" where NAFDAC says "Limited". Fix: also match the first distinctive word.
5. **Every photo read 4 times** (too slow on a phone). Fix: the sideways and contrast passes only run when no photo has given a number, and one reader is shared by all photos (about 2.3 s per photo on a laptop, down from up to 5 passes per photo).
6. Shelled's own run said "Verification is blocked" (it could not test in its preview). All testing was done by us in a phone-sized headless browser.

## Results after the fixes
| Photos | Number | Name | Company |
|---|---|---|---|
| Avrocid front + back | A4-4711 | Avrocid Suspension | Avro Pharma Limited |
| Avrocid front + sideways back + back | A4-4711 | Avrocid Suspension | Avro Pharma Limited |
| Caliscon front | A4-0499 | guess, user asked to check (not in NAFDAC's Greenbook) | DM Pharmaceuticals Ltd |

Shelled's original file is kept unchanged in `web/shelled/packReader.shelled.js` for comparison.

# Scanner v4: built with Shelled, tested on real packs

**Date:** 19 Dec 2026 · **Tool:** app.shelled.ai (project "Authentick Mobile-First React TypeScript Web", agent mode)

## What we asked Shelled
Real-pack tests showed the camera scanner needed to read harder photos: product names in logo text, NAFDAC numbers on sideways or blurry photos, and every field filled where possible. We gave Shelled the whole `web/src/packReader.js` plus a brief, and asked for better image preparation, fuzzy name matching, register-based filling and a looser number reader.

## What Shelled built
- `prepareImages`: normal, rotated and high-contrast copies of each photo, so sideways and faint packs can be read.
- `fuzzyFind`: matches a word despite 1 or 2 OCR letter errors ("Avroad" finds "Avrocid").
- `fillFromRegister`: fills the name and company with NAFDAC's spelling, only for fields actually printed on the pack.
- A number reader that accepts the ways numbers really appear, such as "A4.4711", "A4 4711" and "A44711".

## How we used it
We integrated Shelled's module into the live web checker, then tuned it on real packs from Lagos pharmacies (for example, trusting the number printed right after "NAFDAC Reg. No." and running the extra photo passes only when needed, so it stays quick on a phone).

## Results on real packs
| Photos | Number | Name | Company |
|---|---|---|---|
| Avrocid front + back | A4-4711 | Avrocid Suspension | Avro Pharma Limited |
| Avrocid front + sideways back + back | A4-4711 | Avrocid Suspension | Avro Pharma Limited |
| Caliscon front | A4-0499 | left for the user to confirm (not in NAFDAC's online Greenbook) | DM Pharmaceuticals Ltd |

Shelled's original file is kept unchanged in `web/shelled/packReader.shelled.js`, and the share link of the Shelled build is in our private submission.

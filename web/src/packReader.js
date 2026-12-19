// Pull pack details out of text read from a photo (OCR).
// OCR is imperfect, so every value is shown to the user to confirm or edit before checking.

const NUMBER = /\b([A-Z0-9]{1,2})\s*[-–—]\s*([0-9OIlSB]{4,6})\b/g;
const COMPANY = /\b(ltd|limited|plc|pharma|pharmaceuticals?|industries|laborator(?:y|ies)|nig\.?)\b/i;
const FORMS = ['tablets', 'tablet', 'caplets', 'caplet', 'capsules', 'capsule', 'syrup', 'suspension', 'injection', 'cream', 'ointment', 'drops', 'gel', 'powder', 'solution'];
const STRENGTH = /\b\d+(?:\.\d+)?\s?(?:mg|mcg|iu)\b(?:\s?\/\s?\d*\s?ml)?/i;
const SKIP = /nafdac|reg\.?|brand|composition|contains|each|batch|mfg|exp|manufactured|customer|plot|layout|state|nigeria|keep|store|dosage|indications|scratch|pin|dial|verify/i;

const STOP = new Set(('brand antacid suspension tablets tablet capsules capsule syrup injection cream ointment drops '
  + 'nafdac composition contains each indications dosage directions warning store keep children reach daily times '
  + 'customer service line plot layout state nigeria industrial limited pharmaceuticals pharmaceutical pharma '
  + 'scratch here verify dial batch expiry manufactured made with only oral use adult adults child children '
  + 'trisilicate magnesium sodium bicarbonate carbonate paracetamol').split(' '));

const fixDigits = (s) => s.replace(/O/g, '0').replace(/[Il]/g, '1').replace(/S/g, '5').replace(/B/g, '8');

export function findNafdacNumber(text) {
  const up = (text || '').toUpperCase();
  const candidates = [];
  for (const m of up.matchAll(NUMBER)) {
    const prefix = m[1].replace(/O/g, '0');
    const digits = fixDigits(m[2]);
    if (!/^\d{4,6}$/.test(digits)) continue;
    // Prefer a number printed right after "NAFDAC" / "REG".
    const before = up.slice(Math.max(0, m.index - 40), m.index);
    const score = (/NAFDAC|REG/.test(before) ? 10 : 0) + (/^[A-Z]\d$|^\d\d$/.test(prefix) ? 2 : 0);
    candidates.push({ value: `${prefix}-${digits}`, score });
  }
  candidates.sort((a, b) => b.score - a.score);
  return candidates[0]?.value || '';
}

const clean = (s) => s.replace(/[^A-Za-z0-9&+\-'. ]/g, ' ').replace(/\s+/g, ' ').trim();

export function readPack(ocr) {
  // ocr: { text, lines: [{ text, height }] }
  const text = ocr.text || '';
  const lines = (ocr.lines || []).map((l) => ({ text: clean(l.text || ''), height: l.height || 0, confidence: l.confidence })).filter((l) => l.text);
  const number = findNafdacNumber(text);

  const companyLine = lines.find((l) => COMPANY.test(l.text) && !SKIP.test(l.text.replace(/pharmaceuticals?/i, '')));
  const company = companyLine ? companyLine.text.replace(/\s*(plot|address).*$/i, '').slice(0, 60) : '';

  // Name: brand names are printed big and usually in capitals. Score every word by line height,
  // OCR confidence and capitals, and skip common label words. The user confirms it on the next screen.
  let best = { word: '', score: 0 };
  for (const l of lines) {
    for (const raw of l.text.split(' ')) {
      const word = raw.replace(/^[^A-Za-z]+|[^A-Za-z0-9-]+$/g, '');
      if (!/^[A-Za-z][A-Za-z0-9-]{3,}$/.test(word) || !/[A-Za-z]{4,}/.test(word) || /\d-\d/.test(word) || STOP.has(word.toLowerCase()) || company.includes(word)) continue;
      const caps = word === word.toUpperCase();
      const score = l.height * (caps && word.length >= 5 ? 2 : 1) * ((l.confidence ?? 60) / 100 + 0.3);
      if (score > best.score) best = { word, score };
    }
  }
  const name = best.word && best.word === best.word.toUpperCase() ? best.word : best.word.charAt(0).toUpperCase() + best.word.slice(1);

  const lower = text.toLowerCase();
  const formWord = FORMS.find((f) => new RegExp(`\\b${f}\\b`).test(lower)) || '';
  const form = formWord.replace(/s$/, '').replace('caplet', 'tablet');
  const strengthMatch = text.match(STRENGTH);

  return { number, name, company, form, strength: strengthMatch ? strengthMatch[0].replace(/\s+/g, ' ') : '' };
}

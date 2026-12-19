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
  + 'trisilicate magnesium sodium bicarbonate carbonate paracetamol poco suspension flavour pineapple '
  + 'protect light medicines medicine below above shake bottle well before tightly closed keep reach adults teaspoonful '
  + 'teaspoonfuls taken between meals time period exceeding reduces protects gastric acid secretion hydroxide gel dried '
  + 'aluminium activated simethicone number expiry hours tablet tablets each contains directed physician symptoms persist '
  + 'consult doctor treatment valuable heartburn adsorbent indications warnings precautions side effects storage '
  + 'manufactured marketed distributed imported product products made').split(' '));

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

  // Prefer the brand owner NAFDAC registers ("For: Avro Pharma Ltd", "Marketed by ...") over the factory
  // ("Manufactured by SKG-Pharma Ltd"). Found with a real Avrocid pack.
  const companyLines = lines.filter((l) => COMPANY.test(l.text) && !SKIP.test(l.text.replace(/pharmaceuticals?|manufactured|nigeria/gi, '')));
  const holderLine = lines.find((l, i) => /^(for|marketed by|distributed by|imported by)\b/i.test(l.text) && COMPANY.test(l.text + ' ' + (lines[i + 1]?.text || '')));
  const companyLine = holderLine
    ? { text: COMPANY.test(holderLine.text) ? holderLine.text : lines[lines.indexOf(holderLine) + 1].text }
    : companyLines[0];
  const company = companyLine ? companyLine.text.replace(/^(for|marketed by|distributed by|imported by)\s*:?\s*/i, '').replace(/\s*(plot|address).*$/i, '').replace(/^(.*?\b(?:ltd|limited|plc)\b\.?).*$/i, '$1').slice(0, 60) : '';

  // Name: brand names are printed big and usually in capitals. Score every word by line height,
  // OCR confidence and capitals, and skip common label words. The user confirms it on the next screen.
  let best = { word: '', score: 0 };
  // Address lines are never the brand (found with a close Avrocid photo: "Isolo" from the address).
  const ADDRESS = /street|estate|road|\bway\b|plot|block|lagos|nigeria|ikeja|isolo|express|industrial|house|avenue|close|care line|manufactured|^for\b/i;
  for (const l of lines) {
    if (ADDRESS.test(l.text) || COMPANY.test(l.text)) continue;
    for (const raw of l.text.split(' ')) {
      const word = raw.replace(/^[^A-Za-z]+|[^A-Za-z0-9-]+$/g, '');
      if (!/^[A-Za-z][A-Za-z0-9-]{4,}$/.test(word) || !/[A-Za-z]{5,}/.test(word) || /\d-\d/.test(word) || STOP.has(word.toLowerCase()) || company.includes(word)) continue;
      const caps = word === word.toUpperCase();
      if (!caps && !/^[A-Z][a-z]/.test(word)) continue;
      const score = l.height * (caps && word.length >= 5 ? 2 : 1) * ((l.confidence ?? 60) / 100 + 0.3);
      if (score > best.score) best = { word, score };
    }
  }
  // Back-panel photos have no big brand line: if the winner isn't clearly bigger than normal text, leave the
  // name empty and ask the user, rather than guess a random word (found with an Avrocid back photo: "House").
  const heights = lines.map((l) => l.height).sort((a, b) => a - b);
  const median = heights[Math.floor(heights.length / 2)] || 0;
  const bestLine = lines.find((l) => l.text.includes(best.word));
  if (!bestLine || bestLine.height < median * 1.6) best = { word: '', score: 0 };
  const name = best.word && best.word === best.word.toUpperCase() ? best.word : best.word.charAt(0).toUpperCase() + best.word.slice(1);

  const big = [...lines].sort((a, b) => b.height - a.height).slice(0, 4).map((l) => l.text.toLowerCase()).join(' ');
  const formWord = FORMS.find((f) => new RegExp(`\\b${f}\\b`).test(big)) || '';
  const form = formWord.replace(/s$/, '').replace('caplet', 'tablet');
  // Strength only from the big front-panel text: back panels list every ingredient's amount ("100mg").
  const strengthMatch = big.match(STRENGTH);

  return { number, name, company, form, strength: strengthMatch ? strengthMatch[0].replace(/\s+/g, ' ') : '' };
}

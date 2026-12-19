// Browser helpers for extracting medicine-pack details from imperfect OCR.

const NUMBER = /\b([A-Z0-9]{1,2})\s*[-–—.\s]?\s*([0-9OIlSB]{4,6})\b/g;
const COMPANY = /\b(ltd|limited|plc|pharma|pharmaceuticals?|industries|laborator(?:y|ies)|nig\.?)\b/i;
const FORMS = ['tablets', 'tablet', 'caplets', 'caplet', 'capsules', 'capsule', 'syrup', 'suspension', 'injection', 'cream', 'ointment', 'drops', 'gel', 'powder', 'solution'];
const STRENGTH = /\b\d+(?:\.\d+)?\s?(?:mg|mcg|iu)\b(?:\s?\/\s?\d*\s?ml)?/i;
const SKIP = /nafdac|reg\.?|brand|composition|contains|each|batch|mfg|exp|manufactured|customer|plot|layout|state|nigeria|keep|store|dosage|indications|scratch|pin|dial|verify/i;
const STOP = new Set(('brand antacid suspension tablets tablet capsules capsule syrup injection cream ointment drops nafdac composition contains each indications dosage directions warning store keep children reach daily times customer service line plot layout state nigeria industrial limited pharmaceuticals pharmaceutical pharma scratch here verify dial batch expiry manufactured made with only oral use adult adults child children trisilicate magnesium sodium bicarbonate carbonate paracetamol poco suspension flavour pineapple protect light medicines medicine below above shake bottle well before tightly closed keep reach adults teaspoonful teaspoonfuls taken between meals time period exceeding reduces protects gastric acid secretion hydroxide gel dried aluminium activated simethicone number expiry hours tablet tablets each contains directed physician symptoms persist consult doctor treatment valuable heartburn adsorbent indications warnings precautions side effects storage manufactured marketed distributed imported product products made').split(' '));

const fixDigits = (value) => String(value).replace(/O/g, '0').replace(/[Il]/g, '1').replace(/S/g, '5').replace(/B/g, '8');
const clean = (value) => String(value || '').replace(/[^A-Za-z0-9&+\-'. ]/g, ' ').replace(/\s+/g, ' ').trim();

export function findNafdacNumber(text) {
  const up = String(text || '').toUpperCase();
  const candidates = [];
  for (const match of up.matchAll(NUMBER)) {
    const prefix = match[1].replace(/O/g, '0');
    const digits = fixDigits(match[2]);
    if (!/^\d{4,6}$/.test(digits)) continue;
    const before = up.slice(Math.max(0, match.index - 48), match.index);
    const after = up.slice(match.index + match[0].length, match.index + match[0].length + 12);
    // The number is printed AFTER "NAFDAC Reg. No."; a barcode printed just above the label must not win.
    const labelBefore = /NAFDAC|REG/.test(before);
    const nearLabel = labelBefore || /NAFDAC|REG/.test(after);
    const plausiblePrefix = /^[A-Z]\d$|^\d\d$/.test(prefix);
    // Fix after testing Shelled's version: without a dash, only trust it next to "NAFDAC" / "Reg".
    // Otherwise batch numbers ("B32619") and phone numbers were read as NAFDAC numbers.
    const hasDash = /[-–—]/.test(match[0]);
    if (!hasDash && !(labelBefore && plausiblePrefix)) continue;
    // Real prefixes are letter+digit (A4, B4) or two digits (04). "AD-4711" is a misread 4, so try another pass.
    if (!plausiblePrefix) continue;
    candidates.push({ value: `${prefix}-${digits}`, score: (labelBefore ? 10 : nearLabel ? 3 : 0) + (hasDash ? 5 : 0) + (plausiblePrefix ? 2 : 0) });
  }
  candidates.sort((a, b) => b.score - a.score);
  return candidates[0]?.value || '';
}

// Resize a file into normal, rotated, and high-contrast OCR canvases (max 1600px).
export async function prepareImages(file) {
  if (!file) throw new TypeError('An image file is required.');
  const source = typeof createImageBitmap === 'function'
    ? await createImageBitmap(file)
    : await loadImage(file);
  const max = 1600;
  const scale = Math.min(1, max / Math.max(source.width, source.height));
  const width = Math.max(1, Math.round(source.width * scale));
  const height = Math.max(1, Math.round(source.height * scale));
  const makeCanvas = (angle, grayscale) => {
    const rotated = angle === 90 || angle === 270;
    const canvas = document.createElement('canvas');
    canvas.width = rotated ? height : width;
    canvas.height = rotated ? width : height;
    const context = canvas.getContext('2d', { willReadFrequently: grayscale });
    context.save();
    context.translate(canvas.width / 2, canvas.height / 2);
    context.rotate(angle * Math.PI / 180);
    context.drawImage(source, -width / 2, -height / 2, width, height);
    context.restore();
    if (grayscale) applyHighContrast(context, canvas.width, canvas.height);
    return canvas;
  };
  const images = [makeCanvas(0, false), makeCanvas(90, false), makeCanvas(270, false), makeCanvas(0, true)];
  if (typeof source.close === 'function') source.close();
  return images;
}

function loadImage(file) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => { URL.revokeObjectURL(image.src); resolve(image); };
    image.onerror = () => { URL.revokeObjectURL(image.src); reject(new Error('Could not read the image.')); };
    image.src = URL.createObjectURL(file);
  });
}

function applyHighContrast(context, width, height) {
  const pixels = context.getImageData(0, 0, width, height);
  for (let i = 0; i < pixels.data.length; i += 4) {
    const luminance = 0.299 * pixels.data[i] + 0.587 * pixels.data[i + 1] + 0.114 * pixels.data[i + 2];
    const value = luminance > 150 ? 255 : 0;
    pixels.data[i] = value;
    pixels.data[i + 1] = value;
    pixels.data[i + 2] = value;
  }
  context.putImageData(pixels, 0, 0);
}

function editDistance(left, right, limit = 2) {
  if (Math.abs(left.length - right.length) > limit) return limit + 1;
  let previous = Array.from({ length: right.length + 1 }, (_, index) => index);
  for (let row = 1; row <= left.length; row += 1) {
    const current = [row];
    let minimum = current[0];
    for (let column = 1; column <= right.length; column += 1) {
      const cost = left[row - 1] === right[column - 1] ? 0 : 1;
      current[column] = Math.min(current[column - 1] + 1, previous[column] + 1, previous[column - 1] + cost);
      minimum = Math.min(minimum, current[column]);
    }
    if (minimum > limit) return minimum;
    previous = current;
  }
  return previous[right.length];
}

// Match a value across OCR spacing and allow one or two letter errors.
export function fuzzyFind(packText, word) {
  const targetTokens = String(word || '').toLowerCase().match(/[a-z0-9]+/g) || [];
  const target = targetTokens.join('');
  if (!target) return false;
  const tokens = String(packText || '').toLowerCase().match(/[a-z0-9]+/g) || [];
  const limit = target.length >= 6 ? 2 : 1;
  for (let start = 0; start < tokens.length; start += 1) {
    for (let count = 1; count <= targetTokens.length + 1 && start + count <= tokens.length; count += 1) {
      if (editDistance(tokens.slice(start, start + count).join(''), target, limit) <= limit) return true;
    }
  }
  return false;
}

// Only copy register spelling when the pack OCR contains that field already.
export function fillFromRegister(merged, record) {
  const result = { ...(merged || {}) };
  const text = merged?.text || '';
  const fields = [
    ['name', 'product'],
    ['company', 'manufacturer'],
    ['strength', 'strength'],
    ['form', 'form'],
    ['pack_size', 'pack_size'],
  ];
  for (const [target, source] of fields) {
    const value = record?.[source];
    if (!value) continue;
    // Fix after testing on a real Avrocid pack: "Avrocid Suspension" is split across lines and the pack says
    // "Ltd" where NAFDAC says "Limited", so for name and company also accept the first distinctive word.
    const key = (target === 'name' || target === 'company')
      ? (String(value).match(/[A-Za-z][A-Za-z-]{3,}/) || [''])[0] : '';
    if (fuzzyFind(text, value) || (key && fuzzyFind(text, key))) result[target] = value;
  }
  return result;
}

export function readPack(ocr) {
  const text = ocr?.text || '';
  const lines = (ocr?.lines || []).map((line) => ({
    text: clean(line.text), height: line.height || 0, confidence: line.confidence,
  })).filter((line) => line.text);
  const number = findNafdacNumber(text);
  const companyLines = lines.filter((line) => COMPANY.test(line.text) && !SKIP.test(line.text.replace(/pharmaceuticals?|manufactured|nigeria/gi, '')));
  const holderLine = lines.find((line, index) => /^(for|marketed by|distributed by|imported by)\b/i.test(line.text) && COMPANY.test(`${line.text} ${lines[index + 1]?.text || ''}`));
  const companyLine = holderLine
    ? { text: COMPANY.test(holderLine.text) ? holderLine.text : lines[lines.indexOf(holderLine) + 1].text }
    : companyLines[0];
  const company = companyLine ? companyLine.text.replace(/^(for|marketed by|distributed by|imported by)\s*:?\s*/i, '').replace(/\s*(plot|address).*$/i, '').replace(/^(.*?\b(?:ltd|limited|plc)\b\.?).*$/i, '$1').slice(0, 60) : '';

  let best = { word: '', score: 0 };
  const address = /street|estate|road|\bway\b|plot|block|lagos|nigeria|ikeja|isolo|express|industrial|house|avenue|close|care line|manufactured|^for\b/i;
  for (const line of lines) {
    if (address.test(line.text) || COMPANY.test(line.text)) continue;
    for (const raw of line.text.split(' ')) {
      const word = raw.replace(/^[^A-Za-z]+|[^A-Za-z0-9-]+$/g, '');
      if (!/^[A-Za-z][A-Za-z0-9-]{4,}$/.test(word) || !/[A-Za-z]{5,}/.test(word) || /\d-\d/.test(word) || STOP.has(word.toLowerCase()) || company.toLowerCase().includes(word.toLowerCase())) continue;
      const caps = word === word.toUpperCase();
      if (!caps && !/^[A-Z][a-z]/.test(word)) continue;
      const score = line.height * (caps && word.length >= 5 ? 2 : 1) * ((line.confidence ?? 60) / 100 + 0.3);
      if (score > best.score) best = { word, score };
    }
  }
  const heights = lines.map((line) => line.height).sort((a, b) => a - b);
  const median = heights[Math.floor(heights.length / 2)] || 0;
  const bestLine = lines.find((line) => line.text.includes(best.word));
  if (!bestLine || bestLine.height < median * 1.6) best = { word: '', score: 0 };
  const name = best.word ? (best.word === best.word.toUpperCase() ? best.word : `${best.word[0].toUpperCase()}${best.word.slice(1)}`) : '';
  const big = [...lines].sort((a, b) => b.height - a.height).slice(0, 4).map((line) => line.text.toLowerCase()).join(' ');
  const formWord = FORMS.find((form) => new RegExp(`\\b${form}\\b`).test(big)) || '';
  const form = formWord.replace(/s$/, '').replace('caplet', 'tablet');
  const strengthMatch = big.match(STRENGTH);
  return { number, name, company, form, strength: strengthMatch ? strengthMatch[0].replace(/\s+/g, ' ') : '' };
}

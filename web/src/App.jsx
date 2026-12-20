import { useEffect, useMemo, useState } from 'react';
import './App.css';
import { readPack, prepareImages, findNafdacNumber, fillFromRegister } from './packReader.js';

const API_URL = 'https://worker-production-4f78a131.up.railway.app/api/check';
const FORMAT = /^[A-Za-z0-9]{1,2}-\d{3,6}$/;
const CHECKS = [
  ['seal', 'Seal is unbroken'],
  ['expiry', 'Expiry date has not passed'],
  ['appearance', 'Pack looks like the description'],
  ['pharmacy', 'Bought from a licensed pharmacy'],
];
const examples = [
  { label: 'Flu-Cof Tablets', detail: 'B4-4561 · Vixa Pharmaceutical', values: { number: 'B4-4561', name: 'Flu-Cof Tablets', company: 'Vixa Pharmaceutical', form: 'tablet' } },
  { label: 'Ibucap Cold & Flu Syrup', detail: 'B4-4561 · copied number example', values: { number: 'B4-4561', name: 'Ibucap Cold & Flu Syrup', company: '', form: 'syrup' } },
  { label: 'A number only', detail: 'B4-6718 · compare the official record', values: { number: 'B4-6718', name: '', company: '', form: '' } },
];

function buildQuery(values) {
  const name = (values.name || '').trim();
  const form = values.form && !name.toLowerCase().includes(values.form.toLowerCase()) ? values.form : '';
  return [values.number, name, values.strength, form, values.company ? `by ${values.company}` : ''].filter(Boolean).join(' ').slice(0, 300);
}

const HISTORY_KEY = 'authentick-history';

function readHistory() {
  try { return JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]'); } catch { return []; }
}

function saveHistory(entry) {
  const next = [entry, ...readHistory().filter((item) => item.query !== entry.query)].slice(0, 5);
  localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
  return next;
}

// ---- v4: scan the pack (text is read on the phone; the photo is never uploaded) ----
const OCR_BASE = `${window.location.origin}/ocr`;

function loadTesseract() {
  if (window.Tesseract) return Promise.resolve(window.Tesseract);
  return new Promise((resolve, reject) => {
    const tag = document.createElement('script');
    tag.src = `${OCR_BASE}/tesseract.min.js`;
    tag.onload = () => resolve(window.Tesseract);
    tag.onerror = () => reject(new Error('Could not load the scanner. Check your connection and try again.'));
    document.head.appendChild(tag);
  });
}

async function shrinkImage(file, max = 1600) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((resolve, reject) => { const i = new Image(); i.onload = () => resolve(i); i.onerror = reject; i.src = url; });
    const scale = Math.min(1, max / Math.max(img.width, img.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(img.width * scale); canvas.height = Math.round(img.height * scale);
    canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
    return canvas;
  } finally { URL.revokeObjectURL(url); }
}

// One reader for every photo: starting it once saves about a second per photo.
let workerPromise = null;
let progressHandler = () => {};
async function getWorker() {
  if (!workerPromise) {
    workerPromise = loadTesseract().then((Tesseract) => Tesseract.createWorker('eng', 1, {
      workerPath: `${OCR_BASE}/worker.min.js`, corePath: `${OCR_BASE}/`, langPath: `${OCR_BASE}/lang`, gzip: true,
      logger: (m) => { if (m.status === 'recognizing text') progressHandler(Math.round(m.progress * 100)); },
    })).catch((err) => { workerPromise = null; throw err; });
  }
  return workerPromise;
}

// Extra passes for sideways or faint photos. Only run when no photo has given a number yet.
async function hardRead(file) {
  const worker = await getWorker();
  const [, rot90, rot270, contrast] = await prepareImages(file);
  let text = '';
  for (const canvas of [rot90, rot270, contrast]) {
    const extra = await worker.recognize(canvas);
    text += `\n${extra.data.text || ''}`;
    const number = findNafdacNumber(extra.data.text);
    if (number) return { number, text };
  }
  return { number: '', text };
}

async function scanPack(file, onProgress) {
  progressHandler = onProgress;
  const worker = await getWorker();
  {
    // Normal read first, plus a small pass for big logo lettering.
    const image = await shrinkImage(file);
    const { data } = await worker.recognize(image, {}, { blocks: true });
    const lines = [];
    for (const b of data.blocks || []) for (const p of b.paragraphs || []) for (const l of p.lines || []) lines.push({ text: l.text, height: l.bbox.y1 - l.bbox.y0, confidence: l.confidence });
    const small = await worker.recognize(await shrinkImage(file, 800));
    const found = readPack({ text: data.text, lines });
    let text = `${data.text || ''}\n${small.data.text || ''}`;
    return { ...found, text };
  }
}

// v4e: up to 3 photos per pack. Each side adds what it can; the side with "NAFDAC Reg. No." usually
// gives the number and company, the front gives the name.
const MAX_PHOTOS = 3;

function mergeScans(found) {
  const pick = (key) => (found.find((f) => f.number && f[key]) || found.find((f) => f[key]) || {})[key] || '';
  return { number: pick('number'), name: pick('name'), company: pick('company'), strength: pick('strength'), form: pick('form'),
    text: found.map((f) => f.text).join('\n') };
}

// When NAFDAC's registered name or company is actually printed on the pack, use NAFDAC's spelling.
// A copied number on a different product won't have the registered name on its pack, so this can't hide a fake.
async function confirmFromRegister(merged) {
  const out = { number: merged.number, name: merged.name, company: merged.company, strength: merged.strength, form: merged.form };
  const confirmed = [];
  try {
    const response = await fetch(`${API_URL}?q=${encodeURIComponent(merged.number)}`);
    const record = response.ok ? (await response.json()).record : null;
    if (!record) return { values: out, confirmed };
    // Shelled's fillFromRegister: use NAFDAC's spelling only for fields actually printed on the pack.
    const filled = fillFromRegister(merged, record);
    for (const key of ['name', 'company', 'strength', 'form']) {
      if (filled[key] && filled[key] === record[{ name: 'product', company: 'manufacturer' }[key] || key]) {
        out[key] = key === 'form' ? filled[key].toLowerCase() : filled[key];
        confirmed.push(key);
      }
    }
  } catch { /* offline or slow: keep what the photos gave */ }
  return { values: out, confirmed };
}

function App() {
  const [screen, setScreen] = useState('start');
  const [step, setStep] = useState(1);
  const [values, setValues] = useState({ number: '', name: '', company: '', strength: '', form: '' });
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [requestError, setRequestError] = useState('');
  const [checked, setChecked] = useState({});
  const [extraStrength, setExtraStrength] = useState('');
  const [history, setHistory] = useState(() => readHistory());
  const [scan, setScan] = useState({ status: 'idle', progress: 0, message: '', preview: '' });
  const [scanned, setScanned] = useState(false);
  const [photos, setPhotos] = useState([]);
  const [confirmedFields, setConfirmedFields] = useState([]);

  const allChecked = CHECKS.every(([key]) => checked[key]);
  const query = useMemo(() => buildQuery({ ...values, strength: values.strength || extraStrength }), [values, extraStrength]);

  const chooseExample = (example) => {
    setValues({ number: '', name: '', company: '', strength: '', form: '', ...example.values });
    setResult(null); setError(''); setScreen('form'); setStep(1);
  };

  const start = () => { setScanned(false); setScreen('form'); setStep(1); setError(''); };
  const update = (key, value) => setValues((current) => ({ ...current, [key]: value }));

  const startScan = () => { photos.forEach((p) => URL.revokeObjectURL(p.url)); setPhotos([]); setScreen('scan'); setScan({ status: 'idle', progress: 0, message: '', preview: '' }); };
  const onPhoto = async (event) => {
    // Camera gives one photo; the gallery can give several (up to the 3-photo limit).
    const files = Array.from(event.target.files || []).slice(0, MAX_PHOTOS - photos.length);
    event.target.value = '';
    for (const file of files) {
      const url = URL.createObjectURL(file);
      setScan({ status: 'reading', progress: 0, message: '', preview: '' });
      try {
        const found = await scanPack(file, (progress) => setScan((s) => ({ ...s, progress })));
        setPhotos((current) => current.length >= MAX_PHOTOS ? current : [...current, { url, found, file }]);
      } catch (err) {
        URL.revokeObjectURL(url);
        setScan({ status: 'missed', progress: 0, message: err.message || 'The scan failed. Try again or type the details.', preview: '' });
        return;
      }
    }
    setScan({ status: 'idle', progress: 0, message: '', preview: '' });
  };
  const removePhoto = (index) => setPhotos((current) => { URL.revokeObjectURL(current[index].url); return current.filter((_, i) => i !== index); });
  const merged = useMemo(() => mergeScans(photos.map((p) => p.found)), [photos]);
  const useScan = async () => {
    let scanMerged = merged;
    if (!scanMerged.number) {
      // No number yet: try the photos again sideways and with more contrast (Shelled's prepareImages).
      setScan({ status: 'confirming', progress: 0, message: 'retry', preview: '' });
      for (const p of photos) {
        try {
          const extra = await hardRead(p.file);
          if (extra.number) { scanMerged = { ...scanMerged, number: extra.number, text: `${scanMerged.text}\n${extra.text}` }; break; }
        } catch { /* keep trying the next photo */ }
      }
    }
    if (!scanMerged.number) {
      setScan({ status: 'missed', progress: 0, preview: '', message: "We couldn't find a NAFDAC number yet. Add a close photo of the side that says \"NAFDAC Reg. No.\", in good light." });
      return;
    }
    setScan({ status: 'confirming', progress: 0, message: '', preview: '' });
    const { values: filled, confirmed } = await confirmFromRegister(scanMerged);
    setValues(filled); setConfirmedFields(confirmed);
    setScan({ status: 'idle', progress: 0, message: '', preview: '' });
    setScanned(true); setError(''); setStep(1); setScreen('form');
  };

  const runCheck = async (nextQuery = query) => {
    setScreen('checking'); setRequestError(''); setResult(null); setChecked({});
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 20000);
    try {
      const response = await fetch(`${API_URL}?q=${encodeURIComponent(nextQuery)}`, { signal: controller.signal });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || 'The register is temporarily unavailable.');
      setResult(data); setScreen('result');
      const entry = { number: values.number || nextQuery.split(' ')[0], name: values.name || nextQuery.replace(values.number, '').trim(), verdict: data.verdict || 'NEED_DETAILS', time: new Date().toISOString(), query: nextQuery };
      setHistory(saveHistory(entry));
    } catch (err) {
      setRequestError(err.name === 'AbortError' ? 'The check took too long. Please try again.' : navigator.onLine === false ? 'You appear to be offline. Reconnect and try again.' : err.message || 'Could not reach the register.');
      setScreen('error');
    } finally { window.clearTimeout(timeout); }
  };

  useEffect(() => {
    const sharedQuery = new URLSearchParams(window.location.search).get('q');
    if (sharedQuery) runCheck(sharedQuery);
  }, []);

  const next = () => {
    if (step === 1) {
      // Accept how people type it: "B4 4561" or "B44561" becomes B4-4561 (review by @swiftbotlabs).
      const typed = values.number.trim().toUpperCase().replace(/^([A-Z]\d|\d{2})\s?(\d{4,5})$/, '$1-$2').replace(/\s*-\s*/, '-');
      if (typed !== values.number) update('number', typed);
      if (!FORMAT.test(typed)) { setError('Enter a NAFDAC number like B4-4561 or 04-6433.'); return; }
    }
    setError('');
    if (step < 3) setStep(step + 1); else runCheck();
  };
  const toggleCheck = (key) => setChecked((current) => ({ ...current, [key]: !current[key] }));
  const reset = () => { setScanned(false); setScreen('start'); setStep(1); setResult(null); setError(''); setRequestError(''); setChecked({}); setExtraStrength(''); setHistory(readHistory()); };
  const rerunHistory = (item) => { setValues((current) => ({ ...current, number: item.number || '', name: item.name || '' })); runCheck(item.query || `${item.number} ${item.name}`.trim()); };
  const clearHistory = () => { localStorage.removeItem(HISTORY_KEY); setHistory([]); };

  return <div className="app-shell">
    <header className="topbar"><button className="brand" onClick={reset} aria-label="Authentick home"><span className="brand-mark">✓</span> authentick</button><span className="country">Nigeria’s medicine check</span></header>
    <main>
      {screen === 'start' && <section className="hero page-section">
        <div className="eyebrow">A safer way to check</div><h1>Is your medicine real?</h1>
        <p className="hero-copy">Fake medicines often carry a real NAFDAC number copied from another product. Scan or type your pack, and Authentick checks it against NAFDAC’s official register in seconds.</p>
        <button className="primary full" onClick={startScan}>📷 Scan the pack <span>→</span></button>
        <button className="secondary full scan-button" onClick={start}>Type the details instead</button>
        <div className="trust-note"><span>◉</span><div><strong>Connected to NAFDAC’s register</strong><br /><small>Read-only checks. No login or personal details needed.</small></div></div>
        <div className="examples"><h2>Try an example</h2><p className="muted">Tap one to see how the check works.</p>{examples.map((item) => <button className="example" key={item.label} onClick={() => chooseExample(item)}><span><strong>{item.label}</strong><small>{item.detail}</small></span><span className="arrow">›</span></button>)}</div>
        <div className="history"><div className="section-heading"><div><h2>Recent checks</h2><p className="muted">Tap a check to run it again.</p></div>{history.length > 0 && <button className="text-button" onClick={clearHistory}>Clear history</button>}</div>{history.length === 0 ? <p className="empty-history">No checks yet.</p> : history.map((item) => <button className="history-item" key={`${item.query}-${item.time}`} onClick={() => rerunHistory(item)}><span><strong>{item.number || item.query}</strong><small>{item.name || 'Number only'} · {item.verdict.replace('_', ' ')}</small></span><time>{new Date(item.time).toLocaleDateString()}</time></button>)}</div>
        <p className="chat-link"><a href="https://asi1.ai/ai/agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms" target="_blank" rel="noreferrer">Prefer chat? Ask @authentick on ASI:One</a></p>
       </section>}

      {screen === 'scan' && <section className="form-section page-section">
        <button className="back-link" onClick={() => setScreen('start')}>← Back</button>
        <div className="form-card"><h1>Scan the pack</h1>
          <p className="muted">Snap up to 3 sides of the pack: the <strong>front</strong> (product name) and the side with <strong>NAFDAC Reg. No.</strong> Your photos stay on your phone: the text is read right here.</p>
          {photos.length > 0 && <div className="scan-photos">{photos.map((p, i) => <div className="scan-thumb" key={p.url}><img src={p.url} alt={`Pack photo ${i + 1}`} /><button className="scan-remove" onClick={() => removePhoto(i)} aria-label={`Remove photo ${i + 1}`}>×</button><small>{[p.found.number, p.found.name, p.found.company].filter(Boolean).join(' · ') || 'No number on this side'}</small></div>)}</div>}
          {photos.length > 0 && <div className="scan-found"><strong>Found so far</strong><span>NAFDAC number: {merged.number || '—'}</span><span>Name: {merged.name || 'matched with NAFDAC next'}</span><span>Company: {merged.company || '—'}</span></div>}
          {scan.status === 'reading' && <div className="scan-progress"><div className="loader small" /><p>Reading photo {photos.length + 1}… {scan.progress ? `${scan.progress}%` : '(first scan downloads the reader, about 7 MB)'}</p></div>}
          {scan.status === 'confirming' && <div className="scan-progress"><div className="loader small" /><p>{scan.message === 'retry' ? 'Looking for the NAFDAC number again (turning the photos)…' : 'Comparing your pack with NAFDAC’s register…'}</p></div>}
          {scan.status === 'missed' && <div className="field-error" role="alert">{scan.message}</div>}
          {photos.length < MAX_PHOTOS && <>
            <label className={`${photos.length ? 'secondary' : 'primary'} full photo-button`} aria-disabled={scan.status === 'reading' || scan.status === 'confirming'}>
              <input type="file" accept="image/*" capture="environment" onChange={onPhoto} disabled={scan.status === 'reading' || scan.status === 'confirming'} style={{ display: 'none' }} />
              {photos.length === 0 ? '📷 Take a photo' : `📷 Take another side (${photos.length}/${MAX_PHOTOS})`}
            </label>
            <label className="secondary full photo-button gallery-button" aria-disabled={scan.status === 'reading' || scan.status === 'confirming'}>
              <input type="file" accept="image/*" multiple onChange={onPhoto} disabled={scan.status === 'reading' || scan.status === 'confirming'} style={{ display: 'none' }} />
              🖼️ Choose from gallery
            </label>
          </>}
          {photos.length > 0 && <button className="primary full scan-use" onClick={useScan} disabled={scan.status === 'reading' || scan.status === 'confirming'}>Use these details →</button>}
          <button className="text-button" onClick={start}>Type the details instead</button>
        </div>
      </section>}

      {screen === 'form' && <section className="form-section page-section">
        <button className="back-link" onClick={() => step > 1 ? setStep(step - 1) : setScreen('start')}>← Back</button>
        <div className="step-meta">STEP {step} OF 3 <span>{step === 1 ? 'The number' : step === 2 ? 'The name' : 'More details'}</span></div>
        <div className="progress"><span style={{ width: `${step * 33.33}%` }} /></div>
        {scanned && <div className="notice scan-notice">📷 Read from your photos{confirmedFields.length ? ` (the ${confirmedFields.length > 1 ? `${confirmedFields.slice(0, -1).join(', ')} and ${confirmedFields.at(-1)}` : confirmedFields[0]} on your pack match NAFDAC’s record)` : ''}. {values.name && !confirmedFields.includes('name') ? ' The product name is our best guess from the photo: check it carefully.' : ''} Check each box matches the pack, fix anything that's wrong, and type in anything left empty.</div>}
        {step === 1 && <div className="form-card"><h1>Find the NAFDAC number</h1><p className="muted">It is usually printed on the front or back of the pack.</p><label>NAFDAC number <em>Required</em><input autoFocus maxLength={300} value={values.number} onChange={(e) => update('number', e.target.value.toUpperCase())} placeholder="e.g. B4-4561" aria-describedby="number-hint" /></label>{error && <div className="field-error" role="alert">{error}</div>}<p className="hint" id="number-hint">ⓘ Look for “NAFDAC Reg. No.” followed by letters, numbers and a dash.</p></div>}
        {step === 2 && <div className="form-card"><h1>What is the product called?</h1><p className="muted">Type the name exactly as printed on the pack.</p><label>Product name <span>Recommended</span><input autoFocus maxLength={300} value={values.name} onChange={(e) => update('name', e.target.value)} placeholder="e.g. Flu-Cof Tablets" /></label><p className="hint">You can skip this if the name is hard to read.</p></div>}
        {step === 3 && <div className="form-card"><h1>Add more pack details</h1><p className="muted">These help us spot a copied number. Every field is optional.</p><label>Company / manufacturer<input autoFocus maxLength={300} value={values.company} onChange={(e) => update('company', e.target.value)} placeholder="e.g. Vixa Pharmaceutical" /></label><label>Strength<input maxLength={300} value={values.strength} onChange={(e) => update('strength', e.target.value)} placeholder="e.g. 325 mg" /></label><label>Form<select value={values.form} onChange={(e) => update('form', e.target.value)}><option value="">Choose one</option><option value="tablet">Tablet</option><option value="syrup">Syrup</option><option value="suspension">Suspension</option><option value="capsule">Capsule</option><option value="injection">Injection</option><option value="cream">Cream</option><option value="other">Other</option></select></label></div>}
        <div className="form-actions"><button className="primary" onClick={next}>{step === 3 ? 'Check this pack' : 'Continue'} <span>→</span></button>{step === 3 && <button className="text-button" onClick={() => runCheck()}>Skip and check number only</button>}</div>
      </section>}

      {screen === 'checking' && <section className="status-section page-section"><div className="loader" /><div className="eyebrow">Please wait</div><h1>Checking NAFDAC’s official register...</h1><p className="muted">We’re comparing the number with the details you entered.</p></section>}
      {screen === 'error' && <section className="status-section page-section"><div className="error-icon">!</div><h1>We couldn’t complete the check</h1><p className="notice error-notice">{requestError}</p><button className="primary full" onClick={() => runCheck()}>Try again</button><button className="text-button" onClick={() => setScreen('form')}>Edit pack details</button></section>}
      {screen === 'result' && result && <Result scanned={scanned} result={result} values={values} query={query} checked={checked} allChecked={allChecked} toggleCheck={toggleCheck} extraStrength={extraStrength} setExtraStrength={setExtraStrength} runCheck={runCheck} reset={reset} />}
    </main>
    <footer><span>Authentick</span> · For safety, always ask a pharmacist if you are unsure. · <a href="https://github.com/investor567768/authentick" target="_blank" rel="noreferrer">Open source on GitHub</a></footer>
  </div>;
}

function Result({ scanned, result, values, query, checked, allChecked, toggleCheck, extraStrength, setExtraStrength, runCheck, reset }) {
  const [shareStatus, setShareStatus] = useState('');
  const verdict = result.verdict || 'NEED_DETAILS';
  const tone = verdict === 'MATCH' ? 'success' : verdict === 'MISMATCH' ? 'danger' : (verdict === 'NOT_FOUND' || verdict === 'CHECK') ? 'warning' : 'neutral';
  const headline = { MATCH: 'Matches NAFDAC’s record', MISMATCH: 'Warning: details don’t match', NOT_FOUND: 'Not in NAFDAC’s online Greenbook', NUMBER_ONLY: 'Compare your pack', NEED_DETAILS: 'We need the number again', NON_DRUG: 'Authentick checks medicines for now', CHECK: 'Check the spelling on the pack' }[verdict] || result.title;
  const record = result.record;
  const number = values.number || result.pack?.nafdac_number || record?.nafdac_number || '';
  const summary = verdict === 'MISMATCH' ? `${number} is a real NAFDAC number, but it belongs to a different product.` : verdict === 'MATCH' ? `${number} matches the registered product details.` : verdict === 'NUMBER_ONLY' ? 'This number is registered. Add the product name on your pack to compare it.' : verdict === 'CHECK' ? `The name you entered is close to, but not the same as, the product NAFDAC registers as ${number}: ${record?.product || ''}.` : verdict === 'NON_DRUG' ? 'Cosmetics and food are next. NAFDAC keeps those in a separate list, so we can’t tell you if this one is registered.' : verdict === 'NOT_FOUND' ? `${number} isn’t listed in NAFDAC’s online Greenbook. That alone doesn’t prove it’s fake: the Greenbook doesn’t list every registered product yet.` : 'Add more pack details so we can compare this medicine.';
  const report = encodeURIComponent(`Authentick report\nNAFDAC number: ${number}\nProduct: ${values.name}\nCompany: ${values.company}\nResult: ${headline}`);
  const shareUrl = `${window.location.origin}${window.location.pathname}?q=${encodeURIComponent(query)}`;
  const shareText = `Authentick result for ${query}: ${headline} ${shareUrl}`;
  const shareResult = async () => { try { await navigator.clipboard.writeText(shareUrl); setShareStatus('Link copied.'); } catch { setShareStatus('Copy unavailable — use the WhatsApp link instead.'); } };
  return <section className="result-section page-section"><button className="back-link" onClick={reset}>← Start a new check</button><div className={`result-banner ${tone}`}><div className="result-symbol">{tone === 'success' ? '✓' : tone === 'danger' ? '!' : tone === 'warning' ? '!' : 'i'}</div><div><div className="eyebrow">{verdict === 'NON_DRUG' ? 'MEDICINES ONLY' : verdict.replace('_', ' ')}</div><h1>{headline}</h1><p>{summary}</p></div></div>
     {verdict === 'MISMATCH' && scanned && <div className="notice scan-notice">📷 These details were read from your photo. If a word was misread, go back, correct it and check again before you worry.</div>}
     {verdict === 'MISMATCH' && <div className="urgent"><strong>Do not use until a pharmacist checks it.</strong>{(result.problems || []).map((problem) => <div key={problem}>• {problem}</div>)}</div>}
     {verdict === 'MISMATCH' && (result.genuine || []).length > 0 && <div className="notice genuine-notice"><strong>What the genuine product should say</strong><br />NAFDAC registers {result.genuine[0].product} as {result.genuine.map((g) => (g.manufacturer && !(g.product || '').toLowerCase().includes(g.manufacturer.toLowerCase())) ? `${g.nafdac_number} (${g.manufacturer})` : g.nafdac_number).join(' or ')}, not {result.pack?.nafdac_number || values.number}.</div>}
     {verdict === 'NOT_FOUND' && <div className="notice warning-notice"><strong>Confirm another way before you use it.</strong><br />1. Check you copied the number exactly as printed.<br />2. If the pack has a scratch-off PIN, scratch it and text or dial it as printed beside it. That checks this exact pack.<br />3. Or ask a licensed pharmacist to confirm the registration.</div>}
     {result.warnings?.length > 0 && <div className="warnings"><h2>Important register note</h2>{result.warnings.map((warning) => <p key={warning}>⚠ {warning}</p>)}</div>}
     {record && <><div className="checklist"><div className="section-heading"><div><h2>Before you use it</h2><p className="muted">Confirm these safety checks yourself.</p></div>{allChecked && <span className="all-checked">✓ All checked</span>}</div>{CHECKS.map(([key, label]) => <label className={`check-row ${checked[key] ? 'selected' : ''}`} key={key}><input type="checkbox" checked={!!checked[key]} onChange={() => toggleCheck(key)} /><span>{label}</span></label>)}</div><div className="record-card"><div className="section-heading"><div><h2>Official record</h2><p className="muted">Details held in the register</p></div><span className="verified-pill">✓ Verified source</span></div><dl><div><dt>Product</dt><dd>{record.product || 'Not listed'}</dd></div><div><dt>Company</dt><dd>{record.manufacturer || 'Not listed'}</dd></div><div><dt>Ingredients & strength</dt><dd>{record.ingredients || record.strength || 'Not listed'}</dd></div><div><dt>Form</dt><dd>{record.form || 'Not listed'}</dd></div><div><dt>What it should look like</dt><dd>{record.description || 'No description provided'}</dd></div><div><dt>Pack size</dt><dd>{record.pack_size || 'Not listed'}</dd></div></dl>{record.detail_url && <a className="source-link" href={record.detail_url} target="_blank" rel="noreferrer">View on NAFDAC Greenbook ↗</a>}<p className="record-disclaimer">This confirms the registration, not the contents of the pack. Not medical advice.</p></div><p className="source-footer">Source: NAFDAC Greenbook (live) · {result.latency_ms ?? '—'} ms</p></>}
     {verdict === 'CHECK' && <div className="notice warning-notice"><strong>Compare the name letter by letter with the pack.</strong><br />If you typed it, fix the spelling and check again.<br />If the pack itself is spelled differently, treat it as a warning: look-alike names are a common counterfeit trick. Show it to a licensed pharmacist before you use it.</div>}
     {verdict === 'NON_DRUG' && <div className="notice warning-notice"><strong>Check this product with NAFDAC.</strong><br />Call 0800-162-3322 or email sf.alert@nafdac.gov.ng with the NAFDAC number printed on the pack. Got a medicine pack? Go back and check it here.</div>}
     {verdict === 'MATCH' && !values.strength && <div className="add-strength"><strong>Want a closer comparison?</strong><p className="muted">Add the strength printed on your pack.</p><div className="inline-input"><input maxLength={300} value={extraStrength} onChange={(e) => setExtraStrength(e.target.value)} placeholder="e.g. 325 mg" /><button className="secondary" onClick={() => runCheck(buildQuery({ ...values, strength: extraStrength }))}>Check strength</button></div></div>}
     {(verdict === 'MISMATCH' || verdict === 'NOT_FOUND' || verdict === 'CHECK') && <div className="contact-actions"><a className="secondary" href="tel:08001623322">Call NAFDAC<br /><small>0800-162-3322</small></a><a className="secondary" href={`mailto:sf.alert@nafdac.gov.ng?subject=Authentick%20medicine%20report&body=${report}`}>Email a report<br /><small>sf.alert@nafdac.gov.ng</small></a></div>}
     <div className="share-actions"><button className="secondary" onClick={shareResult}>Share result</button><a className="secondary" href={`https://wa.me/?text=${encodeURIComponent(shareText)}`} target="_blank" rel="noreferrer">Share on WhatsApp</a></div>{shareStatus && <p className="share-status" role="status">{shareStatus}</p>}
     <button className="outline full" onClick={reset}>Check another pack</button><p className="result-meta">Checked {result.checked?.length ? `against: ${result.checked.join(', ')}` : 'against the register'}</p>
  </section>;
}

export default App;

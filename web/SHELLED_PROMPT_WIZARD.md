# Prompt Wizard preflight

Completed before source generation. The original request is the acceptance authority; the enhancement only adds clarity and cannot remove source requirements.

Model: claude-sonnet-4-6

## Original request (verbatim)

Build "Authentick", a mobile-first React + TypeScript web app that helps people in Nigeria catch fake medicines whose pack carries a real NAFDAC number copied from a different product. No login. Clean, trustworthy health-tool look (white/green, large tap targets, works on cheap Android phones).

DATA: call this live public API (CORS open, read-only):
GET https://worker-production-4f78a131.up.railway.app/api/check?q=<text>
Always build the request URL with encodeURIComponent(q) so characters like "&" in product names are sent correctly.
Returns JSON: { verdict: "MATCH"|"MISMATCH"|"NOT_FOUND"|"NUMBER_ONLY"|"NEED_DETAILS", title, message (Markdown), actions: string[], pack: {nafdac_number, name, strength, form, manufacturer}, record: {nafdac_number, product, manufacturer, strength, ingredients, form, status, description, pack_size, detail_url} | null, problems: string[], warnings: string[], checked: string[], source, latency_ms }. Errors: 429 {error} rate limit, 502 {error} register down, 400 {error}.

SCREENS / STATE MACHINE:
1. Start: headline "Is your medicine real?", one sentence explaining the copied-number scam, and a "Check a pack" button. Show 3 tappable examples that prefill the form: "B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical" (real), "B4-4561 Ibucap Cold & Flu Syrup" (copied number), "B4-6718" (number only).
2. Step form (3 steps with a progress bar, back/next, values kept when going back):
   Step 1 NAFDAC number (required). Validate format like B4-4561 or 04-6433 (1-2 letters/digits, dash, 3-6 digits); show an inline error and a small "where do I find it?" hint.
   Step 2 Product name exactly as printed (optional but recommended).
   Step 3 Company, strength (e.g. 325 mg), form (tablet/syrup/capsule/injection/cream/other dropdown), all optional, with "Skip".
   Build q = "<number> <name> <strength> <form> by <company>" from filled fields only.
3. Checking: loading state with "Checking NAFDAC's official register..." and a 20 s timeout.
4. Result card by verdict:
   MATCH: green "Matches NAFDAC's record". Say which details were compared (from checked) and which were not sent. If strength was not sent, show an inline "Add strength" field that re-runs the check.
   MISMATCH: red "Warning: details don't match". List problems prominently. Big "Do not use until a pharmacist checks it". Buttons: "Call NAFDAC 0800-162-3322" (tel: link) and "Email sf.alert@nafdac.gov.ng" (mailto with the pack details prefilled).
   NOT_FOUND: amber "Not found in NAFDAC's register" with "check you copied it exactly" and the same report buttons.
   NUMBER_ONLY: neutral "Compare your pack": show the official record and invite the user to add the name.
   NEED_DETAILS: ask for the number again.
   For every verdict with a record: show warnings (e.g. "Ongoing Renewal") at the TOP, then an interactive safety checklist the user can tick (seal unbroken, expiry not passed, looks like the description, bought from a licensed pharmacy) that shows "All checked" when done, then the official record (product, company, ingredients+strength, form, what the genuine product looks like, pack size)

## Additive Wizard enhancement

Key Requirements:
Preserve every explicit requirement and acceptance check in the source prompt. Build the complete application from scratch. Every feature described must be implemented exactly as specified.
Goal:
Build "Authentick", a production-ready mobile-first React + TypeScript + Vite web app that helps Nigerians verify medicines against the NAFDAC register. No login, no routing library. Use Tailwind CSS. Use react-markdown to render the message field.
Execute these tasks exactly:
1. Create the project with Vite React-TS template. Install tailwindcss, react-markdown, and configure Tailwind with a custom green palette: primary green-600 (#16a34a), surface green-50, danger red-600, warning amber-500. Set base font to Inter or system-ui, minimum body text 16px.
2. Create src/types.ts with a full TypeScript interface for the API response matching all fields: verdict union, title, message, actions, pack object, record object (nullable), problems, warnings, checked, source, latency_ms. Create src/api.ts with buildQuery(fields) that joins non-empty fields with spaces and "by" before company, and checkMedicine(q) that fetches encodeURIComponent(q), applies a 20s AbortController timeout, and throws typed errors for 400/429/502.
3. Create src/state.ts (or inline in App.tsx) defining AppScreen type: "start" | "form" | "checking" | "result" | "error". App.tsx holds all state: currentScreen, formValues (nafdacNumber, productName, company, strength, form), apiResponse, apiError. StepForm receives formValues and an onSubmit callback.
4. Create src/screens/StartScreen.tsx: headline "Is your medicine real?" in text-3xl font-bold text-green-700, one paragraph explaining the copied-number scam, a large "Check a pack" button (min h-12, full width, bg-green-600 text-white rounded-xl), and three tappable example chips that call onPrefill with the exact strings: "B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical", "B4-4561 Ibucap Cold & Flu Syrup", "B4-6718". Each chip shows a short label and prefills then advances to the form.
5. Create src/screens/StepForm.tsx with internal step state (1-3), a progress bar (3 segments, filled green for completed steps), back/next buttons (both min h-12), and values preserved across navigation. Step 1: NAFDAC number input (required), validate on Next with regex /^[A-Za-z0-9]{1,2}-\d{3,6}$/, show inline red error "Format: B4-4561 or 04-6433" on failure, show a collapsible "Where do I find it?" hint with an icon. Step 2: product name text input, labeled "Exactly as printed on pack", marked optional but recommended, with a helper note. Step 3: company text input, strength text input with placeholder "e.g. 325 mg", form dropdown (options: tablet, syrup, capsule, injection, cream, other), all optional, plus a "Skip" button that submits without these fields. On final submit, build q from filled fields and call onSubmit(q, formValues).
6. Create src/screens/CheckingScreen.tsx: centered spinner (animate-spin green-600 circle, 48px), text "Checking NAFDAC's official register..." in text-lg text-gray-600, and a subtle progress note. The 20s timeout is enforced in api.ts; if it fires, show the error screen.
7. Create src/screens/ResultScreen.tsx with five verdict branches. All branches with a record: show warnings array as a yellow banner strip at the very top before anything else, then the safety checklist (4 items: seal unbroken, expiry not passed, looks like description, bought from licensed pharmacy) as tappable checkboxes with green check icons, showing a green "All checked - product looks genuine" banner when all four are ticked, then the official record block (product name, company, ingredients+strength, form, description as "what it looks like", pack size, and a link to detail_url if present). Verdict-specific UI: MATCH: green header bar "Matches NAFDAC's record", list checked fields, list unchecked fields as gray "not compared", if strength is absent from formValues show an inline input "Add strength and re-check" that calls onRecheck with updated q. MISMATCH: red header "Warning: details don't match", problems list in bold red bullets, large amber alert box "Do not use until a pharmacist checks it", two full-width buttons: "Call NAFDAC 0800-162-3322" as tel:0800-162-3322 and "Report by email" as mailto:sf.alert@nafdac.gov.ng with subject "Suspected Fake Medicine" and body prefilled with all pack fields. NOT_FOUND: amber header "Not found in NAFDAC's register", instruction to check copied number, same two report buttons. NUMBER_ONLY: neutral header "Compare your pack", show record, invite user to add name via a text input that re-runs the check. NEED_DETAILS: show a prompt to re-enter the number and restart. All verdict headers min-height 64px, text-xl font-bold. Add a "Check another medicine" button at the bottom of every result.
8. Create src/screens/ErrorScreen.tsx for timeout, 429 rate-limit, 502 register-down, and 400 errors, each with a plain-language message and a "Try again" button.
9. Apply global mobile-first styles in index.css: max-w-lg mx-auto px-4, all interactive elements min touch target 48x48px, focus-visible ring in green-600, prefers-reduced-motion disabling all CSS transitions and animations.

## Planned changes

1. **medium** [High] Scaffold the app: React + TypeScript + Vite, Tailwind CSS for utility-first mobile styling, a top-level state machine managing screens: start, form-step-1/2/3, checking, result. All screen transitions driven by state, no routing library needed.
2. **medium** [High] Build API layer: typed fetch to the live endpoint using encodeURIComponent, 20s AbortController timeout, typed response interface matching the full JSON shape, error handling for 429/502/400, q-string builder that omits empty fields and uses correct "by" separator.
3. **medium** [High] Build each screen component: Start (headline, scam explainer, examples), StepForm (3 steps, progress bar, back/next, persistent values, NAFDAC regex validation, inline hints), Checking (spinner + message), ResultCard (five verdict branches, warnings banner, safety checklist, official record, inline strength re-check, NAFDAC call/email buttons with prefilled mailto).
4. **medium** [Medium] Apply design system throughout: white/green palette (green-600 primary, green-50 backgrounds), minimum 48px tap targets, large readable sans-serif text, verdict color coding (green/red/amber/neutral), markdown rendering for message field, reduced-motion respect.
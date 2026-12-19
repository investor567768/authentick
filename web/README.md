# Authentick web checker

The no-sign-in web checker, served by `web_api.py` at `/` on the same Railway service as the ASI:One agent and the `/api/check` API.

- `src/App.jsx`, `src/App.css`: first built in app.shelled.ai (project "Authentick Mobile-First React TypeScript Web") for v3, then extended for v4 (multi-photo camera and gallery scan, register-confirmed fields, the genuine-number notice, review fixes). Shelled's v3 plan is in `SHELLED_PROMPT_WIZARD.md`.
- `src/packReader.js`: reads the NAFDAC number, name and company from photo text. The v4 upgrade was written with Shelled, then integrated and tuned by us on real packs: see `SHELLED_SCANNER.md`; Shelled's original file is in `shelled/`.
- `src/main.jsx` mounts the app. `dist/` is the production bundle; `dist/ocr/` holds the self-hosted tesseract.js reader, so photos are read on the phone and never uploaded.

Rebuild: `npx esbuild src/main.jsx --bundle --minify --jsx=automatic --loader:.js=jsx --define:process.env.NODE_ENV='"production"' --outfile=dist/app.js`

# Authentick web checker (built with Shelled AI)

`src/App.jsx` and `src/App.css` were generated in app.shelled.ai (project "Authentick Mobile-First React TypeScript Web")
from our spec, then copied here unchanged except one fix: the result summary now takes the NAFDAC number from the API
response, so shared `?q=` links and history re-runs show the number. `SHELLED_PROMPT_WIZARD.md` is Shelled's own planning file.

`src/main.jsx` mounts the app. `dist/` is the production bundle (esbuild), served by `web_api.py` at `/` on the same
Railway service as the ASI:One agent and the `/api/check` API.

Rebuild: `npx esbuild src/main.jsx --bundle --minify --jsx=automatic --define:process.env.NODE_ENV='"production"' --outdir=dist --entry-names=app`

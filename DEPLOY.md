# Flowborn Poster Tool — Deployment Guide

## Live URLs

- **Frontend (GitHub Pages):** https://dukthuak.github.io/Flowborn-Poster-Tool/
- **Backend (Render):** _set after deploy step 1 below_ → paste into `buy.html` as `DEFAULT_BACKEND`

## 1) Deploy backend on Render (one-time, manual)

This repo's `render.yaml` is set up so Render can deploy it via "Blueprint" in ~30 seconds.

1. Go to https://dashboard.render.com/ → New → **Blueprint**.
2. Connect GitHub → select `dukthuak/Flowborn-Poster-Tool`.
3. Render reads `render.yaml` from `main` → proposes service `flowborn-poster-backend` (free plan, Python 3.11).
4. Click **Apply**. Wait for the first build (~3 min).
5. Once live, copy the URL, e.g. `https://flowborn-poster-backend.onrender.com`.
6. Smoke test: visit `https://flowborn-poster-backend.onrender.com/api/data` → expect JSON.
7. In Render dashboard → **Environment**, set:
   - `ADMIN_PASSWORD` (a strong one; this gates `/api/admin/*`)
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `VIETQR_API_TOKEN` (optional, for QR generation)
8. Free-tier spins down after 15 min idle; first request after that takes ~30 s.

## 2) Point frontend at backend

Open `buy.html` and set in the script block:

```js
const DEFAULT_BACKEND = 'https://flowborn-poster-backend.onrender.com';
```

(or visit the page with `?backend=https://flowborn-poster-backend.onrender.com` for an ad-hoc override).

Then commit + push; the GitHub Pages workflow (`/.github/workflows/deploy-pages.yml`) redeploys within ~30 s.

## 3) Custom domain `hdthuan.fun`

### Frontend (GitHub Pages → apex / `www`)

In repo **Settings → Pages → Custom domain**, set `www.hdthuan.fun`. GitHub then asks you to add DNS records.

In your registrar's DNS for `hdthuan.fun` add:

- `CNAME`  `www`  → `dukthuak.github.io.`  (TTL 300)
- `A`      `@`    → `185.199.108.153`
- `A`      `@`    → `185.199.109.153`
- `A`      `@`    → `185.199.110.153`
- `A`      `@`    → `185.199.111.153`

(For `apex` (no `www`), use the four A-records above. For `www`, prefer the `CNAME` and let GitHub Pages handle the redirect.)

Enforce HTTPS in the same Pages panel.

### Backend (Render → API subdomain)

In Render → service → **Settings → Custom Domain**, add `api.hdthuan.fun`. Render will show the exact CNAME target (looks like `flowborn-poster-backend.onrender.com` per service). Add at your registrar:

- `CNAME`  `api`  → `<the-cname-value-render-shows>.`   (TTL 300)

After it propagates, update `DEFAULT_BACKEND` in `buy.html` to `https://api.hdthuan.fun` and push.

## 4) Notes / gotchas

- `server.py` keeps `licenses`, `accounts`, `used_trials` in memory only. They reset on every Render redeploy or restart. Add a SQLite/JSON file + startup load for persistence if you need it.
- Secrets in `server.py` (Telegram token, etc.) are hard-coded for dev. Move them to env vars (Render Environment tab) before going public.
- GitHub Pages is **static only** — do not point `/api/*` at GitHub.
- `admin.html` is shipped in the Pages bundle; consider deleting it before going public unless you're using it.

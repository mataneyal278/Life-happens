# Life Happens (Local MVP + Free Hosting Option)

This app is runnable in two modes:
1. Fully local: no external APIs, no DB server.
2. Free hosted URL: deploy the same Flask app to Render free tier.

## What is included
- Flask backend API
- Built-in mock attraction dataset
- Deterministic recommendation scoring
- Local file storage at `data/local_store.json`
- Web UI at `/` (served from `Life-Happens-Guide/server/templates/landing-page.html` if present, otherwise fallback to `app/templates/index.html`)

## Run locally

1. Create virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Start app:
```bash
python run.py
```

4. Open:
- `http://127.0.0.1:5000`

## Deploy to a free public URL (Render)

This repo includes `render.yaml` for one-click setup.

1. Push this repo to GitHub.
2. In Render, create a new **Blueprint** and select this repo.
3. Render reads `render.yaml` and deploys automatically.
4. You get a free URL like:
   - `https://life-happens.onrender.com`

Notes:
- Free tier can sleep after inactivity.
- Data in `data/local_store.json` on hosted instances is ephemeral and can reset on redeploy/restart.
- If you want the `Life-Happens-Guide` HTML to be the hosted UI, commit that folder to this repository before deploying.

## API endpoints
- `POST /api/onboarding`
- `POST /api/recommend`
- `POST /api/feedback`
- `GET /api/state`

## Reset local state
- Delete: `data/local_store.json`

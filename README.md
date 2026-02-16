# Life Happens (Local MVP + Free Hosting Option)

This app is runnable in two modes:
1. Local web app with no DB server, using free public APIs for real suggestions.
2. Free hosted URL: deploy the same Flask app to Render free tier.

## What is included
- Flask backend API
- Real candidate retrieval from free APIs
- Deterministic recommendation scoring (PRD weight formula)
- Local file storage at `data/local_store.json`
- Web UI at `/` (served from `app/templates/index.html`)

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

## API endpoints
- `POST /api/onboarding`
- `GET /api/profile/<user_id>`
- `PUT /api/profile/<user_id>`
- `POST /api/recommend`
- `POST /api/feedback`
- `GET /api/state`

## Free external APIs used
- OpenStreetMap Nominatim (city geocoding)
- Overpass API (real nearby places/activities)
- Open-Meteo (weather suitability)

These are free to use and require no paid key for this setup.

## Reset local state
- Delete: `data/local_store.json`

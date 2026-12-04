# KrishiScan – Farmer Profile Page (REST API + CRUD)

```
User ──► System 1: Front End (frontend/index.html) ──Request──►  System 2: Back End (backend/app.py, Flask REST API) ──► SQLite DB
                                                    ◄─Response─
```

## 1. Run in VS Code (Windows)

1. Install **Python 3.10+** and the VS Code **Python** extension.
2. `File > Open Folder…` and choose this project folder.
3. Open **Terminal > New Terminal** and run:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
python backend/app.py
```

4. Open **http://127.0.0.1:5000** in the browser. The database file `backend/krishiscan.db` is created automatically.

To start with four sample farmers: `set SEED_DEMO=1` (PowerShell: `$env:SEED_DEMO=1`) before `python backend/app.py`.
You can also press **F5** in VS Code and pick *KrishiScan: run app*.

## 2. Run the tests

```powershell
python -m unittest discover -s tests -v
```
13 tests cover create, read, search, update, delete and every error code (400, 404, 405, 409, 422).

## 3. Push to GitHub

```powershell
git add .
git commit -m "Final version: REST API, tests, deployment files"
git push
```

## 4. Get the live link (Render, free)

GitHub Pages cannot run a Flask back end, so host it on Render:

1. Go to https://render.com and sign in with GitHub.
2. **New + > Blueprint**, pick this repository, and click **Apply**. (`render.yaml` already has all settings.)
   - Without a Blueprint: **New + > Web Service**, Build command `pip install -r backend/requirements.txt`, Start command `gunicorn --chdir backend --bind 0.0.0.0:$PORT app:app`.
3. Wait for the first deploy. Your live link looks like `https://krishiscan-profile.onrender.com`.
4. Check `https://<your-link>/api/health` returns `{"status":"ok"}`, then submit the link.

Notes for the live version
- Free services sleep after about 15 minutes idle, so the first load can take up to a minute. Open the link once before your presentation.
- SQLite on the free plan is reset when the service restarts or redeploys. The four sample farmers (`SEED_DEMO=1`) come back automatically.

## 5. REST API (resource: `profiles`)

| CRUD   | Method & URL                | Success | Errors            |
|--------|-----------------------------|---------|-------------------|
| Create | `POST   /api/profiles`      | 201     | 400, 409, 422     |
| Read   | `GET    /api/profiles`      | 200     | – (`?q=` searches)|
| Read   | `GET    /api/profiles/{id}` | 200     | 404               |
| Update | `PUT    /api/profiles/{id}` | 200     | 404, 409, 422     |
| Delete | `DELETE /api/profiles/{id}` | 204     | 404               |
| Health | `GET    /api/health`        | 200     | –                 |

Fields: `full_name*`, `phone*` (Bangladeshi mobile, unique), `email`, `district*`, `upazila`, `village`, `crops`, `farm_size` (acres), `language` (`bn`/`en`). `id`, `created_at`, `updated_at` are set by the server.

```bash
curl -X POST localhost:5000/api/profiles -H "Content-Type: application/json" \
  -d '{"full_name":"Rahim Uddin","phone":"01712345678","district":"Gazipur","crops":"Rice"}'
curl localhost:5000/api/profiles
curl -X PUT localhost:5000/api/profiles/1 -H "Content-Type: application/json" -d '{"district":"Mymensingh"}'
curl -X DELETE localhost:5000/api/profiles/1
```

## 6. Demo script for your faculty
1. Open the page, click **New profile**, submit with a bad phone number. The API answers `422` and the field turns red.
2. Create a valid profile and watch the **API activity** box show `POST 201`.
3. Select it (`GET`), **Edit** it (`PUT`), then **Delete** it (`DELETE 204`).
4. Open `/api/profiles` directly in the browser to show the back end returns separate JSON.
5. Switch language (EN / বাং) and the light/dark button.

## Project files
```
frontend/index.html      System 1: page (HTML, CSS, JavaScript DOM)
backend/app.py           System 2: Flask REST API + SQLite
backend/requirements.txt Flask, gunicorn
tests/test_api.py        API tests
render.yaml, Procfile    live hosting settings
.vscode/launch.json      F5 run / test in VS Code
```

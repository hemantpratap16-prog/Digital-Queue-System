# Publish your Digital Queue System demo

This is a Flask + SQLite educational demo. It is ready to deploy on Render.

## 1. Upload the project to GitHub
1. Sign in to GitHub and create a new repository named `digital-queue-system`.
2. Upload the contents of this folder (not the ZIP file itself). Make sure `app.py`, `requirements.txt`, `render.yaml`, `templates/`, and `static/` are at the repository root.
3. Keep `queue.db` out of GitHub. It is generated automatically.

## 2. Deploy on Render
1. Sign in at https://render.com/ using your GitHub account.
2. Choose **New +** → **Blueprint** (or **New Web Service**).
3. Select the `digital-queue-system` GitHub repository. If using Blueprint, Render reads `render.yaml`.
4. Start the deployment and wait for the build to finish.
5. Render will show a public address similar to `https://your-service-name.onrender.com`. Copy the actual URL shown in your dashboard; do not use this example URL.

## 3. Admin login
The `render.yaml` file asks Render to generate an admin password and a secret key. Open your Render service → **Environment** to view the generated `ADMIN_PASSWORD`. The admin username is `queueadmin`. Use these at `/admin/login`. Never share the admin password in your report or publicly.

## Important demo limitation
This starter uses SQLite stored on the app filesystem. On free hosting, that filesystem may be temporary, and token records can be lost when the service is redeployed or restarted. This is suitable for a classroom demonstration, not permanent college operations. For persistent production use, migrate the database to managed PostgreSQL and add CSRF protection, rate limiting, backups, and stronger authentication.

## Run locally on macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000.

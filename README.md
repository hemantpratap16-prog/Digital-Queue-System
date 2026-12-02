# Digital Queue System

A beginner-friendly college queue management prototype built with Python Flask, SQLite, HTML, CSS, and JavaScript-ready templates.

## Features
- Student can select a college service and generate a unique daily token.
- Student can look up a token and view its status and approximate queue position.
- Admin can log in, view today's tokens, call the next token, and update token status.
- SQLite stores services, admin credentials (hashed), and token records.

## Requirements
- Python 3.10 or newer
- pip
- A modern web browser

## Run on macOS / Windows / Linux

1. Extract the ZIP file and open the `digital_queue_system` folder in VS Code.
2. Open the VS Code terminal.
3. Create a virtual environment:

   ```bash
   python3 -m venv .venv
   ```

4. Activate it:

   macOS / Linux:
   ```bash
   source .venv/bin/activate
   ```

   Windows:
   ```bash
   .venv\Scripts\activate
   ```

5. Install Flask:

   ```bash
   pip install -r requirements.txt
   ```

6. Start the website:

   ```bash
   python app.py
   ```

7. Open this address in your browser:

   `http://127.0.0.1:5000`

## Demo administrator login

- Username: `admin`
- Password: `Queue@123`

Change the demo password and set a strong random `SECRET_KEY` before deploying publicly. This starter is an educational prototype, not a production-ready system.

## Main pages
- `/` — Student token generation
- `/track` — Find a token
- `/admin/login` — Administrator login
- `/admin` — Administrator dashboard

## Database
The SQLite database (`queue.db`) is created automatically the first time the app runs. It is excluded from Git by `.gitignore`.

## Important implementation notes
- Token numbers reset their sequence each calendar day.
- The queue position is an approximate count of earlier waiting tokens for the same service.
- For a real college deployment, add student authentication, CSRF protection, rate limiting, audit logs, backups, and stronger admin account management.

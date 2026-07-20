# ShortLink — Python URL Shortener

A full-featured URL shortener built with **Flask**, **SQLAlchemy**, and **Bootstrap 5** —
similar in spirit to Bitly or TinyURL, but self-hosted and easy to extend.

## Features

- Shorten any valid `http`/`https` URL with a random 6–8 character code
- Custom aliases (e.g. `/github`) with collision and reserved-word checks
- Instant redirects
- Link expiration: never, 1 day, 7 days, 30 days, or a custom date
- QR code generated automatically for every link, downloadable as PNG
- Dashboard with search, click counts, copy button, edit, delete, enable/disable
- Analytics page: totals, most popular links, recently created, click history chart (Chart.js)
- Simple username/password accounts (optional — anonymous shortening also works)
- REST API (`/api/shorten`, `/api/<code>`) returning JSON
- Dark mode with persisted preference
- Responsive design (desktop, tablet, mobile)
- Custom error pages: 404, 500, and expired-link page
- CSRF protection on all HTML forms, input validation and sanitization,
  parameterized queries via SQLAlchemy (no raw SQL)
- Unit and integration tests (pytest)

## Project Structure

```
url_shortener/
├── app.py                  # Application factory & entry point
├── config.py                # Environment-based configuration
├── requirements.txt
├── .env.example
├── LICENSE
├── instance/
│   └── database.db          # SQLite database (created automatically)
├── database/
│   ├── __init__.py           # Shared SQLAlchemy instance
│   └── models.py             # URL, ClickEvent, User models
├── routes/
│   ├── main.py                # Browser-facing routes (forms, dashboard, auth)
│   └── api.py                 # JSON REST API
├── templates/                 # Jinja2 templates (Bootstrap 5 UI)
├── static/
│   ├── css/style.css
│   ├── js/{main.js,theme.js}
│   ├── images/
│   └── qrcodes/                # Generated QR code PNGs
├── utils/
│   ├── shortener.py            # Short code generation
│   ├── qr.py                    # QR code generation
│   └── helpers.py               # URL/alias validation, expiration parsing
├── migrations/                  # Reserved for Alembic migrations
└── tests/                       # Pytest suite
```

## Requirements

- Python 3.11+
- pip

## Installation

```bash
# 1. Clone / extract the project, then enter the folder
cd url_shortener

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy the environment file and adjust as needed
cp .env.example .env
```

## Running the app

```bash
python app.py
```

or:

```bash
export FLASK_APP=app.py          # Windows: set FLASK_APP=app.py
flask run
```

The app will be available at **http://localhost:5000**. The SQLite database
and QR code folder are created automatically on first run — no manual
migration step is required to get started.

## Running tests

```bash
pytest
```

Tests cover URL/alias validation, short-code generation and uniqueness
retries, database operations, redirect behavior (including expired links),
and the REST API lifecycle.

## API Documentation

All API responses are JSON. No authentication is required by default.

### Create a short URL

```
POST /api/shorten
Content-Type: application/json

{
  "url": "https://example.com/some/long/path",
  "alias": "my-alias",              // optional
  "expiration_option": "never",     // never | 1day | 7days | 30days | custom
  "custom_date": "2026-12-31"       // required only if expiration_option = custom
}
```

**201 Created**
```json
{
  "id": 1,
  "original_url": "https://example.com/some/long/path",
  "short_code": "aB3xY9",
  "custom_alias": "my-alias",
  "short_url": "http://localhost:5000/my-alias",
  "created_at": "2026-07-20T12:00:00",
  "expiration_date": null,
  "last_accessed": null,
  "click_count": 0,
  "qr_code_path": "my-alias.png",
  "active": true,
  "is_expired": false
}
```

### Get link metadata

```
GET /api/<code>
```

### Update a link

```
PUT /api/<code>
Content-Type: application/json

{
  "url": "https://example.com/updated",
  "alias": "new-alias",
  "expiration_option": "7days"
}
```

### Delete a link

```
DELETE /api/<code>
```

## Deployment

For production, run behind a WSGI server such as **gunicorn**:

```bash
pip install gunicorn   # already in requirements.txt
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

Recommended production checklist:

1. Set `FLASK_ENV=production` and a strong random `SECRET_KEY` in `.env`.
2. Point `DATABASE_URL` at a persistent database (PostgreSQL recommended
   for multi-worker deployments — SQLite is fine for single-process use).
3. Set `BASE_URL` to your public domain, e.g. `https://short.example.com`.
4. Put the app behind a reverse proxy (nginx/Caddy) that terminates TLS.
5. Serve `static/` via the reverse proxy or a CDN for best performance.

## Screenshots

_Add screenshots of the home page, dashboard, and analytics page here once
the app is running in your environment (e.g. `docs/screenshot-home.png`)._

## Security Notes

- All templates use Jinja2 autoescaping, which mitigates XSS by default.
- Forms are protected by Flask-WTF's CSRF tokens; the JSON API is exempt
  from CSRF (as is standard for token/JSON APIs) but only accepts
  well-formed JSON and validates every field.
- All database access goes through SQLAlchemy's ORM/query layer using
  bound parameters — no raw string-interpolated SQL is used anywhere.
- Passwords are hashed with Werkzeug's `generate_password_hash` (PBKDF2).

## License

MIT — see [LICENSE](LICENSE).

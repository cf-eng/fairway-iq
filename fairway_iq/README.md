# Fairway IQ

A polished Flask golf improvement app with:

- Secure user accounts
- Round and score tracking
- Fairways, greens and putting statistics
- Practice-session logging
- Club-distance tracking
- Swing-video uploads
- Personalised rule-based coaching recommendations
- Mobile-first dashboard
- SQLite locally and PostgreSQL via `DATABASE_URL` in production

## Local setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

## Production notes

Set `SECRET_KEY` to a long random value.

For persistent production data, add a PostgreSQL database and set its connection
string as `DATABASE_URL`. SQLite works locally, but free hosts may not preserve
the local filesystem after redeploys.

Uploaded videos are stored locally for the MVP. For a public app, connect
Cloudflare R2, Supabase Storage, or another persistent object-storage service.

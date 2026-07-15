# Deploy Fairway IQ for free

## Part 1 — Test it on your computer

1. Install Python 3.11 or newer.
2. Extract this ZIP.
3. Open a terminal inside the `fairway_iq` folder.
4. Run:

   Windows:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```

   macOS/Linux:
   ```
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python app.py
   ```

5. Open `http://127.0.0.1:5000`.

## Part 2 — Put the code on GitHub

1. Create a new GitHub repository, for example `fairway-iq`.
2. Upload all files inside the extracted folder. Do not upload the ZIP itself.
3. Confirm that `app.py`, `requirements.txt`, `render.yaml`, `templates`, and `static` are visible.

You may also use Git:

```
git init
git add .
git commit -m "Initial Fairway IQ app"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```

## Part 3 — Deploy on Render

1. Create/sign into Render.
2. Select **New +** → **Web Service**.
3. Connect the GitHub repository.
4. Use:
   - Runtime: Python
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
   - Instance type: Free
5. Add an environment variable:
   - Key: `SECRET_KEY`
   - Value: a long random password-like string
6. Deploy.

Render gives you an HTTPS address similar to:
`https://fairway-iq.onrender.com`.

### Important database warning

The included SQLite database is ideal for local development. A host can replace its
local disk during a redeploy, so public user data should use PostgreSQL.

For a durable version:
1. Create a PostgreSQL database on a provider with a free allowance.
2. Copy its external connection URL.
3. In Render, add `DATABASE_URL` with that connection URL.
4. Redeploy.

The application automatically switches from SQLite to PostgreSQL.

### Important video warning

The MVP stores videos in `static/uploads`. Those files can also disappear on a host
redeploy. Use Cloudflare R2 or Supabase Storage before inviting many public users.

## Part 4 — Get a free DigitalPlat domain

DigitalPlat does not give you a name ending in `digitalplat.org`. It offers free
registrations under public namespaces such as:

- `yourname.dpdns.org`
- `yourname.qzz.io`
- `yourname.us.kg`
- `yourname.xx.kg`

1. Open the DigitalPlat Domain registration dashboard.
2. Sign in and search for a name, for example:
   - `fairwayiq.dpdns.org`
   - `golfcoach.qzz.io`
3. Register the available name.
4. Open its DNS-management page.

## Part 5 — Connect the domain to Render

Do this in this order:

1. In Render, open your Fairway IQ web service.
2. Go to **Settings** → **Custom Domains**.
3. Add the DigitalPlat name you registered.
4. Render will display the DNS record it expects, usually a CNAME target.
5. In DigitalPlat DNS, add that exact CNAME:
   - Name/Host: the hostname requested by Render
   - Type: `CNAME`
   - Target/Value: the Render target shown in the dashboard
6. Save the record.
7. Return to Render and select **Verify**.

Render automatically provisions HTTPS after DNS verification.

Do not guess the CNAME value: copy the current value shown by Render. DNS changes
can take time to become visible.

## What is genuinely complete in this MVP

- Registration/login
- Secure password hashing
- Personal dashboard
- Round logging and deletion
- Scoring, fairway, GIR, putting and penalty statistics
- Charted scoring trend
- Practice journal
- Club-distance bag
- Swing-video library
- Mobile navigation
- Rule-based, personalised IQ Coach
- SQLite/PostgreSQL support
- Render deployment configuration
- Responsive visual design

## What requires a future service

- Automatic AI video biomechanics
- GPS golf-course maps
- Official WHS handicap calculation
- Persistent cloud video storage
- Password reset emails
- Email verification
- Native iPhone/Android store applications

The current app should be described as a golf improvement tracker, not as an
official handicap system or automatic biomechanical diagnosis tool.

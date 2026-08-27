# AI Code Review Assistant

Reviews GitHub pull requests with Claude. On PR open or update, a webhook enqueues a job that fetches the diff, sends it to the model, and posts the findings as inline comments on the PR. Results are stored in Postgres and browsable from a React dashboard.

## Setup

Requires Python 3.11+, Node 20.19+, Postgres, Redis, a GitHub App private key, and an Anthropic API key.

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
createdb ai_code_review
cp .env.example .env   # fill in
```

```
GITHUB_APP_ID=
GITHUB_PRIVATE_KEY_PATH=./private-key.pem
GITHUB_WEBHOOK_SECRET=
ANTHROPIC_API_KEY=
DATABASE_URL=postgresql://localhost/ai_code_review
REDIS_URL=redis://localhost:6379/0
```

The installation ID is read from each webhook payload, allowing one deployment to serve multiple GitHub App installations.

Configure the GitHub App with pull_requests: write and contents: read permissions, subscribe to the pull_request event, and point the webhook at /webhook/github using the same secret as GITHUB_WEBHOOK_SECRET.
Install the App on the repositories you want reviewed.

## Running

```bash
python app/main.py                                          # :5000
ngrok http 5000
celery -A celery_worker.celery_app worker --loglevel=info
cd frontend && npm install && npm run dev                   # :5173
```

Schema is created by `db.create_all()` on Flask import. No migrations.

- Celery doesn't reload on code change, restart the worker after editing anything under `app/` besides `main.py`.
- macOS binds :5000 to the AirPlay Receiver. Disable it or change the port in both `app/main.py` and the ngrok command.
- Free ngrok URLs change when the tunnel restarts, so update the GitHub App webhook URL when necessary.

## How it works

The webhook handler verifies the HMAC signature, enqueues, and returns ;no review work inline, since GitHub wants a response in ~10s and a review takes longer. Only `opened` and `synchronize` actions are acted on.

The worker mints an installation token, fetches the PR's changed files, skips ones without a patch, chunks each patch on `@@` boundaries up to 6000 chars, calls Claude once per chunk, writes to Postgres, and submits everything as one review with event `COMMENT`.

Review findings are stored in Postgres and submitted to GitHub as inline comments in a single pull request review.

Tasks retry up to three times with a 60-second delay when processing fails.

## API

`POST /webhook/github` · `GET /health` · `GET /api/reviews` (20 most recent) · `GET /api/reviews/<id>` (adds a `comments` array)

CORS is limited to `localhost:5173` and `localhost:3000` on `/api/*`.

## Security

Webhook payloads are verified with HMAC-SHA256 using hmac.compare_digest(). Requests are rejected when the webhook secret is missing or the signature is invalid.

The GitHub App private key remains server-side, while API requests use short-lived installation tokens. Pull request diffs are not persisted; only review results are stored.
All database queries use SQLAlchemy.

Not yet implemented: the dashboard API is unauthenticated, and debug=True is still enabled. The current setup should therefore be treated as local development only.

## Limitations

- Chunks are reviewed sequentially, so latency increases with PR size.
- Comments are posted before the final database commit, which can leave GitHub and    the database out of sync if persistence fails afterward.
- Line numbers are not validated against the diff before submission.
- Repeated synchronize events create duplicate reviews.
- pr_title and was_accepted exist in the schema but are not currently populated.
- No migrations, automated tests, or API pagination.
- The frontend API URL is hardcoded.

## Planned

Auth on the dashboard API, line-number validation before submit, parallel chunk processing, Alembic, Docker.
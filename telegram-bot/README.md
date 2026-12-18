# ImagineFlow Telegram Bot

The bot runs as a Python Telegram Bot webhook service on Cloud Run and stores user and broadcast statistics in Firestore.

## Project layout

```text
telegram-bot/
├── Dockerfile
├── requirements.txt
└── telegram_bot/
    ├── app.py                 # Telegram application and webhook setup
    ├── broadcasts.py          # Admin broadcast delivery
    ├── config.py              # Environment configuration and validation
    ├── handlers/
    │   ├── admin.py           # /ads and /statistics
    │   └── public.py          # /start, /img and /find
    ├── images.py              # Pollinations URL generation
    ├── main.py                # Process entry point
    └── storage.py             # Firebase Admin / Firestore access
```

## Configuration

Set these environment variables in the Cloud Run service:

| Variable | Required | Purpose |
| --- | --- | --- |
| `BOT_TOKEN` | Yes | Token from BotFather |
| `ADMIN_ID` | Yes | Numeric Telegram user ID for admin commands |
| `WEBHOOK_URL` | Yes | Public HTTPS base URL of the Cloud Run service |
| `MINI_APP_URL` | No | HTTPS URL of the ImagineFlow web app; defaults to the project GitHub Pages URL |
| `WEBHOOK_PATH` | No | Webhook path segment; defaults to `webhook` |
| `WEBHOOK_SECRET` | No | Telegram webhook secret token |
| `PORT` | No | Listening port; defaults to Cloud Run's `8080` |
| `FIREBASE_CREDENTIALS` | No | Service-account JSON path; otherwise Application Default Credentials are used |

Attach a Cloud Run service account with the required Firestore permissions. Do not commit bot tokens, service-account keys, or `.env` files.

## Deploy on Cloud Run

Build from the repository root using the bot directory as the source:

```sh
gcloud run deploy imagineflow-bot \
  --source telegram-bot \
  --region YOUR_REGION \
  --allow-unauthenticated \
  --set-env-vars WEBHOOK_URL=https://YOUR_CLOUD_RUN_URL,ADMIN_ID=YOUR_TELEGRAM_ID \
  --set-secrets BOT_TOKEN=imagineflow-bot-token:latest,WEBHOOK_SECRET=imagineflow-webhook-secret:latest
```

`WEBHOOK_URL` must be the actual public HTTPS service URL; do not use a placeholder. For a new service, make its hostname available first (for example, use a configured custom domain), or use an existing Cloud Run service URL. Updating it creates a new revision:

```sh
SERVICE_URL="$(gcloud run services describe imagineflow-bot --region YOUR_REGION --format='value(status.url)')"
gcloud run services update imagineflow-bot \
  --region YOUR_REGION \
  --update-env-vars "WEBHOOK_URL=${SERVICE_URL}"
```

Configure both secrets in Secret Manager before deploying; don't put secret values in source control or command history. The service must be publicly reachable by Telegram. Grant its service account the required Firestore permissions.

For local syntax checks:

```sh
python -m compileall telegram_bot
```

Run the bot with `python -m telegram_bot` after setting the required environment variables and Firebase credentials.

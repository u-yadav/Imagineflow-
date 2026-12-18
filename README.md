# ImagineFlow

ImagineFlow is a responsive, browser-based AI image studio powered by the Pollinations image service. It can also run inside a Telegram Mini App.

## Features

- Prompt presets, model selection, aspect-ratio controls, custom dimensions, optional seed, and prompt enhancement.
- Generated image preview, download/open/copy actions, and a recent-creations list saved in browser storage.
- Dark/light theme, browser fullscreen, responsive layout, and Telegram Mini App integration.

## Run locally

Open `index.html` in a browser, or serve this directory with any static web server:

```sh
python3 -m http.server 8000
```

Then visit `http://localhost:8000`.

## Publish with GitHub Pages

1. Push the project to the `main` branch of a GitHub repository.
2. In **Settings → Pages**, choose **Deploy from a branch**.
3. Select `main` and the `/ (root)` folder, then save.

GitHub Pages will publish the site at `https://<owner>.github.io/<repository>/`.

## Telegram bot

The Cloud Run webhook bot is maintained separately in [`telegram-bot/`](telegram-bot/README.md). It uses the project website as its Mini App URL by default.

## Project layout

```text
.
├── assets/
│   ├── css/styles.css
│   └── js/app.js
├── telegram-bot/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── telegram_bot/
├── index.html
└── README.md
```

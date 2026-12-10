# QR Studio — Telegram UPI QR Generator

A Telegram bot that creates downloadable UPI QR images with anime-style wallpaper artwork.

## Features
- `/generate 150` creates a fixed-amount UPI QR.
- Multiple UPI IDs per Telegram user, labels, default selection, and delete controls.
- QR history stored locally in SQLite.
- AniWallpaper primary wallpaper provider with Wallhaven fallback and a gradient fallback.
- Rich inline menus and Telegram HTML captions.
- No payment verification, webhook, or payment tracking.
- Runs as a polling worker on VPS, Docker, Koyeb, Render, and Heroku-style worker services.

## Setup
1. Create a Telegram bot with BotFather and copy its token.
2. Set environment variable `BOT_TOKEN`.
3. Install dependencies: `pip install -r requirements.txt`.
4. Run: `python bot.py`.

## Commands
- `/start` — main menu
- `/help` — usage guide
- `/addupi name@okaxis Personal` — save a UPI ID and label
- `/upis` — manage saved UPI profiles
- `/generate 150` — create QR for ₹150
- `/about` — bot information

If `/addupi` is sent without arguments, the bot asks for the UPI ID interactively.

## Deployment
### VPS
Install Python 3.12, then run `pip install -r requirements.txt`. Set `BOT_TOKEN` in the service environment and run `python bot.py` under systemd or Supervisor.

### Docker
`docker build -t qr-studio . && docker run -d --restart unless-stopped -e BOT_TOKEN='YOUR_TOKEN' -v qr-data:/app/data qr-studio`

### Koyeb / Render
Create a **Worker/Background Worker** service, connect this repository, set `BOT_TOKEN`, and use `python bot.py` as the run command. Mount persistent storage at `/app/data` if the platform supports it; otherwise SQLite history and UPI profiles may be lost on redeploy. For multi-instance or ephemeral deployments, configure a persistent volume before production use.

### Heroku
The included `Procfile` defines `worker: python bot.py`. Set `BOT_TOKEN` in Config Vars and enable the worker dyno.

## Storage
SQLite is used by default at `data/bot.sqlite3`. Set `DATABASE_PATH` to change its location. Use a persistent disk/volume so saved UPI profiles survive restarts.

## Security & privacy
UPI IDs are stored per Telegram user in the local database. Do not commit bot tokens or database files. The bot only generates payment QR codes; it cannot confirm whether a payment was made.

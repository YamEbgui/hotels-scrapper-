# 🏨 Booking.com Hotel Price Tracker

Automated Booking.com hotel price tracker using Playwright, GitHub Actions, Gmail SMTP alerts, and a GitHub Pages dashboard.

## Features

- **No login required**: Scrapes public Booking.com hotel pages with stealth headers to avoid account bans.
- **Price history & Genius estimates**: Tracks `last_price`, `min_seen`, and full timestamped history in `data/prices_history.json`.
- **Gmail SMTP alerts**: Sends email alerts on price drops or when a target price is reached (same pattern as `job-scraper`).
- **GitHub Actions**: Runs on a schedule (`cron` 4×/day) or manually via `workflow_dispatch`, and commits updated price data back to the repository.
- **GitHub Pages Dashboard** (`docs/`): Static HTML/CSS/JS dashboard to view price trends, manage `config/hotels.json`, and trigger scraper runs.

---

## Local Setup

1. **Create a virtual environment & install dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   playwright install chromium
   ```

2. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Fill in `.env`:
   - `GMAIL_ADDRESS`: Your Gmail address
   - `GMAIL_APP_PASSWORD`: A [Gmail App Password](https://myaccount.google.com/apppasswords) (requires 2FA enabled on your Google account)
   - `ALERT_EMAIL`: Recipient email address
   - `GENIUS_DISCOUNT`: Estimated Genius discount (e.g. `0.15` for 15%)

3. **Test email delivery:**
   ```bash
   python -m src.test_send_email
   ```

4. **Configure hotels:**
   Edit `config/hotels.json` with your check-in/check-out dates, currency, and hotel URLs.

5. **Run tests & scraper:**
   ```bash
   pytest -v
   python -m src.main
   ```

---

## GitHub Actions & GitHub Pages Setup

### 1. Add Repository Secrets
Go to **Settings → Secrets and variables → Actions → New repository secret** and add:
- `GMAIL_ADDRESS`
- `GMAIL_APP_PASSWORD`
- `ALERT_EMAIL`
- `GENIUS_DISCOUNT` (e.g. `0.15`)

### 2. Enable GitHub Pages
Go to **Settings → Pages**:
- **Source**: Deploy from a branch
- **Branch**: `main` / `/docs`

### 3. Create a Fine-Grained Personal Access Token (PAT) for the Dashboard
To edit `config/hotels.json` and trigger runs from the GitHub Pages UI:
1. Go to **GitHub Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. Restrict it to **Only select repositories** → select this repository.
3. Under **Repository permissions**, grant:
   - **Contents**: Read and write (to read `prices_history.json` and update `hotels.json`)
   - **Actions**: Read and write (to trigger `workflow_dispatch`)
4. Open your GitHub Pages URL, click **⚙️ Settings**, and paste your token, owner, and repo name. The token is stored only in your browser's `localStorage`.

### 4. Customize Schedule
Edit the `cron` expression in `.github/workflows/scrape.yml`:
```yaml
schedule:
  - cron: "15 6,10,14,18 * * *"
```

# AEM Job Mailer — GitHub Actions Setup Guide

Zero servers needed. GitHub runs this free every day at 8 AM EST.

---

## Folder structure to create in your repo

```
your-repo/
├── aem_job_mailer.py
├── requirements.txt
└── .github/
    └── workflows/
        └── aem_jobs.yml
```

---

## Step 1 — Get your 2 free API keys

### A) JSearch API (fetches jobs from all boards)
1. Go to https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch
2. Click **Subscribe** → choose **Basic (Free)** — 200 requests/month
3. Copy the key shown as `X-RapidAPI-Key`

### B) SendGrid (sends the email)
1. Go to https://sendgrid.com → Sign Up free
2. Go to **Settings → API Keys → Create API Key** (Full Access)
3. Copy the key (shown only once!)
4. Go to **Settings → Sender Authentication → Verify a Single Sender**
5. Add any email you own (e.g. your Gmail) and verify it

---

## Step 2 — Create a GitHub repo

1. Go to https://github.com/new
2. Name it `aem-job-tracker` (can be private)
3. Upload these 3 files:
   - `aem_job_mailer.py`
   - `requirements.txt`
   - `.github/workflows/aem_jobs.yml`

---

## Step 3 — Add secrets to GitHub

1. In your repo → **Settings → Secrets and variables → Actions**
2. Click **New repository secret** and add these 3:

| Name | Value |
|---|---|
| `JSEARCH_API_KEY` | your RapidAPI key |
| `SENDGRID_API_KEY` | your SendGrid key |
| `SENDER_EMAIL` | the email you verified in SendGrid |

---

## Step 4 — Test it manually

1. Go to your repo → **Actions** tab
2. Click **AEM Jobs Daily Digest** in the left sidebar
3. Click **Run workflow** → **Run workflow** (green button)
4. Watch the logs — should complete in ~30 seconds
5. Check Rao.chintala28@gmail.com for the email!

---

## That's it!

GitHub will now run this automatically every day at 8:00 AM EST.
No laptop, no server, no cost.

You can monitor runs at:  `github.com/YOUR_USERNAME/aem-job-tracker/actions`

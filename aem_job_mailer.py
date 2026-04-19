"""
AEM Job Search Mailer — GitHub Actions version
================================================
No server needed. GitHub Actions triggers this daily at 8 AM EST.

Dependencies:  pip install requests
Env vars (set as GitHub Secrets):
  JSEARCH_API_KEY   → https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch
  SENDGRID_API_KEY  → https://sendgrid.com (free: 100 emails/day)
  SENDER_EMAIL      → your verified sender email in SendGrid
"""

import os
import sys
import requests
import logging
from datetime import datetime

# ── Config ────────────────────────────────────────────────────────────────────
RECIPIENT_EMAIL  = "Rao.chintala28@gmail.com"
JSEARCH_API_KEY  = os.environ["JSEARCH_API_KEY"]
SENDGRID_API_KEY = os.environ["SENDGRID_API_KEY"]
SENDER_EMAIL     = os.environ["SENDER_EMAIL"]

SEARCH_QUERIES = [
    "AEM backend Java developer",
    "Adobe Experience Manager Java OSGi",
    "AEM architect backend",
    "AEM cloud service Java developer",
    "AEM full stack developer",
    "Adobe Experience Manager frontend HTL",
    "AEM UI developer React",
]

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s")
log = logging.getLogger(__name__)

# ── Fetch Jobs ────────────────────────────────────────────────────────────────

def fetch_jobs(query: str) -> list:
    try:
        resp = requests.get(
            "https://jsearch.p.rapidapi.com/search",
            headers={
                "X-RapidAPI-Key": JSEARCH_API_KEY,
                "X-RapidAPI-Host": "jsearch.p.rapidapi.com"
            },
            params={
                "query": f"{query} United States",
                "page": "1",
                "num_pages": "1",
                "date_posted": "today",
                "country": "us",
            },
            timeout=15
        )
        resp.raise_for_status()
        return resp.json().get("data", [])
    except Exception as e:
        log.warning(f"Fetch error '{query}': {e}")
        return []


def classify(title: str) -> str:
    t = title.lower()
    if any(w in t for w in ["backend", "java", "osgi", "sling", "architect", "api"]):
        return "Backend"
    if any(w in t for w in ["frontend", "front-end", "ui", "htl", "react", "angular"]):
        return "Frontend"
    return "Full Stack"


def normalize(raw: dict) -> dict:
    mn, mx = raw.get("job_min_salary"), raw.get("job_max_salary")
    return {
        "title":   raw.get("job_title", ""),
        "company": raw.get("employer_name", ""),
        "location": f"{raw.get('job_city','')}, {raw.get('job_state','')}".strip(", "),
        "remote":  "Remote" if raw.get("job_is_remote") else "",
        "posted":  (raw.get("job_posted_at_datetime_utc") or "")[:10],
        "salary":  f"${int(mn/1000)}k–${int(mx/1000)}k" if mn and mx else "Not listed",
        "board":   raw.get("job_publisher", ""),
        "url":     raw.get("job_apply_link", "#"),
        "skills":  (raw.get("job_required_skills") or [])[:5],
        "role":    classify(raw.get("job_title", "")),
    }


def fetch_all() -> list:
    seen, jobs = set(), []
    for q in SEARCH_QUERIES:
        raw = fetch_jobs(q)
        log.info(f"  '{q}' → {len(raw)} results")
        for r in raw:
            key = (r.get("job_title", "").lower(), r.get("employer_name", "").lower())
            if key not in seen and key[0]:
                seen.add(key)
                jobs.append(normalize(r))
    jobs.sort(key=lambda j: (0 if j["role"] == "Backend" else 1))
    log.info(f"Total unique jobs: {len(jobs)}")
    return jobs

# ── Build Email ───────────────────────────────────────────────────────────────

ROLE_COLOR = {"Backend": "#e94560", "Frontend": "#0ea5e9", "Full Stack": "#8b5cf6"}


def card(j: dict) -> str:
    color  = ROLE_COLOR.get(j["role"], "#e94560")
    loc    = j["location"] + (" · Remote" if j["remote"] else "")
    skills = "".join(
        f'<span style="background:#f1f5f9;color:#475569;padding:2px 8px;border-radius:14px;font-size:11px;margin-right:4px">{s}</span>'
        for s in (j["skills"] or ["AEM"])
    )
    return f"""
    <div style="background:#fff;border-radius:10px;padding:18px 20px;margin-bottom:12px;border-left:4px solid {color};box-shadow:0 1px 4px rgba(0,0,0,.06)">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:6px">
        <div>
          <h3 style="margin:0 0 3px;color:#1a1a2e;font-size:15px;font-weight:700">{j['title']}</h3>
          <p style="margin:0;color:#64748b;font-size:12px">🏢 {j['company']} &nbsp;|&nbsp; 📍 {loc} &nbsp;|&nbsp; 💰 {j['salary']}</p>
        </div>
        <span style="background:{color}22;color:{color};padding:2px 10px;border-radius:18px;font-size:10px;font-weight:700">{j['role']}</span>
      </div>
      <div style="margin:9px 0">{skills}</div>
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px">
        <span style="font-size:11px;color:#94a3b8">📋 {j['board']} &nbsp;·&nbsp; 🗓 {j['posted']}</span>
        <a href="{j['url']}" style="background:#e94560;color:#fff;padding:5px 14px;border-radius:6px;text-decoration:none;font-size:12px;font-weight:700">Apply →</a>
      </div>
    </div>"""


def build_email(jobs: list) -> tuple:
    date_str = datetime.now().strftime("%A, %B %d, %Y")
    backend  = [j for j in jobs if j["role"] == "Backend"]
    other    = [j for j in jobs if j["role"] != "Backend"]
    subject  = f"🔴 AEM Jobs – {len(jobs)} openings today · {datetime.now().strftime('%b %d')}"

    if not jobs:
        html = f"""<html><body style="font-family:Arial,sans-serif;max-width:600px;margin:40px auto;text-align:center;color:#333">
        <h2 style="color:#e94560">AEM Jobs Digest – {date_str}</h2>
        <p>No new AEM jobs found today. Check back tomorrow!</p></body></html>"""
        return subject, html

    cards_html = "".join(card(j) for j in jobs[:40])

    html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f0f4f8;font-family:'Segoe UI',Arial,sans-serif">
<div style="max-width:660px;margin:24px auto;border-radius:14px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,.10)">
  <div style="background:linear-gradient(135deg,#1a1a2e,#0f3460);padding:30px;text-align:center">
    <div style="font-size:28px;margin-bottom:6px">⚙</div>
    <h1 style="margin:0;color:#fff;font-size:22px;font-weight:800">AEM Jobs Daily Digest</h1>
    <p style="margin:7px 0 0;color:#94a3b8;font-size:12px">{date_str}</p>
  </div>
  <div style="background:#1e293b;padding:14px 28px;display:flex;justify-content:space-around;text-align:center;flex-wrap:wrap;gap:10px">
    <div><div style="font-size:20px;font-weight:800;color:#e94560">{len(jobs)}</div><div style="font-size:10px;color:#64748b">Total Jobs</div></div>
    <div><div style="font-size:20px;font-weight:800;color:#f97316">{len(backend)}</div><div style="font-size:10px;color:#64748b">Backend</div></div>
    <div><div style="font-size:20px;font-weight:800;color:#0ea5e9">{len(other)}</div><div style="font-size:10px;color:#64748b">Frontend / FS</div></div>
    <div><div style="font-size:20px;font-weight:800;color:#8b5cf6">🇺🇸</div><div style="font-size:10px;color:#64748b">US Only</div></div>
  </div>
  <div style="background:#f8fafc;padding:20px 24px">
    <p style="margin:0 0 16px;font-size:13px;color:#475569">Hi Rao! Here are today's freshest AEM openings across LinkedIn, Indeed, Glassdoor, Dice &amp; ZipRecruiter.</p>
    {cards_html}
  </div>
  <div style="background:#1a1a2e;padding:14px;text-align:center">
    <p style="margin:0;font-size:10px;color:#334155">Automated daily digest via GitHub Actions · {RECIPIENT_EMAIL}</p>
  </div>
</div>
</body></html>"""
    return subject, html

# ── Send Email ────────────────────────────────────────────────────────────────

def send_email(subject: str, html: str) -> None:
    resp = requests.post(
        "https://api.sendgrid.com/v3/mail/send",
        headers={
            "Authorization": f"Bearer {SENDGRID_API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "personalizations": [{"to": [{"email": RECIPIENT_EMAIL}]}],
            "from": {"email": SENDER_EMAIL, "name": "AEM Job Tracker"},
            "subject": subject,
            "content": [{"type": "text/html", "value": html}]
        },
        timeout=15
    )
    if resp.status_code in (200, 202):
        log.info(f"✅ Email sent → {RECIPIENT_EMAIL}")
    else:
        log.error(f"❌ SendGrid {resp.status_code}: {resp.text}")
        sys.exit(1)

# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    log.info("AEM Job Mailer starting...")
    jobs          = fetch_all()
    subject, html = build_email(jobs)
    send_email(subject, html)
    log.info("Done.")

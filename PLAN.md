# 🚧 DRAFT: team plan for HackOdisha 6.0

> **This is a draft.** Nothing here is decided until the team agrees on Discord.
> Edit it, comment it, claim a task: commit your changes like for `PARTICIPANTS.md`.
> No project code before the start (Sat 12 Dec, 00:00 IST). Only planning.

---

## 1. The project (angle still being voted)

**HealthMemory: a health companion for elderly parents, no app to install.**

- The parent sends a photo of a prescription or a lab report to a **Telegram bot**.
- The bot extracts the meds, the doses and the lab values, and remembers them.
- It reminds the meds and the water, in **Hindi, Urdu, Odia or English**, by text or voice note.
- If a dose is missed, the **caregiver** (son, daughter) gets an alert.
- Ask it about your own history: "has my sugar gone up since March?"
- It **never diagnoses**. A red flag (chest pain, very high value) → "call your doctor now".

### MVP: must work in the demo video

1. Photo of a prescription/report → structured data (meds, doses, schedule, lab values)
2. Health history stored per user
3. Med reminders sent by the bot at the right time
4. Missed dose → caregiver alert
5. Chat about your own history, with the safety rules
6. Caregiver web page: timeline + charts of the lab values

### Nice to have (only if the MVP is done)

- Voice notes (speech-to-text in, text-to-speech out)
- Drug interaction warning
- One-page summary + QR code for the next doctor visit
- Water tracking

---

## 2. Architecture (proposal)

```
Telegram ──► Bot server (Node.js, always on)
                │  receives messages + photos
                │  node-cron: sends reminders, detects missed doses
                ├──► AI service: extraction (vision LLM) + chat + safety rules
                └──► Supabase (Postgres): users, caregivers, meds, doses, health_records
                         ▲
Caregiver web page (React/Next.js) ── reads the timeline and the charts
```

- **Bot**: Telegram (created in 2 min with @BotFather). WhatsApp needs Meta approval: too slow for 36 h.
- **Server**: one Node.js process, hosted on Railway or Render (check the free tier on the day).
- **Database**: Supabase (free).
- **LLM**: a vision model for the extraction, Featherless for the chat (sponsor prize 👀).
- **LLM gateway: Prune** (official AI partner, "Best Prune Track" 🏆). Every LLM call goes through `https://api.withprune.com/v1` with a Prune API key, our provider keys stay in Prune. One real request unlocks 30 days of Prune Pro for the team. Setup: https://www.withprune.com/hackodisha
- **Memory for the chat**: the user's history goes into the prompt. No vector DB needed for a demo with 5–10 reports.

---

## 3. Task split (claim yours: put your name in the "Owner" column)

### A. Bot & server · Owner: _?_
- [ ] Create the bot with @BotFather, share the token privately (never in the repo)
- [ ] Node.js server: receive text, photos and the `/start` command
- [ ] Onboarding: name, language, caregiver's Telegram
- [ ] Reminders with node-cron + "taken ✅ / skip" buttons
- [ ] Missed dose → alert to the caregiver
- [ ] Deploy on Railway/Render in the first 2 hours (empty bot online)

### B. AI backend · Owner: **Jayesh**
- [ ] Extraction: photo → JSON (meds, dose, times, lab values with units and date)
- [ ] Chat: answer from the user's history, in the user's language
- [ ] Safety rules: never a diagnosis, red flags → doctor/emergency
- [ ] Test set: 5 fake prescriptions and 5 fake lab reports

### C. Memory & timeline · Owner: **Tony**
- [ ] Supabase schema: `users`, `caregivers`, `medications`, `doses`, `health_records`
- [ ] Save the extracted data, build the history for the chat prompt
- [ ] Trends: "glucose went up since March" (compare the values over time)
- [ ] Data API for the caregiver page
- [ ] Demo data: one fake patient with 6 months of history

### D. Caregiver web page · Owner: _?_
- [ ] React/Next.js page: patient list, timeline, one chart per lab value
- [ ] Medication adherence: taken / missed
- [ ] Clean design, works on mobile
- [ ] Deploy on Vercel

### E. Demo, video & submission · Owner: _?_ (+ everyone at the end)
- [ ] Demo script: the story of one parent and one caregiver, 2–3 min
- [ ] Record and edit the video, upload on YouTube
- [ ] README: problem, solution, architecture, how to run, screenshots
- [ ] Devfolio project page

---

## 4. Timeline

| IST (India) | PKT (Pakistan) | UTC-4 (Venezuela) | What |
|---|---|---|---|
| Sat 00:00 → 02:00 | Fri 23:30 → Sat 01:30 | Fri 14:30 → 16:30 | Repo set up, skeletons, first deploy |
| Sat 02:00 → 14:00 | Sat 01:30 → 13:30 | Fri 16:30 → Sat 04:30 | Each one builds their part |
| Sat 14:00 → Sun 00:00 | Sat 13:30 → 23:30 | Sat 04:30 → 14:30 | Connect everything, end-to-end demo |
| Sun 00:00 → 06:00 | Sat 23:30 → Sun 05:30 | Sat 14:30 → 20:30 | Bug fixes, polish, deploy |
| **Sun 06:00** | **Sun 05:30** | **Sat 20:30** | 🧊 **FEATURE FREEZE** |
| Sun 06:00 → 09:00 | Sun 05:30 → 08:30 | Sat 20:30 → 23:30 | Video, README, Devfolio page |
| **Sun 10:00** | **Sun 09:30** | **Sun 00:30** | ✅ **Submit** (2 h margin) |
| Sun 12:00 | Sun 11:30 | Sun 02:30 | Hackathon ends |

---

## 5. Working rules

1. **Small commits, often, everyone.** A repo with one big commit can be disqualified.
2. `git pull --rebase` before every push.
3. **Push before you sleep**, then post a handover on Discord: done / next / broken.
4. **Relay:** Asia sleeps while Venezuela codes (00:00 → 08:00 IST = 14:30 → 22:30 UTC-4).
5. **No secrets in the repo.** API keys and the bot token go in `.env` (in `.gitignore`), shared privately.
6. Everything we submit is built during the 36 h. Libraries, frameworks and APIs are fine.

---

## 6. Before the start (tonight)

- [ ] Everyone registered **individually** on Devfolio (closes Fri 11 Dec, 22:00 IST)
- [ ] Everyone's line in `PARTICIPANTS.md`
- [ ] Vote on the angle (elderly parents + Telegram bot)
- [ ] Owners for A, D and E
- [ ] Accounts ready: Supabase, Railway/Render, Vercel, an LLM API key
- [ ] Prune: sign up with **the email used for the Devfolio submission** (decide who submits), add the provider key, create the Prune API key

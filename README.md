<div align="center">

# AI Resume Analyser

**Upload your resume. Get AI-powered career insights. Build & download an ATS-friendly PDF.**

[![Live App](https://img.shields.io/badge/Live_App-Streamlit_Cloud-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://resumeanalyser-mrxhennyfuc9femfqvernz.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Google Gemini](https://img.shields.io/badge/Google_Gemini-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com/)
[![ReportLab](https://img.shields.io/badge/ReportLab-PDF_Engine-0B57D0?style=for-the-badge&logo=adobeacrobatreader&logoColor=white)](https://www.reportlab.com/)
[![Tests](https://img.shields.io/badge/Tests-201_Passing-2EA44F?style=for-the-badge&logo=pytest&logoColor=white)](#tests)
[![Ruff](https://img.shields.io/badge/Code_Style-Ruff-D7FF64?style=for-the-badge&logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)
[![GitHub](https://img.shields.io/badge/GitHub-Repo-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Soubhagyakulkarni/Resume_Analyser)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen?style=for-the-badge&logo=git&logoColor=white)](#contributing)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

### [Try the Live App](https://resumeanalyser-mrxhennyfuc9femfqvernz.streamlit.app/)

</div>

---

## Overview

**AI Resume Analyser** is a deployed Streamlit web application for evidence-grounded resume analysis, role-matched job recommendations from a Supabase PostgreSQL catalog, skill-gap planning, and session-only ATS-friendly PDF resume building.

> **Note:** This application provides career-development guidance and formatting tools; it does not make hiring decisions or guarantee ATS outcomes.

---

## Key Features

- **Resume Parsing & Validation** — Extracts text from PDF, DOCX, and pasted resume text (up to 100 pages) with file validation and clear handling for scanned/image-only PDFs.
- **Consent-Gated AI Review** — Uses Google Gemini (with automatic model fallback and timeout handling) to summarize strengths, technical/soft skills, experience, and improvement suggestions only after explicit user consent.
- **Job Recommendations & JD Match** — Matches resume skills against live job listings stored in **Supabase PostgreSQL** (seeded and refreshed via **Adzuna API**), with role and location filters.
- **Skill Development Plan** — Ranks priority missing skills by demand across matched listings and surfaces curated learning directions.
- **Resume Builder & PDF Export** — Guided **Create a resume** and **Edit an existing resume** workspace with live preview, completeness checklist, and single-column A4 PDF export powered by **ReportLab** (`Classic`, `Modern`, `Compact` layouts; `Profile/Summary → Education → Skills → Projects → Experience → Certifications` section order).
- **Downloadable Analysis Report** — Exports structured career-guidance feedback as a PDF report.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend / UI** | Streamlit |
| **AI / LLM** | Google Gemini API (`google-genai`, OpenAI option supported) |
| **Database & Auth** | Supabase (PostgreSQL + Supabase Auth) |
| **Job Feed** | Adzuna Jobs API + curated seed catalog |
| **PDF Generation** | ReportLab |
| **Parsing** | `pypdf`, `python-docx` |
| **Testing & Linting** | `pytest`, `ruff` |

---

## Project Structure

```text
Resume_Analyser/
├── app/
│   ├── main.py                  # App entrypoint & navigation
│   ├── config/                  # Settings & environment configuration
│   ├── pages/                   # Analyze, Job Recommendations, Resume Builder, About
│   ├── services/                # App-layer orchestration
│   └── utils/                   # Error handling & helpers
├── integrations/                # Gemini gateway, Adzuna client, Supabase client
├── parsers/                     # PDF/DOCX/text parsing & file validation
├── reports/                     # ReportLab PDF renderers (resume & analysis report)
├── repositories/                # Supabase repositories & SQL migrations
├── services/                    # Core domain logic (analysis, matching, builder)
├── scripts/                     # Catalog refresh & migration utilities
└── tests/                       # Unit, integration, contract, and UI tests
```

---

## How to Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/Soubhagyakulkarni/Resume_Analyser.git
cd Resume_Analyser
```

### 2. Create a virtual environment

```powershell
# Windows (PowerShell)
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Supabase

1. Create a project at [supabase.com](https://supabase.com/dashboard).
2. Open **SQL Editor** and run [`repositories/migrations/003_supabase_job_catalog.sql`](./repositories/migrations/003_supabase_job_catalog.sql).
3. In **Authentication → Email Templates**, include `{{ .Token }}` in **Confirm signup** and **Reset Password** if using the in-app 6-digit verification code flow.
4. Set your Supabase Auth **Site URL** and redirect allowlist to your app URL.
5. Copy your Project URL, anon key, and service-role key from **Project Settings → API** (never expose the service-role key in client code or git).

### 5. Set up environment variables

```powershell
# Windows
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

Fill in `.env`:

```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your_actual_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_ANON_KEY=your_supabase_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key

ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
ADZUNA_COUNTRY_CODE=in
```

- Get a Gemini API key at [aistudio.google.com](https://aistudio.google.com/app/apikey).
- Get Adzuna credentials at [developer.adzuna.com](https://developer.adzuna.com/signup).
- Never commit `.env` (it is already in `.gitignore`).

### 6. Run the app

```powershell
# Windows
.\.venv\Scripts\streamlit.exe run app\main.py
```

```bash
# macOS / Linux
streamlit run app/main.py
```

Open [http://localhost:8501](http://localhost:8501).

---

## Deploying to Streamlit Cloud (Free)

1. Push this repository to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app**.
3. Select `Soubhagyakulkarni/Resume_Analyser` → Branch: `main` → Main file: `app/main.py`.
4. Add your secrets under **Settings → Secrets** using TOML format (`AI_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL = "gemini-3.5-flash"`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, `ADZUNA_COUNTRY_CODE`).
5. Click **Deploy** — future pushes to `main` automatically redeploy the live app.

---

## Job Catalog

The job catalog populates from Adzuna and a curated seed catalog on startup. To refresh manually:

```powershell
python scripts\refresh_adzuna_catalog.py --what "graduate jobs" --where "India" --pages 3
```

Recommendations default to listings posted within the last 30 days (configurable via `JOB_LISTING_MAX_AGE_DAYS` from `1` to `365`).

---

## Tests

```bash
pytest
```

Tests use synthetic resume data, temporary databases, and mocked AI dependencies — no paid API calls are made.

---

## Contributing

Contributions are always welcome! Anyone is encouraged to contribute — especially if you want to help make the **UI cleaner, more responsive, and more intuitive** (Streamlit layouts, custom CSS, mobile responsiveness, accessibility, live resume preview polish, or new PDF templates).

### How to contribute

1. **Fork** this repository.
2. Create a feature branch:
   ```bash
   git checkout -b ui/improve-layout
   ```
3. Make your changes (UI components live under [`app/pages/`](app/pages/) and [`app/main.py`](app/main.py), PDF styling under [`reports/`](reports/)).
4. Run the checks before opening a PR:
   ```bash
   pytest
   ruff check .
   ```
5. Open a **Pull Request** with a short description (and screenshots if your change updates the UI).

---

## Privacy & Security

- Resume text is sent to the configured AI provider **only after explicit user consent**.
- Resume content and builder drafts stay **session-only** — nothing is saved to PostgreSQL.
- Passwords are managed by Supabase Auth; API keys are read from `.env` or Streamlit Secrets.
- Job application URLs are validated as HTTPS links.

---

<div align="center">

Built by **Soubhagya G Kulkarni**

[![GitHub](https://img.shields.io/badge/GitHub-Soubhagyakulkarni-181717?style=for-the-badge&logo=github)](https://github.com/Soubhagyakulkarni)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Soubhagya_Kulkarni-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://linkedin.com/in/soubhagya-g-kulkarni-043120333)

</div>

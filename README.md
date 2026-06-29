<div align="center">

# ⬡ DS Automation Agent

**Upload a CSV. Describe your goal. Get a full data science report in under 90 seconds.**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io)
[![Plotly](https://img.shields.io/badge/Plotly-5.x-3F4F75?style=flat-square&logo=plotly&logoColor=white)](https://plotly.com)
[![Groq](https://img.shields.io/badge/Groq-LLaMA_3.3_70B-F55036?style=flat-square&logo=groq&logoColor=white)](https://groq.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=flat-square)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Active-22C55E?style=flat-square)]()

<br />

<!-- Replace with actual demo GIF -->
<img src="assets/demo.gif" alt="DS Automation Agent Demo" width="860" style="border-radius:12px" />

<br /><br />

[**Live Demo**](#) &nbsp;·&nbsp; [**Report Bug**](https://github.com/maneet-999/ds-automation-agent/issues) &nbsp;·&nbsp; [**Request Feature**](https://github.com/maneet-999/ds-automation-agent/issues)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Screenshots](#screenshots)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Usage](#usage)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Future Improvements](#future-improvements)
- [Contributing](#contributing)
- [License](#license)
- [Contact](#contact)

---

## Overview

DS Automation Agent is a full-stack data science pipeline that takes a raw CSV and a plain-English goal and returns a complete analysis — profiling, intelligent cleaning, exploratory charts, ML model recommendations, and a downloadable PDF report — without writing a single line of code.

Built out of frustration with doing the same profiling-cleaning loop by hand on every new dataset. The goal was a tool that a first-year student or a domain expert could use equally well: upload, describe, done.

**What makes it different from notebook templates or AutoML tools:**

- The LLM is used *only* for planning. It generates a strict Pydantic cleaning schema from real profile statistics — so it never schedules a fill on a column with zero nulls. Pandas does the actual execution.
- Every transform in the audit log reports exact values changed, not vague row counts. "Filled 1,247 nulls" and "filled 0, nothing to do" are actually distinguishable.
- Charts are generated based on statistical sense, not just column count. A boolean column won't get a histogram. A date column will trigger a time-series plot.

---

## Screenshots

<table>
  <tr>
    <td align="center">
      <img src="assets/screenshots/summary.png" width="420" alt="Summary Tab" /><br/>
      <sub><b>Summary Tab — key metrics, health score, and data insights</b></sub>
    </td>
    <td align="center">
      <img src="assets/screenshots/data_profile.png" width="420" alt="Data Profile Tab" /><br/>
      <sub><b>Data Profile — column types, null %, unique counts, flags</b></sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="assets/screenshots/transforms.png" width="420" alt="Transforms Tab" /><br/>
      <sub><b>Transforms — full audit log of every cleaning action applied</b></sub>
    </td>
    <td align="center">
      <img src="assets/screenshots/ml_guidance.png" width="420" alt="ML Guidance Tab" /><br/>
      <sub><b>ML Guidance — task classification and model recommendations</b></sub>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <img src="assets/screenshots/charts.png" width="860" alt="Charts Tab" /><br/>
      <sub><b>Charts — auto-generated EDA charts across 6 sections, 30+ chart types</b></sub>
    </td>
  </tr>
</table>

---

## Features

**Data Profiling**
- Scans every column for types, missing values, outliers, skewness, cardinality, and correlations
- Fully deterministic — no LLM involved
- Detects ID-like columns, boolean columns, and high-cardinality categoricals automatically

**Intelligent Cleaning**
- LLM (Groq / LLaMA 3.3 70B) generates a structured Pydantic cleaning plan from actual profile stats
- A second validation pass drops any hallucinated actions against columns that don't need them
- Pandas executes the plan; every action logs exact counts — filled, capped, dropped, renamed
- Cleaned CSV available for download post-analysis

**Exploratory Data Analysis**
- 30+ chart types generated automatically based on column types and statistical properties
- Histograms, box plots, violin plots, correlation matrices, heatmaps, scatter plots, time series, class distributions, Pareto charts, and more
- Only charts that make sense for the data are rendered

**ML Guidance**
- Classifies the ML task (regression, classification, clustering, etc.) from data shape and goal text
- Recommends 3 models with pros, cons, and reasoning specific to the dataset
- Model Readiness Score based on data quality, missing values, and class balance

**PDF Report**
- Everything above in a single downloadable document — profile stats, cleaning audit, charts, ML recommendations
- Generated with ReportLab; no browser required

**Modern Dashboard**
- 5-tab dark-themed Streamlit interface: Summary, Data Profile, Transforms, Charts, ML Guidance
- Real-time progress updates with a client-side animated progress widget
- Interactive Plotly charts with zoom, hover, and export

---

## Architecture

```
CSV upload  →  FastAPI session  →  background pipeline
                                          │
          ┌───────────────────────────────┼─────────────────────────┐
          ▼                               ▼                         ▼
      Profiler                      LLM Planner                 Cleaner
  (pandas, fully                 (Groq generates            (pandas executes,
   deterministic)               strict Pydantic schema)      logs real counts)
          │                               │                         │
          └───────────────────────────────┼─────────────────────────┘
                                          ▼
                               EDA  →  ML Recommender  →  PDF
                                          │
                                Streamlit polls /status
                                until complete, renders
                                5-tab results dashboard
```

The LLM **only plans**. It never reads or writes data directly. Every execution decision is made deterministically by the backend modules.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend API** | FastAPI, Uvicorn |
| **Data Processing** | pandas, NumPy, SciPy, scikit-learn |
| **LLM** | Groq — `llama-3.3-70b-versatile` (free tier, no billing needed) |
| **PDF Generation** | ReportLab |
| **Frontend** | Streamlit |
| **Charts** | Plotly |
| **Validation** | Pydantic v2 |
| **Session Storage** | In-memory + JSON persistence |

---

## Getting Started

### Prerequisites

- Python 3.10 or higher
- A free [Groq API key](https://console.groq.com) — takes about 30 seconds, no card required

### Installation

**1. Clone the repository**

```bash
git clone https://github.com/maneet-999/ds-automation-agent
cd ds-automation-agent
```

**2. Set up your environment**

```bash
cp .env.example .env
```

Open `.env` and paste your Groq key:

```env
GROQ_API_KEY=gsk_your_key_here
```

**3. Start the backend**

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**4. Start the frontend** (in a second terminal)

```bash
cd frontend
pip install -r requirements.txt
streamlit run streamlit_app.py
```

**5. Open the app**

```
http://localhost:8501
```

---

## Usage

1. **Upload a CSV** — any size up to 500k rows
2. **Describe your goal** — e.g. *"Predict customer churn"* or *"Understand what drives sales"*
3. **Click Run Analysis** — the pipeline starts immediately
4. **Explore the results** across 5 tabs while the PDF and cleaned CSV download in the background

The entire pipeline typically completes in 30–90 seconds depending on dataset size and Groq response time.

---

## API Reference

The backend exposes a clean REST API if you want to integrate the pipeline into your own tools.

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/upload` | Upload CSV + goal string, starts pipeline, returns `session_id` |
| `GET` | `/sessions/{id}/status` | Poll pipeline progress and current step |
| `GET` | `/sessions/{id}/results` | Full JSON output — profile, audit log, ML guidance |
| `GET` | `/sessions/{id}/report` | Download PDF report |
| `GET` | `/sessions/{id}/cleaned-csv` | Download cleaned dataset |
| `GET` | `/health` | Health check |

**Upload example:**

```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@my_data.csv" \
  -F "goal=Predict which customers will churn"
```

**Response:**

```json
{
  "session_id": "c130f59e-de4c-4a3e-b7aa-72051a3f9d4c",
  "status": "processing"
}
```

---

## Project Structure

```
ds-automation-agent/
│
├── backend/
│   ├── api/
│   │   └── routes/
│   │       └── sessions.py         # all API endpoints
│   ├── core/
│   │   ├── config.py               # reads .env via Pydantic Settings
│   │   ├── pipeline.py             # orchestrates all pipeline steps
│   │   └── session_store.py        # in-memory + JSON persistence
│   ├── modules/
│   │   ├── ingestion.py            # CSV parser (handles 11 edge cases)
│   │   ├── profiler.py             # statistical profiling, fully deterministic
│   │   ├── llm_planner.py          # Groq integration + no-op guard
│   │   ├── cleaner.py              # pandas executor, value-level audit log
│   │   └── reporter.py             # ReportLab PDF builder
│   ├── schemas/                    # Pydantic models for pipeline I/O
│   ├── main.py
│   └── requirements.txt
│
├── frontend/
│   ├── streamlit_app.py            # 5-tab dark dashboard + upload page
│   └── requirements.txt
│
├── assets/                         # screenshots and demo GIF for README
│   └── screenshots/
│
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

---

## Future Improvements

- [ ] **Persistent sessions** — PostgreSQL or SQLite backend to survive server restarts
- [ ] **Multi-file support** — join/merge multiple CSVs before profiling
- [ ] **Time-series forecasting** — auto-detect date columns and generate forecasts (Prophet / statsmodels)
- [ ] **Deployment** — Dockerize backend + frontend and deploy to Railway or Render with a single command
- [ ] **Fine-grained LLM control** — let users review and edit the cleaning plan before it executes
- [ ] **Shareable reports** — generate a public URL for each report that anyone can view without the app
- [ ] **Column-level notes** — let users annotate specific columns before the pipeline runs

---

## Contributing

Contributions are welcome. If you spot a bug, have a feature idea, or want to improve the code, here's how:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature-name`)
3. Commit your changes (`git commit -m 'Add: your feature description'`)
4. Push to the branch (`git push origin feature/your-feature-name`)
5. Open a Pull Request

Please keep PRs focused — one feature or fix per PR makes review much faster.

For larger changes, open an issue first to discuss the approach before writing code.

---

## Limitations

- Sessions are in-memory and reset when the server restarts. All results are lost on restart.
- The Groq free tier caps at 14,400 requests/day. Fine for personal or classroom use; not suitable for high-traffic deployment without a paid key.
- Maximum dataset size is 500k rows.
- LLM planning adds 5–10 seconds to the pipeline regardless of dataset size.

---

## License

Distributed under the MIT License. See [`LICENSE`](LICENSE) for details.

---

## Contact

**Maneet Gupta** — First-year B.Sc. (Hons.) Statistics, University of Delhi

[![GitHub](https://img.shields.io/badge/GitHub-maneet--999-181717?style=flat-square&logo=github)](https://github.com/maneet-999)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-maneet--gupta999-0A66C2?style=flat-square&logo=linkedin)](https://linkedin.com/in/maneet-gupta999)
[![Email](https://img.shields.io/badge/Email-2543maneet@gmail.com-EA4335?style=flat-square&logo=gmail&logoColor=white)](mailto:2543maneet@gmail.com)

---

<div align="center">

If this project helped you or you found it interesting, consider leaving a ⭐

</div>

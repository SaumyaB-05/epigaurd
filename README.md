# 🛡️ EpiGuard — AI-Powered Disease Outbreak Intelligence

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)](https://python.org)
[![Google ADK](https://img.shields.io/badge/Google%20ADK-2.3.0-4285F4?logo=google)](https://google.github.io/adk-docs/)
[![Gemini](https://img.shields.io/badge/Gemini-2.5%20Flash-orange?logo=google)](https://ai.google.dev/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.x-FF4B4B?logo=streamlit)](https://streamlit.io)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Kaggle](https://img.shields.io/badge/Kaggle-Agents%20for%20Good-20BEFF?logo=kaggle)](https://kaggle.com)

> **Multi-agent epidemiology AI system** — transforms raw outbreak data into actuarial survival curves, risk scores, and dual-audience public health bulletins in under two minutes.

Built for the **Kaggle AI Agents Capstone 2025 — Agents for Good Track**

---

## 🚨 The Problem

When a disease outbreak begins, the race against time is immediate. Epidemiologists need Case Fatality Rates and doubling times. Hospital administrators need capacity breach projections. Government officials need risk assessments. The public needs clear, calm guidance. And everyone needs it *now* — not after hours of manual calculation and report-writing.

EpiGuard closes that gap: one pipeline, every audience, minutes not days.

---

## ✅ Solution Overview

EpiGuard is a **3-agent AI pipeline** that:

1. Accepts raw outbreak data (cases, deaths, population, region)
2. Calculates core actuarial epidemiology metrics (CFR, doubling time, R₀, HIT)
3. Runs a full SEIR compartmental epidemic model with animated visualization
4. Generates a calibrated risk score (0–100) with historical disease comparison
5. Produces dual-audience outputs: expert technical bulletin + plain-language public advisory + social media updates

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     STREAMLIT DASHBOARD                      │
│  [Analysis] [World Map] [CSV Upload] [Compare] [Chat] [Evals]│
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTP → localhost:8000
                        ▼
┌─────────────────────────────────────────────────────────────┐
│               ADK ORCHESTRATOR AGENT                         │
│                   epiguard_agent                             │
│  Tools: fetch_disease_data | calculate_cfr                   │
│          calculate_doubling_time                             │
└────────────┬──────────────────────────┬────────────────────┘
             │ sub_agent                │ sub_agent
             ▼                          ▼
┌────────────────────────┐  ┌──────────────────────────────┐
│    ANALYST AGENT       │  │    SUMMARY AGENT              │
│    analyst_agent       │  │    summary_agent              │
│                        │  │                               │
│  • calculate_survival_ │  │  • generate_health_bulletin   │
│    curve               │  │  • format_for_social_media    │
│  • score_outbreak_risk │  │                               │
│  • compare_to_         │  │  Output: Expert bulletin +    │
│    historical          │  │  Public advisory + SMS/Twitter│
│                        │  └──────────────────────────────┘
│  Output: Risk score,   │
│  survival curve, R₀,  │
│  HIT, comparison       │
└────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────┐
│              SEIR MODEL + PLOTLY VISUALIZATION               │
│     S(t) | E(t) | I(t) | R(t)  →  Animated epidemic curve  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🤖 Agents & Tools

### Agent 1: `epiguard_agent` (Orchestrator)
| Tool | Description |
|------|-------------|
| `fetch_disease_data(disease, region)` | Structures outbreak query for the pipeline |
| `calculate_cfr(deaths, confirmed_cases)` | CFR = (Deaths ÷ Cases) × 100 with WHO risk classification |
| `calculate_doubling_time(initial, final, days)` | T₂ = ln(2) ÷ [ln(F/I) ÷ D] with spread classification |

### Agent 2: `analyst_agent` (Actuarial Analyst)
| Tool | Description |
|------|-------------|
| `calculate_survival_curve(mortality_rate, days)` | S(t) = (1−q)^t — actuarial life-table survival function |
| `score_outbreak_risk(cases, deaths, population, days, vaccine, airborne)` | Composite 0–100 risk score: CFR (30pts) + attack rate (25pts) + speed (25pts) + modifiers (20pts) |
| `compare_to_historical(cfr, r_number)` | Benchmarks against COVID-19, Ebola, SARS, Dengue, Mpox, Measles, Flu |

### Agent 3: `summary_agent` (Communication Specialist)
| Tool | Description |
|------|-------------|
| `generate_health_bulletin(disease, region, risk_level, cfr, key_findings)` | Dual-audience bulletin: expert technical + plain-language public |
| `format_for_social_media(disease, region, risk_level, key_fact)` | Twitter/X, WhatsApp, and SMS formatted alerts |

---

## 📐 Key Formulas

| Metric | Formula |
|--------|---------|
| Case Fatality Rate | `CFR = (Deaths ÷ Cases) × 100` |
| Doubling Time | `T₂ = ln(2) ÷ [ln(Final/Initial) ÷ Days]` |
| Basic Reproduction Number | `R₀ = e^(r × T_serial)` |
| Herd Immunity Threshold | `HIT = (1 − 1/R₀) × 100` |
| Actuarial Survival | `S(t) = (1 − q)^t` |
| SEIR Model | `dS=−βSI/N · dE=βSI/N−σE · dI=σE−γI · dR=γI` |

---

## 📁 Project Structure

```
epiguard/
├── dashboard.py          # Streamlit frontend (6 tabs)
├── evals.py              # Standalone ADK eval runner
├── README.md             # This file
├── requirements.txt      # Python dependencies
├── .env                  # API keys (never commit this)
└── agents/
    ├── epiguard_agent/
    │   └── agent.py      # Orchestrator + CFR/doubling tools
    ├── analyst_agent/
    │   └── agent.py      # Survival analysis + risk scoring
    └── summary_agent/
        └── agent.py      # Health bulletins + social media
```

---

## ⚡ Quick Start

### Prerequisites
- Python 3.11+
- Google AI API key from [aistudio.google.com](https://aistudio.google.com)

### 1. Clone and set up environment
```bash
git clone https://github.com/your-username/epiguard.git
cd epiguard
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure API key
```bash
# Create .env file — NEVER commit this file
echo "GOOGLE_API_KEY=your_api_key_here" > .env
```

### 4. Start the ADK agent server
```bash
cd agents/epiguard_agent
adk web
# Server starts at http://localhost:8000
```

### 5. Launch the dashboard
```bash
# In a new terminal, from the epiguard/ root:
streamlit run dashboard.py
# Opens at http://localhost:8501
```

---

## 🖥️ Dashboard Tabs

| Tab | Description |
|-----|-------------|
| 📈 Analysis | SEIR model, animated epidemic curve, hospital breach, PDF export |
| 🌍 World Map | Choropleth of 20 reference outbreaks by CFR or log(cases) |
| 📁 Upload Data | CSV drag-and-drop with auto-detection of case/death columns |
| ⚔️ Compare | Side-by-side dual outbreak comparison with SEIR and metrics table |
| 🤖 AI Agent | Full multi-agent chat with ADK or direct Gemini fallback |
| 🧪 Evals | 5-scenario eval suite with keyword scoring and pass/fail chips |

---

## 🎓 Course Concepts Demonstrated

| Concept | Where | How |
|---------|-------|-----|
| Multi-Agent System (ADK) | `agents/*/agent.py` | 3 specialized agents with sub-agent orchestration |
| Custom Agent Tools | `analyst_agent/agent.py` | 8+ Python functions registered as ADK tools |
| Agent Specialization | All agents | Distinct roles: orchestrator / analyst / communicator |
| Security | `dashboard.py`, `.env` | API keys in env vars + session state only, never in code |
| Deployability | `dashboard.py` | Streamlit + ADK web server, separated UI/agent layers |
| Tool Selection | `analyst_agent` | Agent dynamically selects relevant tools based on context |
| Dual-Audience Output | `summary_agent` | Expert bulletin + public advisory from same analysis |
| Structured Data Handoff | `epiguard_agent` | Validated metrics passed as structured dicts between agents |
| Eval / Testing | `evals.py`, Evals tab | 5 test scenarios with keyword scoring and timing |

---

## 🛠️ Tech Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| Google ADK | 2.3.0 | Multi-agent orchestration framework |
| Gemini 2.5 Flash | `gemini-2.5-flash` | LLM for all 3 agents |
| Streamlit | 1.x | Web dashboard frontend |
| Plotly | 5.x | Interactive + animated charts |
| Pandas | 2.x | Data processing, CSV handling |
| Requests | 2.x | ADK REST API communication |
| google-generativeai | Latest | Direct Gemini fallback mode |
| Python-dotenv | 1.x | Secure environment variable loading |
| Math (stdlib) | — | SEIR ODE solver, actuarial calculations |

---

## 🔒 Security

- API keys loaded **only** from `.env` file using `python-dotenv`
- Keys stored in **Streamlit session state only** during runtime
- Keys are **never** written to code, logs, or outputs
- `.env` is in `.gitignore` — never committed to repository
- Dashboard shows: *"The key lives only in this browser session"*

---

## 👤 Author

**Saumya Bajaj** — BSc Computer Science & Actuarial Science

The actuarial science background directly informs EpiGuard's mathematical core: survival functions S(t) = (1−q)^t from life contingencies are applied to model disease mortality, while the risk scoring methodology mirrors actuarial composite rating systems used in insurance.

---

## 📄 License

MIT License

---

## 🙏 Acknowledgements

- **Google** for the Agent Development Kit and Gemini API
- **Kaggle** for the AI Agents Intensive course and capstone
- **WHO** and **CDC** for epidemiological reference data
- **Our World in Data** for historical outbreak datasets

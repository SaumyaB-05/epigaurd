# 🦠 EpiGuard — Public Health Epidemiology Multi-Agent System

> Built for the Kaggle AI Agents Capstone 2026 | Track: Agents for Good

![Python](https://img.shields.io/badge/Python-3.11-blue)
![ADK](https://img.shields.io/badge/Google%20ADK-2.3.0-green)
![Gemini](https://img.shields.io/badge/Gemini-2.5--flash-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 🚨 The Problem

Disease outbreaks spread faster than information.

Public health officials and researchers face three major challenges:

- **Fragmented data** — disease statistics are scattered across WHO, CDC, 
  and regional health agencies with no unified analysis
- **Complex calculations** — Case Fatality Rates, survival curves, and 
  doubling times require specialist actuarial knowledge most officials lack
- **Communication gap** — technical epidemiology reports are inaccessible 
  to the general public who need to make informed decisions

Every hour of delayed analysis costs lives.

---

## 💡 The Solution

**EpiGuard** is a multi-agent AI system that:

1. Calculates key epidemiology metrics instantly (CFR, doubling time)
2. Performs actuarial survival analysis using life table methods
3. Scores outbreak risk on a 0-100 scale with WHO-aligned classifications
4. Generates public health bulletins in both technical and plain-English formats
5. Compares outbreaks to historical diseases for context

Built using Google's Agent Development Kit (ADK) with Gemini 2.5 Flash.

---

## 🏗️ Architecture
User Query

│

▼

┌─────────────────────────────┐

│     EpiGuard Orchestrator   │  ← Main agent, routes requests

│      (epiguard_agent)       │

│                             │

│  Tools:                     │

│  • fetch_disease_data()     │

│  • calculate_cfr()          │

│  • calculate_doubling_time()│

└────────────┬────────────────┘

│

┌────────┴────────┐

│                 │

▼                 ▼

┌──────────────┐  ┌──────────────────┐

│   Analyst    │  │  Summary Writer  │

│    Agent     │  │      Agent       │

│              │  │                  │

│ Tools:       │  │ Tools:           │

│ • survival   │  │ • health_        │

│   curve()   │  │   bulletin()     │

│ • score     │  │ • social_        │

│   outbreak() │  │   media()        │

│ • compare_   │  │                  │

│   historical()│  │                  │

└──────────────┘  └──────────────────┘
### Agent Responsibilities

| Agent | Role | Key Tools |
|---|---|---|
| `epiguard_agent` | Orchestrator — receives user query, calculates basic metrics, routes to specialists | CFR calculator, doubling time |
| `analyst_agent` | Specialist — performs deep actuarial analysis | Survival curves, risk scoring, historical comparison |
| `summary_agent` | Communicator — converts analysis to readable bulletins | Health bulletins, social media formats |

---

## 🔬 Actuarial Science Methods Used

This project uses BSc Actuarial Science methods applied to epidemiology:

| Method | Formula | Use |
|---|---|---|
| Case Fatality Rate | `CFR = (Deaths/Cases) × 100` | Measure disease lethality |
| Doubling Time | `T = ln(2) / growth_rate` | Measure spread speed |
| Survival Probability | `S(t) = (1 - q)^t` | Project mortality over time |
| Force of Mortality | `μ = -ln(S(t))/t` | Actuarial hazard rate |
| Attack Rate | `AR = (Cases/Population) × 100,000` | Measure outbreak scale |

---

## ✅ Key Concepts Demonstrated

| Concept | Where |
|---|---|
| Multi-agent system (ADK) | 3 agents with orchestrator routing |
| MCP Server | `mcp_server/disease_data_server.py` |
| Agent Skills | Agents CLI used for scaffolding |
| Security features | API keys in `.env`, never committed |

---

## 🚀 Setup Instructions

### Prerequisites
- Python 3.10 or higher
- Google AI Studio API key (free at aistudio.google.com)
- Git

### Installation

**Step 1: Clone the repository**
```bash
git clone https://github.com/SaumyaB-05/epigaurd.git
cd epigaurd
```

**Step 2: Create virtual environment**
```bash
python -m venv .venv

# Windows:
.venv\Scripts\activate.bat

# Mac/Linux:
source .venv/bin/activate
```

**Step 3: Install dependencies**
```bash
pip install google-adk
```

**Step 4: Set up API key**
```bash
# Copy the example env file
cp agents/.env.example agents/.env

# Open agents/.env and add your Gemini API key:
# GOOGLE_API_KEY="your_key_here"
```

**Step 5: Run EpiGuard**
```bash
adk web agents
```

**Step 6: Open in browser**
http://127.0.0.1:8000

Select `epiguard_agent` and start querying!

---

## 💬 Example Queries

Once running, try these prompts:

**Basic CFR calculation:**
Calculate CFR for a disease with 500 deaths and 25000 cases
**Full outbreak analysis:**
Analyze a cholera outbreak in East Africa with 2000 cases,
80 deaths, population 1 million, active for 45 days.
Give me full analysis and public health bulletin.
**Survival analysis:**
Calculate survival curve for a disease with 4% daily
mortality rate over 90 days
---

## 📁 Project Structure
epigaurd/
├── README.md                          ← This file
├── .gitignore                         ← Protects API keys
├── LICENSE                            ← MIT License
├── agents/
│   ├── .env.example                   ← API key template
│   ├── epiguard_agent/
│   │   ├── agent.py                   ← Orchestrator agent
│   │   ├── init.py
│   │   └── .gitignore
│   ├── analyst_agent/
│   │   ├── agent.py                   ← Actuarial analyst
│   │   └── init.py
│   └── summary_agent/
│       ├── agent.py                   ← Public health writer
│       └── init.py
├── mcp_server/
│   └── disease_data_server.py         ← MCP tools server
├── skills/
└── demo/
└── demo_video_link.txt            ← YouTube demo link

## 👩‍💻 About the Developer

Built by **Saumya Bajaj** — BSc Computer Science & Actuarial Science student
The actuarial science methods in this project (survival analysis, 
life tables, force of mortality) come directly from my BSc coursework, 
applied here to real-world public health challenges.
---
## 📄 License
MIT License — see LICENSE file for details.
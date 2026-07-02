"""
EpiGuard — Disease Outbreak Intelligence Dashboard
===================================================
Author: Saumya Bajaj — BSc CS & Actuarial Science
Run:    streamlit run dashboard.py
ADK:    cd agents/epiguard_agent && adk web
"""

import math, json, uuid, re, io, base64
import requests
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from datetime import datetime

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="EpiGuard — Outbreak Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# THEMES
# ─────────────────────────────────────────────────────────────────────────────
DARK = {
    "bg": "#0d1117", "sidebar_bg": "#161b22", "card_bg": "#161b22",
    "border": "#30363d", "border2": "#21262d", "text": "#e6edf3",
    "text_dim": "#8b949e", "hover_bg": "#21262d",
    "chat_user_bg": "#1f2937", "chat_agent_bg": "#161b22",
    "chat_err_bg": "#2d1b1b", "plot_bg": "#0d1117",
    "legend_bg": "#161b22", "grid": "#21262d",
    "header_grad": "linear-gradient(135deg,#1a1f2e 0%,#0d1117 100%)",
    "toggle_label": "☀️  Light Mode", "name": "dark",
}
LIGHT = {
    "bg": "#f0f2f6", "sidebar_bg": "#e8eaed", "card_bg": "#ffffff",
    "border": "#d0d7de", "border2": "#e1e4e8", "text": "#1f2328",
    "text_dim": "#656d76", "hover_bg": "#e6eaef",
    "chat_user_bg": "#dbeafe", "chat_agent_bg": "#ffffff",
    "chat_err_bg": "#fee2e2", "plot_bg": "#ffffff",
    "legend_bg": "#f8f9fa", "grid": "#e1e4e8",
    "header_grad": "linear-gradient(135deg,#ffffff 0%,#f0f2f6 100%)",
    "toggle_label": "🌙  Dark Mode", "name": "light",
}

# ─────────────────────────────────────────────────────────────────────────────
# SCENARIOS
# ─────────────────────────────────────────────────────────────────────────────
SCENARIOS = {
    "🦠 COVID-19 — Maharashtra, India (2021 Delta wave)": {
        "disease": "COVID-19", "region": "Maharashtra, India", "iso": "IND",
        "cases": 31200, "deaths": 385, "population": 112400000,
        "initial_cases": 18000, "final_cases": 31200, "days_elapsed": 14,
        "serial_interval": 5.1, "incubation": 5.1, "infectious": 4.0,
        "query": (
            "Analyze COVID-19 outbreak in Maharashtra, India: 31,200 cases, 385 deaths. "
            "Calculate CFR, R₀, run SEIR simulation, predict hospital breach, public bulletin."
        ),
    },
    "🩸 Ebola — DRC Congo (2019)": {
        "disease": "Ebola", "region": "DRC Congo", "iso": "COD",
        "cases": 3481, "deaths": 2299, "population": 95000000,
        "initial_cases": 1000, "final_cases": 3481, "days_elapsed": 30,
        "serial_interval": 15.3, "incubation": 8.0, "infectious": 6.0,
        "query": (
            "Analyze 2019 Ebola outbreak DRC Congo: 3,481 cases, 2,299 deaths. "
            "CFR, R₀, survival curve, risk score, expert + public bulletins."
        ),
    },
    "🦟 Dengue — Bangladesh (2023)": {
        "disease": "Dengue", "region": "Bangladesh", "iso": "BGD",
        "cases": 300000, "deaths": 1500, "population": 170000000,
        "initial_cases": 50000, "final_cases": 300000, "days_elapsed": 45,
        "serial_interval": 14.0, "incubation": 5.0, "infectious": 7.0,
        "query": (
            "Analyze 2023 Dengue outbreak Bangladesh: 300,000 cases, 1,500 deaths. "
            "CFR, doubling time, SEIR projection, herd immunity, public bulletin."
        ),
    },
    "💊 Mpox — Global (2022)": {
        "disease": "Mpox", "region": "Global", "iso": "WORLD",
        "cases": 85000, "deaths": 90, "population": 8000000000,
        "initial_cases": 5000, "final_cases": 85000, "days_elapsed": 90,
        "serial_interval": 9.8, "incubation": 7.0, "infectious": 4.0,
        "query": (
            "Analyze 2022 global Mpox: 85,000 cases, 90 deaths. "
            "CFR, R₀, SEIR, herd immunity threshold, WHO expert + public bulletins."
        ),
    },
}

# ─────────────────────────────────────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────────────────────────────────────
_DEFAULTS = {
    "theme": "dark", "api_key": "", "use_direct": False,
    "adk_session_id": None, "chat_history": [],
    "scenario": list(SCENARIOS.keys())[0],
    "loaded": SCENARIOS[list(SCENARIOS.keys())[0]],
    "csv_df": None, "csv_name": "",
    "eval_results": None,
    "cmp_a": {"disease":"COVID-19","region":"India","cases":31200,"deaths":385,
               "population":112400000,"initial_cases":18000,"final_cases":31200,
               "days_elapsed":14,"serial_interval":5.1,"incubation":5.1,"infectious":4.0},
    "cmp_b": {"disease":"Ebola","region":"DRC Congo","cases":3481,"deaths":2299,
               "population":95000000,"initial_cases":1000,"final_cases":3481,
               "days_elapsed":30,"serial_interval":15.3,"incubation":8.0,"infectious":6.0},
}
for k, v in _DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

T = DARK if st.session_state.theme == "dark" else LIGHT

# ─────────────────────────────────────────────────────────────────────────────
# MARKDOWN → HTML
# ─────────────────────────────────────────────────────────────────────────────
def md_to_html(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r'\\#', '#', text)
    text = re.sub(r'(?m)^---+$', '<hr style="border-color:#30363d;margin:8px 0">', text)
    text = re.sub(r'(?m)^###\s+(.+)$',
        r'<p style="font-weight:700;font-size:1rem;margin:8px 0 2px 0">\1</p>', text)
    text = re.sub(r'(?m)^##\s+(.+)$',
        r'<p style="font-weight:700;font-size:1.05rem;margin:10px 0 3px 0">\1</p>', text)
    text = re.sub(r'(?m)^#\s+(.+)$',
        r'<p style="font-weight:700;font-size:1.1rem;margin:10px 0 4px 0">\1</p>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<em>\1</em>', text)
    text = re.sub(r'`([^`]+)`',
        r'<code style="background:rgba(0,0,0,.25);padding:1px 5px;'
        r'border-radius:4px;font-size:.85em">\1</code>', text)
    text = re.sub(r'(?m)^(\d+)\.\s+(.+)$',
        r'<div style="margin:3px 0 3px 8px"><span style="color:#58a6ff;'
        r'font-weight:600">\1.</span> \2</div>', text)
    text = re.sub(r'(?m)^[-•]\s+(.+)$',
        r'<div style="margin:3px 0 3px 8px"><span style="color:#e63946">▸</span> \1</div>', text)
    text = text.replace('\n', '<br>')
    text = re.sub(r'(<br>){3,}', '<br><br>', text)
    return text

# ─────────────────────────────────────────────────────────────────────────────
# CSS
# ─────────────────────────────────────────────────────────────────────────────
def inject_css(t):
    st.markdown(f"""<style>
  /* ── Base ── */
  .stApp, .stApp > div, .block-container, div[data-testid="stAppViewContainer"],
  div[data-testid="stMain"], div[data-testid="stVerticalBlock"]{{
    background-color:{t['bg']} !important;color:{t['text']};}}
  section[data-testid="stSidebar"]{{background-color:{t['sidebar_bg']} !important;}}
  section[data-testid="stSidebar"] *{{color:{t['text']} !important;}}

  /* ── Inputs & Textareas ── */
  div[data-testid="stTextInput"] input,
  div[data-testid="stNumberInput"] input,
  div[data-testid="stTextArea"] textarea,
  .stTextArea textarea,
  textarea{{
    background-color:{t['card_bg']} !important;
    color:{t['text']} !important;
    border-color:{t['border']} !important;}}

  /* ── Selectbox / dropdown ── */
  div[data-testid="stSelectbox"] > div > div{{
    background-color:{t['card_bg']} !important;
    color:{t['text']} !important;
    border-color:{t['border']} !important;}}

  /* ── ALL buttons (regular + form submit) ── */
  .stButton button,
  .stFormSubmitButton button,
  div[data-testid="stFormSubmitButton"] button{{
    background:{t['hover_bg']} !important;
    color:{t['text']} !important;
    border:1px solid {t['border']} !important;
    border-radius:6px !important;
    font-size:.8rem !important;
    transition:all .18s;}}
  .stButton button:hover,
  .stFormSubmitButton button:hover,
  div[data-testid="stFormSubmitButton"] button:hover{{
    background:{t['border']} !important;
    border-color:#e63946 !important;
    color:#e63946 !important;}}

  /* ── Theme toggle button special style ── */
  .theme-toggle button{{
    background:transparent !important;
    border:1px solid {t['border']} !important;
    border-radius:20px !important;
    padding:4px 14px !important;
    font-size:.78rem !important;
    color:{t['text_dim']} !important;}}
  .theme-toggle button:hover{{border-color:#e63946 !important;color:#e63946 !important;}}

  /* ── Tabs ── */
  div[data-testid="stTabs"] button{{
    color:{t['text_dim']} !important;
    background:transparent !important;
    border:none !important;}}
  div[data-testid="stTabs"] button[aria-selected="true"]{{
    color:{t['text']} !important;
    border-bottom:2px solid #e63946 !important;}}
  div[data-testid="stTabs"] button:hover{{color:{t['text']} !important;}}

  /* ── Inline code chips (formula chips, st.markdown code) ── */
  .stMarkdown code, .stText code, code{{
    background:{t['border2']} !important;
    color:{t['text']} !important;
    border-radius:4px;
    padding:1px 6px;
    font-size:.83em;}}

  /* ── Form container ── */
  div[data-testid="stForm"]{{
    background:{t['card_bg']} !important;
    border:1px solid {t['border']} !important;
    border-radius:8px;}}

  /* ── Expander ── */
  div[data-testid="stExpander"]{{
    background:{t['card_bg']} !important;
    border:1px solid {t['border']} !important;}}
  div[data-testid="stExpander"] summary span{{color:{t['text']} !important;}}

  /* ── Metric widget ── */
  div[data-testid="stMetric"] label,
  div[data-testid="stMetric"] div{{color:{t['text']} !important;}}

  /* ── General text ── */
  p, h1, h2, h3, h4, label, span, li, td, th{{color:{t['text']};}}

  /* ── Custom classes ── */
  .eg-header{{background:{t['header_grad']};border-left:4px solid #e63946;
    padding:16px 22px 10px;border-radius:8px;margin-bottom:18px;}}
  .eg-title{{font-size:1.9rem;font-weight:700;color:#e63946;letter-spacing:2px;margin:0;}}
  .eg-subtitle{{font-size:.82rem;color:{t['text_dim']};margin:4px 0 0;}}
  .metric-card{{background:{t['card_bg']};border:1px solid {t['border']};
    border-radius:10px;padding:13px 16px;text-align:center;}}
  .metric-label{{font-size:.70rem;color:{t['text_dim']};text-transform:uppercase;
    letter-spacing:1px;margin-bottom:4px;}}
  .metric-value{{font-size:1.85rem;font-weight:700;}}
  .metric-sub{{font-size:.73rem;color:{t['text_dim']};margin-top:2px;}}
  .c-red{{color:#e63946;}}.c-orange{{color:#f4a261;}}.c-yellow{{color:#e9c46a;}}
  .c-green{{color:#2dc653;}}.c-blue{{color:#58a6ff;}}
  .section-header{{font-size:.78rem;font-weight:600;color:{t['text_dim']};
    text-transform:uppercase;letter-spacing:1.5px;
    border-bottom:1px solid {t['border2']};padding-bottom:6px;margin-bottom:14px;}}
  .chat-user{{background:{t['chat_user_bg']};border-radius:8px;padding:10px 14px;
    margin:6px 0;border-left:3px solid #58a6ff;font-size:.9rem;color:{t['text']};}}
  .chat-agent{{background:{t['chat_agent_bg']};border:1px solid {t['border']};
    border-radius:8px;padding:10px 14px;margin:6px 0;border-left:3px solid #e63946;
    font-size:.87rem;line-height:1.6;color:{t['text']};}}
  .chat-direct{{background:{t['chat_agent_bg']};border:1px solid {t['border']};
    border-radius:8px;padding:10px 14px;margin:6px 0;border-left:3px solid #7c3aed;
    font-size:.87rem;line-height:1.6;color:{t['text']};}}
  .chat-error{{background:{t['chat_err_bg']};border-left:3px solid #e63946;
    border-radius:8px;padding:10px 14px;margin:6px 0;font-size:.84rem;color:#c0392b;}}
  .chat-label{{font-size:.68rem;color:{t['text_dim']};margin-bottom:4px;}}
  .chat-scroll{{max-height:460px;overflow-y:auto;padding-right:4px;}}
</style>""", unsafe_allow_html=True)

inject_css(T)

# ─────────────────────────────────────────────────────────────────────────────
# ADK / GEMINI HELPERS
# ─────────────────────────────────────────────────────────────────────────────
ADK_BASE = "http://localhost:8000"
APP_NAME = "epiguard_agent"
USER_ID  = "dashboard_user"

def create_adk_session() -> str:
    sid = str(uuid.uuid4())
    try:
        r = requests.post(f"{ADK_BASE}/apps/{APP_NAME}/users/{USER_ID}/sessions",
                          headers={"Content-Type":"application/json"}, json={}, timeout=5)
        if r.status_code in (200, 201):
            d = r.json()
            s = d.get("id") or d.get("session", {}).get("id")
            if s: return s
    except Exception: pass
    return sid

if st.session_state.adk_session_id is None:
    st.session_state.adk_session_id = create_adk_session()

def check_adk_alive() -> bool:
    try:
        return requests.get(f"{ADK_BASE}/list-apps", timeout=3).status_code == 200
    except: return False

def query_agent(session_id, message) -> str:
    payload = {"app_name": APP_NAME, "user_id": USER_ID, "session_id": session_id,
               "new_message": {"role": "user", "parts": [{"text": message}]}}
    try:
        r = requests.post(f"{ADK_BASE}/run", headers={"Content-Type":"application/json"},
                          json=payload, timeout=180)
        if r.status_code != 200:
            try: err = json.dumps(r.json(), indent=2)[:500]
            except: err = r.text[:500]
            return (f"⚠️ ADK error {r.status_code}\n```\n{err}\n```\n"
                    f"💡 Enable **Direct Gemini** in sidebar if ADK is unavailable.")
        events = r.json()
        if not isinstance(events, list): return f"⚠️ Unexpected format: {str(events)[:300]}"
        for ev in reversed(events):
            c = ev.get("content", {})
            if c.get("role") == "model":
                texts = [p.get("text","") for p in c.get("parts",[]) if p.get("text")]
                t = "\n".join(texts).strip()
                if t: return t
        return "✅ Pipeline completed — no final text captured."
    except requests.exceptions.ConnectionError:
        return ("❌ ADK offline. Start with:\n```\ncd agents/epiguard_agent\nadk web\n```\n"
                "Or use **Direct Gemini** in the sidebar.")
    except requests.exceptions.Timeout: return "⏱️ Timed out after 180s."
    except Exception as e: return f"⚠️ Error: {e}"

def query_gemini_direct(api_key, message) -> str:
    try:
        import google.generativeai as genai
    except ImportError:
        return "⚠️ Run: `pip install google-generativeai`"
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash", system_instruction=(
            "You are EpiGuard — an AI epidemiology intelligence system combining "
            "actuarial science with public health analysis. Provide structured analysis "
            "with clearly labelled metrics, formulas, and actionable recommendations. "
            "Use emoji risk indicators 🟢🟡🟠🔴 where appropriate."))
        return model.generate_content(message).text
    except Exception as e:
        err = str(e)
        if "API_KEY_INVALID" in err or "invalid" in err.lower():
            return "❌ Invalid API key — check https://aistudio.google.com/app/apikey"
        return f"⚠️ Gemini error: {err}"

# ─────────────────────────────────────────────────────────────────────────────
# EPIDEMIOLOGY FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────
def calc_cfr(deaths, cases): return round((deaths/cases)*100,2) if cases>0 else 0.0

def calc_doubling_time(i, f, d):
    if f<=i or d<=0: return None
    r = math.log(f/i)/d
    return round(math.log(2)/r,1) if r>0 else None

def calc_r0(i, f, d, si):
    if f<=i or d<=0: return None
    r = math.log(f/i)/d
    return round(math.exp(r*si),2)

def run_seir(N, I0, r0, inc, inf, days=180, iv_day=0, iv_pct=0.0):
    sigma=1/inc; gamma=1/inf; beta=r0*gamma
    E0=int(I0*inc); S,E,I,R=float(max(0,N-I0-E0)),float(E0),float(I0),0.0
    rows=[]; pk,pk_day=0,0
    for day in range(1,days+1):
        b=beta*(1-iv_pct/100) if iv_day>0 and day>=iv_day else beta
        nE=b*S*I/N; nI=sigma*E; nR=gamma*I
        S=max(0.,S-nE); E=max(0.,E+nE-nI); I=max(0.,I+nI-nR); R+=nR
        if I>pk: pk,pk_day=I,day
        rows.append({"day":day,"S":int(S),"E":int(E),"I":int(I),"R":int(R)})
    return pd.DataFrame(rows),int(pk),pk_day

def survival_curve(cfr,days=90):
    q=cfr/100
    return pd.DataFrame([{"day":d,"survival":round((1-q)**d*100,2)}
                          for d in range(0,min(days+1,91))])

def case_projection(cur, dt, days=180, pop=0):
    return pd.DataFrame([{"day":d,"cases":int(min(cur*(2**(d/dt)),pop or 1e12))}
                          for d in range(0,days+1)])

def risk_color(cfr):
    if cfr<0.1: return "#2dc653","Very Low"
    if cfr<1.0: return "#2dc653","Low"
    if cfr<5.0: return "#e9c46a","Moderate"
    if cfr<15.: return "#f4a261","High"
    return "#e63946","Very High"

def r0_color(r0):
    if r0 is None: return "#8b949e"
    if r0<1: return "#2dc653"
    if r0<1.5: return "#e9c46a"
    if r0<2.5: return "#f4a261"
    return "#e63946"

# ─────────────────────────────────────────────────────────────────────────────
# PDF / HTML EXPORT
# ─────────────────────────────────────────────────────────────────────────────
def generate_html_report(disease, region, cases, deaths, cfr, cfr_label,
                          r0, doubling, peak_I, peak_day, hit,
                          attack_rate, avail_hosp, avail_icu, h_status, i_status):
    now = datetime.now().strftime("%Y-%m-%d %H:%M UTC")
    risk_emoji = {"Very Low":"🟢","Low":"🟢","Moderate":"🟡","High":"🟠","Very High":"🔴"}.get(cfr_label,"⚪")
    rows = [
        ("Confirmed Cases",       f"{cases:,}"),
        ("Confirmed Deaths",      f"{deaths:,}"),
        ("Case Fatality Rate",    f"{cfr}% ({cfr_label})"),
        ("Reproduction Number R₀",str(r0) if r0 else "—"),
        ("Doubling Time",         f"{doubling}d" if doubling else "—"),
        ("SEIR Peak Infections",  f"{peak_I:,} (Day {peak_day})"),
        ("Herd Immunity Threshold",f"{hit}%" if hit else "—"),
        ("Attack Rate",           f"{attack_rate}%"),
        ("Hospital Capacity",     h_status.replace("🔴","⚠").replace("🟢","✓")),
        ("ICU Capacity",          i_status.replace("🔴","⚠").replace("🟢","✓")),
    ]
    rows_html = "".join(
        f'<tr style="background:{"#f8f9fa" if i%2==0 else "#fff"}">'
        f'<td style="padding:8px 12px;font-weight:600;color:#555">{k}</td>'
        f'<td style="padding:8px 12px;color:#1a1a2e">{v}</td></tr>'
        for i,(k,v) in enumerate(rows))
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<title>EpiGuard Report — {disease} ({region})</title>
<style>
  body{{font-family:Arial,sans-serif;margin:40px;color:#1a1a2e;background:#fff;}}
  h1{{color:#e63946;font-size:2rem;border-bottom:3px solid #e63946;padding-bottom:8px;}}
  h2{{color:#555;font-size:1rem;font-weight:normal;margin-top:4px;}}
  .badge{{display:inline-block;padding:4px 14px;border-radius:20px;
    font-weight:700;font-size:1.1rem;
    background:{"#fee2e2" if cfr_label in ("High","Very High") else "#f0fdf4"};
    color:{"#e63946" if cfr_label in ("High","Very High") else "#2dc653"};
    border:2px solid {"#e63946" if cfr_label in ("High","Very High") else "#2dc653"};}}
  table{{border-collapse:collapse;width:100%;margin-top:20px;}}
  th{{background:#e63946;color:#fff;padding:10px 12px;text-align:left;}}
  .footer{{margin-top:40px;font-size:.8rem;color:#aaa;border-top:1px solid #eee;padding-top:12px;}}
  @media print{{body{{margin:20px;}}}}
</style>
</head><body>
<h1>🛡️ EpiGuard Analysis Report</h1>
<h2>{disease} &nbsp;|&nbsp; {region} &nbsp;|&nbsp; {now}</h2>
<p>Risk Level: <span class="badge">{risk_emoji} {cfr_label}</span></p>
<table>
  <thead><tr><th>Metric</th><th>Value</th></tr></thead>
  <tbody>{rows_html}</tbody>
</table>
<h3 style="margin-top:30px;color:#e63946">Formulas Applied</h3>
<pre style="background:#f8f9fa;padding:14px;border-radius:6px;font-size:.85rem">
CFR   = Deaths ÷ Cases × 100
T₂    = ln(2) ÷ [ln(Final/Initial) ÷ Days]
R₀    = e^(r × T_serial)
HIT   = (1 − 1/R₀) × 100
S(t)  = (1 − q)^t   [Actuarial Survival Curve]
SEIR  = dS=−βSI/N, dE=βSI/N−σE, dI=σE−γI, dR=γI
</pre>
<p style="color:#888;font-size:.85rem">
💡 To save as PDF: File → Print → Save as PDF in your browser.
</p>
<div class="footer">
  Generated by EpiGuard AI · Saumya Bajaj · BSc CS &amp; Actuarial Science ·
  Powered by Google ADK + Gemini 2.5 Flash
</div>
</body></html>"""

# ─────────────────────────────────────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────────────────────────────────────
hc, tc = st.columns([6,1])
with hc:
    st.markdown(f"""
<div class="eg-header">
  <p class="eg-title">🛡️ EPIGUARD</p>
  <p class="eg-subtitle">AI-Powered Disease Outbreak Intelligence &nbsp;|&nbsp;
    Actuarial Epidemiology &nbsp;|&nbsp; Multi-Agent Analysis System</p>
</div>""", unsafe_allow_html=True)
with tc:
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="theme-toggle">', unsafe_allow_html=True)
    if st.button(T["toggle_label"], key="theme_btn"):
        st.session_state.theme = "light" if st.session_state.theme=="dark" else "dark"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="section-header">⚡ Quick Scenarios</div>', unsafe_allow_html=True)
    for label in SCENARIOS:
        if st.button(label, key=f"btn_{label}", use_container_width=True):
            st.session_state.scenario = label
            st.session_state.loaded   = SCENARIOS[label]

    st.divider()
    st.markdown('<div class="section-header">🔬 Custom Outbreak</div>', unsafe_allow_html=True)
    disease    = st.text_input("Disease",  value=st.session_state.loaded["disease"])
    region     = st.text_input("Region",   value=st.session_state.loaded["region"])
    cases      = st.number_input("Confirmed Cases",   value=st.session_state.loaded["cases"],        step=100)
    deaths     = st.number_input("Confirmed Deaths",  value=st.session_state.loaded["deaths"],       step=10)
    population = st.number_input("Population at Risk",value=st.session_state.loaded["population"],   step=100000)
    st.markdown("**Trend data**")
    initial_cases = st.number_input("Initial Cases", value=st.session_state.loaded["initial_cases"], step=100)
    final_cases   = st.number_input("Final Cases",   value=st.session_state.loaded["final_cases"],   step=100)
    days_elapsed  = st.number_input("Days Elapsed",  value=st.session_state.loaded["days_elapsed"],  step=1)
    st.markdown("**SEIR Parameters**")
    serial_interval = st.slider("Serial Interval (d)",  1.0, 20.0, float(st.session_state.loaded["serial_interval"]), 0.1)
    incubation      = st.slider("Incubation (d)",        1.0, 21.0, float(st.session_state.loaded["incubation"]),      0.1)
    infectious_days = st.slider("Infectious (d)",         1.0, 14.0, float(st.session_state.loaded["infectious"]),      0.1)
    sim_days        = st.slider("Simulation Days",        30,  365,  180, 10)
    st.markdown("**Intervention**")
    iv_day = st.slider("Intervention Day", 0, 120, 0, 5)
    iv_pct = st.slider("R₀ Reduction %",  0, 90,  0, 5)
    st.markdown("**Hospital Capacity**")
    hosp_beds = st.number_input("Hospital Beds", value=100000, step=1000)
    icu_beds  = st.number_input("ICU Beds",      value=5000,   step=100)
    hosp_rate = st.slider("Hosp Rate %", 0.1, 50.0, 5.0, 0.1)
    icu_rate  = st.slider("ICU Rate %",  0.1, 20.0, 1.5, 0.1)
    st.divider()
    adk_alive = check_adk_alive()
    st.success("✅ ADK Online") if adk_alive else st.error("❌ ADK Offline")
    st.divider()
    st.markdown('<div class="section-header">🔑 API Configuration</div>', unsafe_allow_html=True)
    api_key_in = st.text_input("Google API Key", value=st.session_state.api_key,
                               type="password", placeholder="AIzaSy…",
                               help="Get free key at https://aistudio.google.com/app/apikey")
    if api_key_in != st.session_state.api_key:
        st.session_state.api_key = api_key_in
    use_direct = st.checkbox("🔄 Use Direct Gemini (bypass ADK)",
                              value=st.session_state.use_direct)
    st.session_state.use_direct = use_direct
    if st.session_state.api_key:
        st.info("🔄 Direct mode active" if use_direct else "💡 Key saved — check box to use")
    else:
        st.caption("Add key to enable Gemini fallback")

# ─────────────────────────────────────────────────────────────────────────────
# COMPUTE METRICS
# ─────────────────────────────────────────────────────────────────────────────
cfr             = calc_cfr(deaths, cases)
cfr_col, cfr_label = risk_color(cfr)
doubling_time   = calc_doubling_time(initial_cases, final_cases, days_elapsed)
r0_val          = calc_r0(initial_cases, final_cases, days_elapsed, serial_interval)
r0_col          = r0_color(r0_val)
attack_rate     = round(cases/population*100,4) if population>0 else 0
seir_df, peak_I, peak_day = run_seir(population, cases, r0_val or 2.0, incubation,
                                      infectious_days, sim_days, iv_day, iv_pct)
surv_df         = survival_curve(cfr)
dt              = doubling_time or 14.0
proj_df         = case_projection(cases, dt, 180, population)
avail_hosp      = int(hosp_beds*0.35);  avail_icu = int(icu_beds*0.35)
curr_hosp       = int(cases*hosp_rate/100); curr_icu = int(cases*icu_rate/100)
hosp_days       = dt*math.log2(avail_hosp/curr_hosp) if curr_hosp>0 and avail_hosp>curr_hosp else 0
icu_days        = dt*math.log2(avail_icu /curr_icu)  if curr_icu >0 and avail_icu >curr_icu  else 0
hit             = round((1-1/r0_val)*100,1) if r0_val and r0_val>1 else None
h_status = "🔴 BREACHED" if curr_hosp>=avail_hosp else f"🟢 {round(hosp_days):.0f}d until breach"
i_status = "🔴 BREACHED" if curr_icu >=avail_icu  else f"🟢 {round(icu_days):.0f}d until breach"

# ─────────────────────────────────────────────────────────────────────────────
# METRIC CARDS
# ─────────────────────────────────────────────────────────────────────────────
c1,c2,c3,c4,c5,c6 = st.columns(6)
for col, label, val, sub, color in [
    (c1,"Confirmed Cases",    f"{cases:,}",             f"{disease} · {region}",   "c-blue"),
    (c3,"Reproduction R₀",    str(r0_val) if r0_val else "—",
                                                         "Growing 📈" if r0_val and r0_val>1 else "Declining 📉",
                                                                                    f'" style="color:{r0_col}'),
    (c4,"Doubling Time",      f"{doubling_time}d" if doubling_time else "—", "Days to 2× cases","c-orange"),
    (c5,"SEIR Peak",          f"{peak_I:,}",            f"Day {peak_day}",          "c-red"),
    (c6,"Herd Immunity",      f"{hit}%" if hit else "—","of population",            "c-yellow"),
]:
    with col:
        st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div>'
                    f'<div class="metric-value {color}">{val}</div>'
                    f'<div class="metric-sub">{sub}</div></div>', unsafe_allow_html=True)

with c2:
    st.markdown(f'<div class="metric-card"><div class="metric-label">Case Fatality Rate</div>'
                f'<div class="metric-value" style="color:{cfr_col}">{cfr}%</div>'
                f'<div class="metric-sub">{cfr_label} risk</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# CHART HELPER
# ─────────────────────────────────────────────────────────────────────────────
def CL(**kw):
    base = dict(paper_bgcolor=T["plot_bg"], plot_bgcolor=T["plot_bg"],
                font=dict(color=T["text"],size=11), margin=dict(l=10,r=10,t=10,b=10),
                xaxis=dict(gridcolor=T["grid"],color=T["text"]),
                yaxis=dict(gridcolor=T["grid"],color=T["text"]))
    base.update(kw); return base

def legend_style():
    return dict(bgcolor=T["legend_bg"],bordercolor=T["border"],borderwidth=1,
                orientation="h",yanchor="bottom",y=1.01,font=dict(color=T["text"]))

# ─────────────────────────────────────────────────────────────────────────────
# TABS
# ─────────────────────────────────────────────────────────────────────────────
tab_analysis, tab_map, tab_csv, tab_cmp, tab_chat, tab_evals = st.tabs([
    "📈 Analysis", "🌍 World Map", "📁 Upload Data",
    "⚔️  Compare", "🤖 AI Agent", "🧪 Evals",
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — ANALYSIS (SEIR, Survival, Projections, Hospital + Gauges + PDF)
# ══════════════════════════════════════════════════════════════════════════════
with tab_analysis:

    # ── SEIR + Survival ───────────────────────────────────────────────────────
    animate_toggle = st.checkbox("🎬 Animate SEIR epidemic curve", value=False)
    col_seir, col_surv = st.columns([3,2])

    with col_seir:
        st.markdown('<div class="section-header">📈 SEIR Epidemic Model</div>',
                    unsafe_allow_html=True)
        if animate_toggle:
            # Animated version
            step = max(1, sim_days // 60)
            frames = [
                go.Frame(
                    data=[
                        go.Scatter(x=seir_df["day"][:e+1],y=seir_df["S"][:e+1],
                                   name="Susceptible",line=dict(color="#58a6ff",width=2)),
                        go.Scatter(x=seir_df["day"][:e+1],y=seir_df["E"][:e+1],
                                   name="Exposed",   line=dict(color="#e9c46a",width=2)),
                        go.Scatter(x=seir_df["day"][:e+1],y=seir_df["I"][:e+1],
                                   name="Infectious 🔴",line=dict(color="#e63946",width=3)),
                        go.Scatter(x=seir_df["day"][:e+1],y=seir_df["R"][:e+1],
                                   name="Recovered", line=dict(color="#2dc653",width=2)),
                    ],
                    name=str(e)
                )
                for e in range(step, sim_days+1, step)
            ]
            fig_seir = go.Figure(
                data=frames[0].data,
                frames=frames,
                layout=go.Layout(
                    **CL(height=340,
                         xaxis=dict(title="Days",range=[0,sim_days],gridcolor=T["grid"]),
                         yaxis=dict(title="People",gridcolor=T["grid"]),
                         legend=legend_style()),
                    updatemenus=[dict(
                        type="buttons",showactive=False,y=1.18,x=0,
                        buttons=[
                            dict(label="▶ Play",method="animate",
                                 args=[None,{"frame":{"duration":80},"fromcurrent":True}]),
                            dict(label="⏸ Pause",method="animate",
                                 args=[[None],{"frame":{"duration":0},"mode":"immediate"}]),
                        ]
                    )],
                )
            )
        else:
            fig_seir = go.Figure()
            fig_seir.add_trace(go.Scatter(x=seir_df["day"],y=seir_df["S"],name="Susceptible",
                line=dict(color="#58a6ff",width=2),fill="tonexty",fillcolor="rgba(88,166,255,.05)"))
            fig_seir.add_trace(go.Scatter(x=seir_df["day"],y=seir_df["E"],name="Exposed",
                line=dict(color="#e9c46a",width=2)))
            fig_seir.add_trace(go.Scatter(x=seir_df["day"],y=seir_df["I"],name="Infectious 🔴",
                line=dict(color="#e63946",width=3)))
            fig_seir.add_trace(go.Scatter(x=seir_df["day"],y=seir_df["R"],name="Recovered",
                line=dict(color="#2dc653",width=2)))
            fig_seir.add_vline(x=peak_day,line_dash="dash",line_color="#e63946",line_width=1,
                annotation_text=f"Peak: {peak_I:,} (day {peak_day})",
                annotation_font_color="#e63946",annotation_font_size=11)
            if iv_day>0:
                fig_seir.add_vline(x=iv_day,line_dash="dot",line_color="#e9c46a",line_width=1.5,
                    annotation_text=f"Intervention (−{iv_pct}% R₀)",
                    annotation_font_color="#e9c46a",annotation_font_size=10)
            fig_seir.update_layout(**CL(height=320,legend=legend_style(),
                xaxis=dict(title="Days",gridcolor=T["grid"]),
                yaxis=dict(title="People",gridcolor=T["grid"])))
        st.plotly_chart(fig_seir, use_container_width=True)

    with col_surv:
        st.markdown('<div class="section-header">📉 Survival Curve  S(t)=(1−q)ᵗ</div>',
                    unsafe_allow_html=True)
        fig_surv = go.Figure()
        fig_surv.add_trace(go.Scatter(x=surv_df["day"],y=surv_df["survival"],name="Survival %",
            line=dict(color="#2dc653",width=3),fill="tozeroy",fillcolor="rgba(45,198,83,.08)"))
        fig_surv.add_hline(y=50,line_dash="dash",line_color="#e63946",
            annotation_text="50% survival",annotation_font_color="#e63946",annotation_font_size=10)
        fig_surv.update_layout(**CL(height=320,showlegend=False,
            xaxis=dict(title="Days",gridcolor=T["grid"]),
            yaxis=dict(title="Survival %",gridcolor=T["grid"],range=[0,100])))
        st.plotly_chart(fig_surv, use_container_width=True)

    # ── Case Projection + Hospital ────────────────────────────────────────────
    col_proj, col_hosp = st.columns(2)
    with col_proj:
        st.markdown('<div class="section-header">🔮 Case Trajectory Projection</div>',
                    unsafe_allow_html=True)
        fig_proj = go.Figure()
        fig_proj.add_trace(go.Scatter(x=proj_df["day"],y=proj_df["cases"],name="Projected",
            line=dict(color="#f4a261",width=2.5),fill="tozeroy",fillcolor="rgba(244,162,97,.07)"))
        if population>0:
            fig_proj.add_hline(y=population,line_dash="dot",line_color=T["text_dim"],
                annotation_text="Population cap",annotation_font_color=T["text_dim"],annotation_font_size=10)
        for d,col in [(30,"#e9c46a"),(60,"#f4a261"),(90,"#e63946")]:
            val=int(min(cases*(2**(d/dt)),population or 1e12))
            fig_proj.add_annotation(x=d,y=val,text=f"Day {d}: {val:,}",showarrow=True,
                arrowhead=2,font=dict(color=col,size=10),arrowcolor=col,bgcolor=T["card_bg"])
        fig_proj.update_layout(**CL(height=290,showlegend=False,
            xaxis=dict(title="Days",gridcolor=T["grid"]),
            yaxis=dict(title="Cases",gridcolor=T["grid"])))
        st.plotly_chart(fig_proj, use_container_width=True)

    with col_hosp:
        st.markdown('<div class="section-header">🏥 Hospital Capacity Breach</div>',
                    unsafe_allow_html=True)
        hosp_rows=[{"Day":d,"Hospital Beds":int(cases*(2**(d/dt))*hosp_rate/100),
                    "ICU Beds":int(cases*(2**(d/dt))*icu_rate/100)} for d in [0,14,30,60,90]]
        hdf=pd.DataFrame(hosp_rows)
        fig_hosp=go.Figure()
        fig_hosp.add_trace(go.Bar(x=hdf["Day"],y=hdf["Hospital Beds"],name="Hospital",
            marker_color="#58a6ff",opacity=0.8))
        fig_hosp.add_trace(go.Bar(x=hdf["Day"],y=hdf["ICU Beds"],name="ICU",
            marker_color="#e63946",opacity=0.8))
        fig_hosp.add_hline(y=avail_hosp,line_dash="dash",line_color="#58a6ff",
            annotation_text=f"Hosp cap:{avail_hosp:,}",annotation_font_color="#58a6ff",annotation_font_size=10)
        fig_hosp.add_hline(y=avail_icu,line_dash="dash",line_color="#e63946",
            annotation_text=f"ICU cap:{avail_icu:,}",annotation_font_color="#e63946",annotation_font_size=10)
        fig_hosp.update_layout(**CL(height=290,barmode="group",legend=legend_style(),
            xaxis=dict(title="Days from Today",tickvals=[0,14,30,60,90],gridcolor=T["grid"]),
            yaxis=dict(title="Beds",gridcolor=T["grid"])))
        st.plotly_chart(fig_hosp, use_container_width=True)
        st.markdown(f"**Hospital:** {h_status} &nbsp;|&nbsp; **ICU:** {i_status}",
                    unsafe_allow_html=True)

    # ── Gauges ────────────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">🎯 Epidemic Indicators</div>',
                unsafe_allow_html=True)
    g1,g2,g3 = st.columns(3)
    glay = dict(paper_bgcolor=T["plot_bg"],font={"color":T["text"]},
                margin=dict(l=20,r=20,t=40,b=10),height=240)
    with g1:
        fig_g=go.Figure(go.Indicator(mode="gauge+number+delta",value=r0_val or 0,
            delta={"reference":1.0,"increasing":{"color":"#e63946"},"decreasing":{"color":"#2dc653"}},
            title={"text":"R₀","font":{"color":T["text"],"size":13}},
            gauge={"axis":{"range":[0,6],"tickcolor":T["text_dim"],"tickfont":{"color":T["text_dim"]}},
                   "bar":{"color":r0_col,"thickness":.25},"bgcolor":T["card_bg"],"bordercolor":T["border"],
                   "steps":[{"range":[0,1],"color":"rgba(45,198,83,.15)"},
                             {"range":[1,2],"color":"rgba(233,196,106,.15)"},
                             {"range":[2,3],"color":"rgba(244,162,97,.15)"},
                             {"range":[3,6],"color":"rgba(230,57,70,.15)"}],
                   "threshold":{"line":{"color":T["text"],"width":2},"thickness":.75,"value":1.0}},
            number={"font":{"color":r0_col,"size":28}}))
        fig_g.update_layout(**glay); st.plotly_chart(fig_g,use_container_width=True)
    with g2:
        fig_c=go.Figure(go.Indicator(mode="gauge+number",value=cfr,
            title={"text":"CFR %","font":{"color":T["text"],"size":13}},
            gauge={"axis":{"range":[0,20],"tickcolor":T["text_dim"],"tickfont":{"color":T["text_dim"]}},
                   "bar":{"color":cfr_col,"thickness":.25},"bgcolor":T["card_bg"],"bordercolor":T["border"],
                   "steps":[{"range":[0,1],"color":"rgba(45,198,83,.15)"},
                             {"range":[1,5],"color":"rgba(233,196,106,.15)"},
                             {"range":[5,15],"color":"rgba(244,162,97,.15)"},
                             {"range":[15,20],"color":"rgba(230,57,70,.15)"}]},
            number={"suffix":"%","font":{"color":cfr_col,"size":28}}))
        fig_c.update_layout(**glay); st.plotly_chart(fig_c,use_container_width=True)
    with g3:
        fig_a=go.Figure(go.Indicator(mode="gauge+number",value=round(attack_rate,3),
            title={"text":"Attack Rate %","font":{"color":T["text"],"size":13}},
            gauge={"axis":{"range":[0,5],"tickcolor":T["text_dim"],"tickfont":{"color":T["text_dim"]}},
                   "bar":{"color":"#58a6ff","thickness":.25},"bgcolor":T["card_bg"],"bordercolor":T["border"]},
            number={"suffix":"%","font":{"color":"#58a6ff","size":28}}))
        fig_a.update_layout(**glay); st.plotly_chart(fig_a,use_container_width=True)

    # ── PDF Export ────────────────────────────────────────────────────────────
    st.divider()
    st.markdown('<div class="section-header">📄 Export Report</div>', unsafe_allow_html=True)
    ec1, ec2 = st.columns([2,4])
    with ec1:
        if st.button("📥 Generate HTML Report (Print → PDF)", use_container_width=True, type="primary"):
            html = generate_html_report(
                disease, region, cases, deaths, cfr, cfr_label,
                r0_val, doubling_time, peak_I, peak_day, hit,
                attack_rate, avail_hosp, avail_icu, h_status, i_status)
            b64 = base64.b64encode(html.encode()).decode()
            fn  = f"EpiGuard_{disease.replace(' ','_')}_{region.replace(' ','_').replace(',','')}.html"
            st.markdown(
                f'<a href="data:text/html;base64,{b64}" download="{fn}" '
                f'style="background:#e63946;color:#fff;padding:10px 20px;border-radius:6px;'
                f'text-decoration:none;font-weight:600;display:inline-block;margin-top:8px">'
                f'⬇️ Download {fn}</a>',
                unsafe_allow_html=True)
    with ec2:
        st.info("💡 Open the downloaded file in your browser, then **File → Print → Save as PDF** to get a professional PDF report.")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — WORLD MAP
# ══════════════════════════════════════════════════════════════════════════════
with tab_map:
    st.markdown('<div class="section-header">🌍 Global Outbreak Context Map</div>',
                unsafe_allow_html=True)

    # Reference outbreak data (WHO / published data)
    MAP_DATA = pd.DataFrame([
        {"country":"India",          "iso":"IND","cfr":1.2,"cases":44690000,"disease":"COVID-19"},
        {"country":"Congo DR",        "iso":"COD","cfr":66.0,"cases":3481,    "disease":"Ebola"},
        {"country":"Bangladesh",      "iso":"BGD","cfr":0.5, "cases":300000,  "disease":"Dengue"},
        {"country":"United States",   "iso":"USA","cfr":1.1, "cases":105000000,"disease":"COVID-19"},
        {"country":"Brazil",          "iso":"BRA","cfr":1.4, "cases":37100000,"disease":"COVID-19"},
        {"country":"Nigeria",         "iso":"NGA","cfr":2.8, "cases":265000,  "disease":"Mpox"},
        {"country":"South Africa",    "iso":"ZAF","cfr":2.5, "cases":4000000, "disease":"COVID-19"},
        {"country":"Pakistan",        "iso":"PAK","cfr":0.4, "cases":1600000, "disease":"COVID-19"},
        {"country":"Philippines",     "iso":"PHL","cfr":1.2, "cases":4170000, "disease":"COVID-19"},
        {"country":"Colombia",        "iso":"COL","cfr":2.1, "cases":6300000, "disease":"COVID-19"},
        {"country":"Mexico",          "iso":"MEX","cfr":4.2, "cases":7500000, "disease":"COVID-19"},
        {"country":"Russia",          "iso":"RUS","cfr":1.9, "cases":22100000,"disease":"COVID-19"},
        {"country":"Germany",         "iso":"DEU","cfr":0.3, "cases":38000000,"disease":"COVID-19"},
        {"country":"United Kingdom",  "iso":"GBR","cfr":0.2, "cases":24500000,"disease":"COVID-19"},
        {"country":"France",          "iso":"FRA","cfr":0.4, "cases":39000000,"disease":"COVID-19"},
        {"country":"China",           "iso":"CHN","cfr":0.1, "cases":99000000,"disease":"COVID-19"},
        {"country":"Japan",           "iso":"JPN","cfr":0.1, "cases":33000000,"disease":"COVID-19"},
        {"country":"Indonesia",       "iso":"IDN","cfr":2.5, "cases":6700000, "disease":"COVID-19"},
        {"country":"Thailand",        "iso":"THA","cfr":0.1, "cases":4700000, "disease":"COVID-19"},
        {"country":"Ethiopia",        "iso":"ETH","cfr":1.4, "cases":500000,  "disease":"COVID-19"},
    ])

    # Highlight selected country
    sel_iso = st.session_state.loaded.get("iso","")
    MAP_DATA["highlight"] = MAP_DATA["iso"].apply(
        lambda x: "Selected Region" if x==sel_iso else "Reference Outbreaks")

    col_m, col_mi = st.columns([4,1])
    with col_m:
        color_col = st.radio("Colour map by", ["CFR %","Cases (log)"],
                             horizontal=True, label_visibility="collapsed")
        if color_col == "CFR %":
            fig_map = px.choropleth(
                MAP_DATA, locations="iso", color="cfr",
                hover_name="country",
                hover_data={"disease":True,"cases":True,"cfr":True,"iso":False},
                color_continuous_scale=["#0d1117","#f4a261","#e63946"],
                range_color=[0, MAP_DATA["cfr"].max()],
                labels={"cfr":"CFR %","cases":"Cases"},
            )
        else:
            MAP_DATA["log_cases"] = MAP_DATA["cases"].apply(lambda x: round(math.log10(x+1),2))
            fig_map = px.choropleth(
                MAP_DATA, locations="iso", color="log_cases",
                hover_name="country",
                hover_data={"disease":True,"cases":True,"log_cases":False,"iso":False},
                color_continuous_scale=["#0d1117","#58a6ff","#e63946"],
                labels={"log_cases":"Cases (log₁₀)","cases":"Cases"},
            )

        fig_map.update_geos(
            showcoastlines=True, coastlinecolor=T["border"],
            showland=True, landcolor=T["card_bg"],
            showocean=True, oceancolor=T["bg"],
            showcountries=True, countrycolor=T["border"],
            showframe=False,
        )
        fig_map.update_layout(
            paper_bgcolor=T["bg"],
            geo=dict(bgcolor=T["bg"]),
            coloraxis_colorbar=dict(
                tickfont=dict(color=T["text"]),
                title=dict(text="CFR %",font=dict(color=T["text"])),
            ),
            margin=dict(l=0,r=0,t=20,b=0), height=420,
            font=dict(color=T["text"]),
        )
        st.plotly_chart(fig_map, use_container_width=True)

    with col_mi:
        st.markdown('<div class="section-header">📊 Outbreak Index</div>',
                    unsafe_allow_html=True)
        top = MAP_DATA.nlargest(8,"cfr")[["country","iso","disease","cfr"]]
        for _, row in top.iterrows():
            emoji = "🔴" if row["cfr"]>10 else "🟠" if row["cfr"]>3 else "🟡"
            marker = " ⬅" if row["iso"]==sel_iso else ""
            st.markdown(f"{emoji} **{row['country']}**{marker}  \n{row['disease']} — CFR {row['cfr']}%")
        st.caption("Data: WHO / published outbreak reports")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — CSV UPLOAD
# ══════════════════════════════════════════════════════════════════════════════
with tab_csv:
    st.markdown('<div class="section-header">📁 Upload Your Own Outbreak Data</div>',
                unsafe_allow_html=True)
    st.caption("Expected columns: `date`, `cases` (or `total_cases`), `deaths` (or `total_deaths`). "
               "Optional: `new_cases`, `new_deaths`.")

    uploaded = st.file_uploader("Drop a CSV file", type=["csv"], label_visibility="collapsed")
    if uploaded:
        try:
            df_raw = pd.read_csv(uploaded)
            st.session_state.csv_df   = df_raw
            st.session_state.csv_name = uploaded.name
        except Exception as e:
            st.error(f"Could not read CSV: {e}")

    if st.session_state.csv_df is not None:
        df = st.session_state.csv_df.copy()
        st.success(f"✅ Loaded **{st.session_state.csv_name}** — {len(df):,} rows, {len(df.columns)} columns")

        # Auto-detect columns
        col_lower = {c.lower():c for c in df.columns}
        date_col  = col_lower.get("date") or col_lower.get("date_reported")
        case_col  = col_lower.get("total_cases") or col_lower.get("cases") or col_lower.get("confirmed")
        death_col = col_lower.get("total_deaths") or col_lower.get("deaths")
        new_c_col = col_lower.get("new_cases")
        new_d_col = col_lower.get("new_deaths")

        cu1,cu2,cu3 = st.columns(3)
        with cu1: date_col  = st.selectbox("Date column",  df.columns.tolist(), index=df.columns.tolist().index(date_col)  if date_col  in df.columns else 0)
        with cu2: case_col  = st.selectbox("Cases column", df.columns.tolist(), index=df.columns.tolist().index(case_col)  if case_col  in df.columns else 0)
        with cu3: death_col = st.selectbox("Deaths column",df.columns.tolist(), index=df.columns.tolist().index(death_col) if death_col in df.columns else 0)

        try:
            df[date_col]  = pd.to_datetime(df[date_col], errors="coerce")
            df = df.sort_values(date_col).dropna(subset=[date_col, case_col, death_col])
            df[case_col]  = pd.to_numeric(df[case_col],  errors="coerce")
            df[death_col] = pd.to_numeric(df[death_col], errors="coerce")
            df = df.dropna(subset=[case_col, death_col])

            # Auto-computed metrics
            csv_cases  = int(df[case_col].iloc[-1])
            csv_deaths = int(df[death_col].iloc[-1])
            csv_cfr    = calc_cfr(csv_deaths, csv_cases)
            csv_cfr_col, csv_cfr_label = risk_color(csv_cfr)
            first_row = df[df[case_col]>0].iloc[0]
            last_row  = df.iloc[-1]
            csv_days  = max(1,(last_row[date_col]-first_row[date_col]).days)
            csv_dt    = calc_doubling_time(int(first_row[case_col]+1), csv_cases, csv_days)
            csv_r0    = calc_r0(int(first_row[case_col]+1), csv_cases, csv_days, 5.0)

            sc1,sc2,sc3,sc4 = st.columns(4)
            for col, lbl, val, sub, clr in [
                (sc1,"Total Cases",  f"{csv_cases:,}",  "from CSV",          "c-blue"),
                (sc2,"CFR",          f"{csv_cfr}%",     csv_cfr_label,       f'" style="color:{csv_cfr_col}'),
                (sc3,"Doubling Time",f"{csv_dt}d" if csv_dt else "—","days", "c-orange"),
                (sc4,"Est. R₀",      str(csv_r0) if csv_r0 else "—","serial=5d", f'" style="color:{r0_color(csv_r0)}'),
            ]:
                with col:
                    st.markdown(f'<div class="metric-card"><div class="metric-label">{lbl}</div>'
                                f'<div class="metric-value {clr}">{val}</div>'
                                f'<div class="metric-sub">{sub}</div></div>',unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            ch1,ch2 = st.columns(2)
            with ch1:
                st.markdown('<div class="section-header">📈 Case Trend</div>',unsafe_allow_html=True)
                fig_c=go.Figure()
                fig_c.add_trace(go.Scatter(x=df[date_col],y=df[case_col],name="Cases",
                    line=dict(color="#58a6ff",width=2),fill="tozeroy",fillcolor="rgba(88,166,255,.07)"))
                fig_c.update_layout(**CL(height=280,showlegend=False,
                    xaxis=dict(title="Date",gridcolor=T["grid"]),
                    yaxis=dict(title="Cumulative Cases",gridcolor=T["grid"])))
                st.plotly_chart(fig_c,use_container_width=True)
            with ch2:
                st.markdown('<div class="section-header">💀 Death Trend</div>',unsafe_allow_html=True)
                fig_d=go.Figure()
                fig_d.add_trace(go.Scatter(x=df[date_col],y=df[death_col],name="Deaths",
                    line=dict(color="#e63946",width=2),fill="tozeroy",fillcolor="rgba(230,57,70,.07)"))
                fig_d.update_layout(**CL(height=280,showlegend=False,
                    xaxis=dict(title="Date",gridcolor=T["grid"]),
                    yaxis=dict(title="Cumulative Deaths",gridcolor=T["grid"])))
                st.plotly_chart(fig_d,use_container_width=True)

            if new_c_col and new_c_col in df.columns:
                st.markdown('<div class="section-header">📊 Daily New Cases</div>',unsafe_allow_html=True)
                fig_nc=go.Figure()
                fig_nc.add_trace(go.Bar(x=df[date_col],y=df[new_c_col],name="New Cases",
                    marker_color="#f4a261",opacity=0.8))
                fig_nc.update_layout(**CL(height=250,showlegend=False,
                    xaxis=dict(title="Date",gridcolor=T["grid"]),
                    yaxis=dict(title="New Cases",gridcolor=T["grid"])))
                st.plotly_chart(fig_nc,use_container_width=True)

            st.divider()
            if st.button("📥 Show raw data table"):
                st.dataframe(df.tail(50), use_container_width=True)
        except Exception as e:
            st.error(f"Error processing data: {e}")
    else:
        st.info("👆 Upload a CSV to see auto-analysis here. "
                "Works with WHO, Our World in Data, and Johns Hopkins formats.")
        st.markdown("""
**Example format:**
| date | total_cases | total_deaths | new_cases | new_deaths |
|------|-------------|--------------|-----------|------------|
| 2023-01-01 | 5000 | 120 | 350 | 8 |
""")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — COMPARISON MODE
# ══════════════════════════════════════════════════════════════════════════════
with tab_cmp:
    st.markdown('<div class="section-header">⚔️ Side-by-Side Outbreak Comparison</div>',
                unsafe_allow_html=True)
    ca, cb = st.columns(2)

    def cmp_inputs(col, key_prefix, defaults, label):
        with col:
            st.markdown(f'<p style="color:#e63946;font-weight:700;font-size:1rem">🔴 {label}</p>',
                        unsafe_allow_html=True)
            d = {}
            d["disease"]       = st.text_input("Disease",         value=defaults["disease"],       key=f"{key_prefix}_dis")
            d["region"]        = st.text_input("Region",          value=defaults["region"],        key=f"{key_prefix}_reg")
            d["cases"]         = st.number_input("Cases",         value=defaults["cases"],         key=f"{key_prefix}_cas", step=100)
            d["deaths"]        = st.number_input("Deaths",        value=defaults["deaths"],        key=f"{key_prefix}_dth", step=10)
            d["population"]    = st.number_input("Population",    value=defaults["population"],    key=f"{key_prefix}_pop", step=100000)
            d["initial_cases"] = st.number_input("Initial Cases", value=defaults["initial_cases"], key=f"{key_prefix}_ic",  step=100)
            d["final_cases"]   = st.number_input("Final Cases",   value=defaults["final_cases"],   key=f"{key_prefix}_fc",  step=100)
            d["days_elapsed"]  = st.number_input("Days Elapsed",  value=defaults["days_elapsed"],  key=f"{key_prefix}_de",  step=1)
            d["serial_interval"]= st.slider("Serial Interval (d)",1.0,20.0,float(defaults["serial_interval"]),0.1,key=f"{key_prefix}_si")
            d["incubation"]    = st.slider("Incubation (d)",      1.0,21.0,float(defaults["incubation"]),     0.1,key=f"{key_prefix}_in")
            d["infectious"]    = st.slider("Infectious (d)",      1.0,14.0,float(defaults["infectious"]),     0.1,key=f"{key_prefix}_if")
            return d

    da = cmp_inputs(ca, "a", st.session_state.cmp_a, "Outbreak A")
    db = cmp_inputs(cb, "b", st.session_state.cmp_b, "Outbreak B")
    st.session_state.cmp_a = da
    st.session_state.cmp_b = db

    def cmp_metrics(d):
        cfr   = calc_cfr(d["deaths"], d["cases"])
        r0    = calc_r0(d["initial_cases"],d["final_cases"],d["days_elapsed"],d["serial_interval"])
        dt2   = calc_doubling_time(d["initial_cases"],d["final_cases"],d["days_elapsed"])
        _, pk, pday = run_seir(d["population"],d["cases"],r0 or 2,d["incubation"],d["infectious"],90)
        hit   = round((1-1/r0)*100,1) if r0 and r0>1 else None
        return {"CFR %":cfr,"R₀":r0,"Doubling (d)":dt2,"SEIR Peak":pk,"HIT %":hit}

    ma = cmp_metrics(da)
    mb = cmp_metrics(db)

    st.divider()
    st.markdown('<div class="section-header">📊 Head-to-Head Comparison</div>',
                unsafe_allow_html=True)

    # Comparison table
    cmp_table_rows = ""
    for metric in ma:
        va = ma[metric]; vb = mb[metric]
        def fmt(v): return str(v) if v is not None else "—"
        if va is not None and vb is not None:
            worse_a = va > vb if metric in ("CFR %","R₀","SEIR Peak","HIT %") else va < vb
            ca_style = "color:#e63946;font-weight:700" if worse_a else "color:#2dc653"
            cb_style = "color:#e63946;font-weight:700" if not worse_a else "color:#2dc653"
        else:
            ca_style = cb_style = f"color:{T['text']}"
        cmp_table_rows += (
            f'<tr><td style="padding:8px 12px;color:{T["text_dim"]};font-weight:600">{metric}</td>'
            f'<td style="padding:8px 12px;{ca_style}">{fmt(va)}</td>'
            f'<td style="padding:8px 12px;{cb_style}">{fmt(vb)}</td></tr>')

    st.markdown(f"""
<table style="width:100%;border-collapse:collapse;background:{T['card_bg']};border-radius:8px">
  <thead>
    <tr style="background:#e63946">
      <th style="padding:10px 12px;text-align:left;color:#fff">Metric</th>
      <th style="padding:10px 12px;text-align:left;color:#fff">🔴 {da['disease']} ({da['region']})</th>
      <th style="padding:10px 12px;text-align:left;color:#fff">🔵 {db['disease']} ({db['region']})</th>
    </tr>
  </thead>
  <tbody>{cmp_table_rows}</tbody>
</table>""", unsafe_allow_html=True)

    # Side-by-side SEIR
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header">📈 SEIR Comparison</div>',unsafe_allow_html=True)
    cs1, cs2 = st.columns(2)

    for col_out, d, color_I, label in [
        (cs1, da, "#e63946", "Outbreak A"),
        (cs2, db, "#58a6ff", "Outbreak B"),
    ]:
        r0x = calc_r0(d["initial_cases"],d["final_cases"],d["days_elapsed"],d["serial_interval"])
        sdf, pkx, pdx = run_seir(d["population"],d["cases"],r0x or 2,d["incubation"],d["infectious"],90)
        with col_out:
            fig_x=go.Figure()
            fig_x.add_trace(go.Scatter(x=sdf["day"],y=sdf["S"],name="S",line=dict(color="#8b949e",width=1.5)))
            fig_x.add_trace(go.Scatter(x=sdf["day"],y=sdf["E"],name="E",line=dict(color="#e9c46a",width=1.5)))
            fig_x.add_trace(go.Scatter(x=sdf["day"],y=sdf["I"],name="I",line=dict(color=color_I,width=2.5)))
            fig_x.add_trace(go.Scatter(x=sdf["day"],y=sdf["R"],name="R",line=dict(color="#2dc653",width=1.5)))
            fig_x.add_vline(x=pdx,line_dash="dash",line_color=color_I,
                annotation_text=f"Peak day {pdx}",annotation_font_color=color_I,annotation_font_size=10)
            fig_x.update_layout(**CL(height=280,
                title=dict(text=f"{label}: {d['disease']} — {d['region']}",
                           font=dict(color=T["text"],size=12),x=0),
                legend=legend_style(),
                xaxis=dict(title="Days",gridcolor=T["grid"]),
                yaxis=dict(title="People",gridcolor=T["grid"])))
            st.plotly_chart(fig_x,use_container_width=True)

    # Bar chart comparison
    metrics_to_plot = {k:v for k,v in ma.items() if v is not None and mb.get(k) is not None
                       and k not in ("SEIR Peak",)}
    if metrics_to_plot:
        st.markdown('<div class="section-header">📊 Metric Bar Chart</div>',unsafe_allow_html=True)
        fig_bar=go.Figure()
        fig_bar.add_trace(go.Bar(name=f"{da['disease']}",x=list(metrics_to_plot.keys()),
            y=[ma.get(k,0) or 0 for k in metrics_to_plot],marker_color="#e63946",opacity=0.85))
        fig_bar.add_trace(go.Bar(name=f"{db['disease']}",x=list(metrics_to_plot.keys()),
            y=[mb.get(k,0) or 0 for k in metrics_to_plot],marker_color="#58a6ff",opacity=0.85))
        fig_bar.update_layout(**CL(height=280,barmode="group",legend=legend_style(),
            xaxis=dict(gridcolor=T["grid"]),yaxis=dict(title="Value",gridcolor=T["grid"])))
        st.plotly_chart(fig_bar,use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — AI AGENT CHAT
# ══════════════════════════════════════════════════════════════════════════════
with tab_chat:
    if st.session_state.use_direct and st.session_state.api_key:
        mode_badge = ('<span style="background:#4c1d95;color:#c4b5fd;border:1px solid #7c3aed;'
                      'border-radius:12px;padding:2px 10px;font-size:.73rem;font-weight:600">'
                      '🔄 Direct Gemini Mode</span>')
    else:
        mode_badge = ('<span style="background:#0a2d1a;color:#2dc653;border:1px solid #2dc653;'
                      'border-radius:12px;padding:2px 10px;font-size:.73rem;font-weight:600">'
                      '🛰️ ADK Multi-Agent Mode</span>')
    st.markdown(f'<div class="section-header">🤖 EpiGuard AI Agent &nbsp;{mode_badge}</div>',
                unsafe_allow_html=True)

    chat_col, info_col = st.columns([3,1])
    with chat_col:
        cur_sc = SCENARIOS.get(st.session_state.scenario,{})
        if st.button("▶ Run Full AI Analysis for This Scenario",type="primary",use_container_width=True):
            q = cur_sc.get("query",f"Analyze {disease} in {region}.")
            st.session_state.chat_history.append({"role":"user","text":q})
            with st.spinner("EpiGuard agents thinking…"):
                if st.session_state.use_direct and st.session_state.api_key:
                    resp = query_gemini_direct(st.session_state.api_key, q); role="direct"
                else:
                    resp = query_agent(st.session_state.adk_session_id, q); role="agent"
            st.session_state.chat_history.append({"role":role,"text":resp})
            st.rerun()

        if st.session_state.chat_history:
            html = '<div class="chat-scroll">'
            for msg in st.session_state.chat_history:
                if msg["role"]=="user":
                    html += (f'<div class="chat-user"><div class="chat-label">YOU</div>'
                             f'{msg["text"]}</div>')
                elif msg["role"]=="direct":
                    html += (f'<div class="chat-direct"><div class="chat-label">✨ GEMINI DIRECT</div>'
                             f'{md_to_html(msg["text"])}</div>')
                else:
                    raw=msg["text"]; is_err=raw.startswith(("❌","⚠️","⏱️"))
                    cls="chat-error" if is_err else "chat-agent"
                    lbl="" if is_err else '<div class="chat-label">🛡️ EPIGUARD AGENT</div>'
                    html += f'<div class="{cls}">{lbl}{md_to_html(raw)}</div>'
            html += "</div>"
            st.markdown(html, unsafe_allow_html=True)
        else:
            st.markdown(
                f'<div class="chat-agent" style="color:{T["text_dim"]};font-style:italic">'
                "Click <b>Run Full AI Analysis</b> or type a custom query below.<br><br>"
                '💡 Try: <i>"Compare Ebola and COVID-19 survival curves using actuarial methods"</i>'
                "</div>",unsafe_allow_html=True)

        st.markdown("<br>",unsafe_allow_html=True)
        with st.form("chat_form",clear_on_submit=True):
            user_q = st.text_area("Ask…",placeholder=(
                "e.g. Run SEIR with 30-day lockdown reducing R₀ by 50%\n"
                "e.g. Generate a WHO-style bulletin for the public\n"
                "e.g. How many vaccine doses to achieve herd immunity?"),
                height=90, label_visibility="collapsed")
            sub = st.form_submit_button("Send to Agent ↗",use_container_width=True)
        if sub and user_q.strip():
            st.session_state.chat_history.append({"role":"user","text":user_q})
            with st.spinner("Consulting agents…"):
                if st.session_state.use_direct and st.session_state.api_key:
                    resp=query_gemini_direct(st.session_state.api_key,user_q); role="direct"
                else:
                    resp=query_agent(st.session_state.adk_session_id,user_q); role="agent"
            st.session_state.chat_history.append({"role":role,"text":resp})
            st.rerun()

        bc,nc = st.columns(2)
        with bc:
            if st.button("🗑 Clear Chat",use_container_width=True):
                st.session_state.chat_history=[]; st.rerun()
        with nc:
            if st.button("🔄 New Session",use_container_width=True):
                st.session_state.chat_history=[]
                st.session_state.adk_session_id=create_adk_session(); st.rerun()

    with info_col:
        st.markdown('<div class="section-header">📋 Current Data</div>',unsafe_allow_html=True)
        st.markdown(f"""
**Disease:** {disease}
**Region:** {region}
**Cases:** {cases:,}
**Deaths:** {deaths:,}
**CFR:** {cfr}%
**R₀:** {r0_val or '—'}
**Doubling:** {doubling_time or '—'}d
**SEIR Peak:** {peak_I:,} (day {peak_day})
**HIT:** {hit or '—'}%
""")
        st.markdown('<div class="section-header">🔗 Pipeline</div>',unsafe_allow_html=True)
        if st.session_state.use_direct and st.session_state.api_key:
            st.markdown("✅ **Gemini 2.5 Flash** (direct)\n🔄 ADK bypassed")
        else:
            st.markdown(f"{'✅' if adk_alive else '❌'} **ADK**\n"
                        "✅ epiguard_agent\n✅ analyst_agent\n✅ summary_agent")
        st.markdown('<div class="section-header">📐 Formulas</div>',unsafe_allow_html=True)
        st.markdown("`CFR=Deaths/Cases×100`\n`T₂=ln(2)/[ln(F/I)÷D]`\n"
                    "`R₀=e^(r×Tserial)`\n`HIT=(1−1/R₀)×100`\n`S(t)=(1−q)^t`\n`dI=σE−γI`")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 6 — EVALS
# ══════════════════════════════════════════════════════════════════════════════
with tab_evals:
    st.markdown('<div class="section-header">🧪 Agent Evaluation Suite</div>',
                unsafe_allow_html=True)
    st.markdown("""
Run 5 pre-built test scenarios against the live ADK agent pipeline and score the responses.
Each test checks response time, keyword coverage, and minimum length.
""")

    EVAL_SCENARIOS = [
        {"name":"CFR Calculation — COVID-19","max_time":60,
         "keywords":["case fatality","%"],
         "query":"Calculate the Case Fatality Rate for 31,200 COVID-19 cases with 385 deaths. Show formula."},
        {"name":"Risk Score — Ebola","max_time":90,
         "keywords":["survival","cfr"],
         "query":"Score the outbreak risk for Ebola in DRC Congo: 3,481 cases, 2,299 deaths, 95M population, 30 days active."},
        {"name":"Doubling Time — Dengue","max_time":60,
         "keywords":["doubling","days"],
         "query":"Calculate doubling time for Dengue: grew from 50,000 to 300,000 cases in 45 days. Classify spread speed."},
        {"name":"R₀ & Herd Immunity — Mpox","max_time":90,
         "keywords":["herd immunity","r₀"],
         "query":"Estimate R₀ for Mpox (grew 5,000→85,000 in 90 days, serial interval 9.8 days). Calculate herd immunity threshold."},
        {"name":"Public Health Bulletin","max_time":120,
         "keywords":["recommendations","risk"],
         "query":"Generate a public health bulletin for Dengue in Bangladesh. Include expert version and simple public version."},
    ]

    col_ev, col_ri = st.columns([2,1])
    with col_ri:
        st.markdown('<div class="section-header">ℹ️ How Evals Work</div>',unsafe_allow_html=True)
        st.markdown("""
Each test sends a query to the ADK agent and checks:
- ✅ **Keywords** present in response
- ✅ **Response time** under limit
- ✅ **Length** > 100 chars

Score = (tests passed / 5) × 100%

Run: `python evals.py` in terminal for CLI version with ANSI colors.
""")
        st.markdown('<div class="section-header">🎯 Test Scenarios</div>',unsafe_allow_html=True)
        for i,s in enumerate(EVAL_SCENARIOS,1):
            st.markdown(f"**{i}.** {s['name']}")

    with col_ev:
        if not adk_alive and not (st.session_state.use_direct and st.session_state.api_key):
            st.warning("⚠️ ADK is offline and no direct Gemini key set. "
                       "Start ADK or add an API key in the sidebar.")
        else:
            if st.button("▶ Run All 5 Eval Tests", type="primary", use_container_width=True):
                results = []
                prog = st.progress(0, "Running evals…")
                for i, sc in enumerate(EVAL_SCENARIOS):
                    prog.progress((i)/5, f"Testing: {sc['name']}…")
                    import time as _time
                    t0 = _time.time()
                    try:
                        if st.session_state.use_direct and st.session_state.api_key:
                            resp = query_gemini_direct(st.session_state.api_key, sc["query"])
                        else:
                            sid  = create_adk_session()
                            resp = query_agent(sid, sc["query"])
                        elapsed = round(_time.time()-t0,1)
                        hits    = [k for k in sc["keywords"] if k.lower() in resp.lower()]
                        misses  = [k for k in sc["keywords"] if k.lower() not in resp.lower()]
                        passed  = (len(misses)==0 and elapsed<=sc["max_time"] and len(resp)>=100)
                        results.append({
                            "name":sc["name"],"passed":passed,
                            "elapsed":elapsed,"hits":hits,"misses":misses,
                            "preview":resp[:200],"error":None,
                        })
                    except Exception as e:
                        results.append({"name":sc["name"],"passed":False,
                                        "elapsed":0,"hits":[],"misses":sc["keywords"],
                                        "preview":"","error":str(e)})
                prog.progress(1.0, "Done!")
                st.session_state.eval_results = results

        if st.session_state.eval_results:
            res   = st.session_state.eval_results
            total = len(res)
            passed= sum(1 for r in res if r["passed"])
            score = round(passed/total*100)
            clr   = "#2dc653" if score>=80 else "#e9c46a" if score>=60 else "#e63946"
            st.markdown(f"""
<div style="background:{T['card_bg']};border:2px solid {clr};border-radius:10px;
padding:16px 20px;margin:12px 0;text-align:center">
  <span style="font-size:2rem;font-weight:700;color:{clr}">{passed}/{total}</span>
  <span style="font-size:1rem;color:{T['text_dim']}"> tests passed — </span>
  <span style="font-size:1.5rem;font-weight:700;color:{clr}">{score}%</span>
</div>""", unsafe_allow_html=True)

            for r in res:
                icon  = "✅" if r["passed"] else "❌"
                bclr  = "#0a2d1a" if r["passed"] else "#2d1b1b"
                bord  = "#2dc653" if r["passed"] else "#e63946"
                kw_html = " ".join(
                    [f'<span style="background:#0a2d1a;color:#2dc653;border-radius:4px;'
                     f'padding:1px 6px;font-size:.75rem;margin:2px">{k}</span>' for k in r["hits"]] +
                    [f'<span style="background:#2d1b1b;color:#e63946;border-radius:4px;'
                     f'padding:1px 6px;font-size:.75rem;margin:2px">✗ {k}</span>' for k in r["misses"]]
                )
                st.markdown(f"""
<div style="background:{bclr};border:1px solid {bord};border-radius:8px;
padding:12px 16px;margin:8px 0">
  <div style="font-weight:700;color:{T['text']}">{icon} {r['name']} — {r['elapsed']}s</div>
  <div style="margin:6px 0">{kw_html}</div>
  <div style="font-size:.82rem;color:{T['text_dim']};font-style:italic;margin-top:6px">
    {r['preview'][:180]}{'…' if len(r.get('preview',''))>180 else ''}
  </div>
</div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────────────────────────────────────
st.divider()
mode_str = "Direct Gemini" if (st.session_state.use_direct and st.session_state.api_key) \
           else "Google ADK + Gemini 2.5 Flash"
st.markdown(
    f'<p style="text-align:center;color:{T["text_dim"]};font-size:.74rem">'
    f"🛡️ EpiGuard · Saumya Bajaj · BSc CS &amp; Actuarial Science · "
    f"Powered by {mode_str} · Theme: {T['name'].title()}"
    "</p>", unsafe_allow_html=True)

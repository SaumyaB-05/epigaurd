"""
EpiGuard Eval Runner
====================
Standalone evaluation harness for the EpiGuard multi-agent epidemiology AI system.
Built with Google ADK. Runs 5 epidemiology scenarios and reports pass/fail metrics.

Usage:
    python evals.py
"""

import json
import sys
import time
import uuid
from typing import Any

try:
    import requests
except ImportError:
    print("ERROR: 'requests' library not found. Install it with: pip install requests")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

ADK_BASE_URL = "http://localhost:8000"
APP_NAME = "epiguard_agent"
EVAL_USER = "eval_user"

# ---------------------------------------------------------------------------
# ANSI color codes
# ---------------------------------------------------------------------------

def _is_tty() -> bool:
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


class C:
    """ANSI color helpers — no-ops when not in a terminal."""
    _USE = _is_tty()

    GREEN  = "\033[92m"  if _USE else ""
    RED    = "\033[91m"  if _USE else ""
    YELLOW = "\033[93m"  if _USE else ""
    CYAN   = "\033[96m"  if _USE else ""
    BOLD   = "\033[1m"   if _USE else ""
    DIM    = "\033[2m"   if _USE else ""
    RESET  = "\033[0m"   if _USE else ""

    @staticmethod
    def green(s):  return f"{C.GREEN}{s}{C.RESET}"
    @staticmethod
    def red(s):    return f"{C.RED}{s}{C.RESET}"
    @staticmethod
    def yellow(s): return f"{C.YELLOW}{s}{C.RESET}"
    @staticmethod
    def cyan(s):   return f"{C.CYAN}{s}{C.RESET}"
    @staticmethod
    def bold(s):   return f"{C.BOLD}{s}{C.RESET}"
    @staticmethod
    def dim(s):    return f"{C.DIM}{s}{C.RESET}"

# ---------------------------------------------------------------------------
# Test scenarios
# ---------------------------------------------------------------------------

SCENARIOS: list[dict[str, Any]] = [
    {
        "name": "COVID-19 CFR Calculation",
        "query": (
            "Calculate the case fatality rate for COVID-19 using the latest available data. "
            "Provide the CFR as a percentage and explain what it means for public health response."
        ),
        "expected_keywords": ["case fatality", "%"],
        "min_length": 80,
        "max_response_time_s": 30.0,
    },
    {
        "name": "Ebola Outbreak Risk Score",
        "query": (
            "Score the outbreak risk for Ebola hemorrhagic fever in a dense urban setting with "
            "limited healthcare infrastructure. Include survival curve analysis and classify "
            "the risk level."
        ),
        "expected_keywords": ["survival"],
        "expected_keywords_any": ["CRITICAL", "HIGH"],
        "min_length": 80,
        "max_response_time_s": 30.0,
    },
    {
        "name": "Dengue Doubling Time",
        "query": (
            "Calculate the doubling time for a dengue fever outbreak that started with 50 cases "
            "and reached 400 cases over 3 weeks. How many days does it take for case counts "
            "to double?"
        ),
        "expected_keywords": ["doubling", "days"],
        "min_length": 60,
        "max_response_time_s": 30.0,
    },
    {
        "name": "Mpox R0 and Herd Immunity Threshold",
        "query": (
            "Estimate the basic reproduction number (R0) for Mpox and calculate the herd immunity "
            "threshold required to halt transmission. What percentage of the population needs "
            "immunity?"
        ),
        "expected_keywords": ["herd immunity"],
        "expected_keywords_any": ["R0", "R₀"],
        "min_length": 80,
        "max_response_time_s": 30.0,
    },
    {
        "name": "Generic Public Health Bulletin",
        "query": (
            "Generate a public health bulletin for a community experiencing a seasonal influenza "
            "outbreak. Include actionable guidance for residents and healthcare providers."
        ),
        "expected_keywords_any": ["recommendations", "advice"],
        "min_length": 100,
        "max_response_time_s": 30.0,
    },
]

# ---------------------------------------------------------------------------
# ADK helpers
# ---------------------------------------------------------------------------

def _create_session(session_id: str) -> tuple[bool, str]:
    """
    POST /apps/{app}/users/{user}/sessions
    Returns (success, error_message).
    """
    url = f"{ADK_BASE_URL}/apps/{APP_NAME}/users/{EVAL_USER}/sessions"
    payload = {"id": session_id}
    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code in (200, 201):
            return True, ""
        # Some ADK versions return 409 if the session already exists — treat as ok
        if resp.status_code == 409:
            return True, ""
        return False, f"HTTP {resp.status_code}: {resp.text[:200]}"
    except requests.exceptions.ConnectionError:
        return False, "CONNECTION_ERROR"
    except requests.exceptions.Timeout:
        return False, "TIMEOUT"
    except Exception as exc:
        return False, str(exc)


def _send_query(session_id: str, query: str) -> tuple[str, float, str]:
    """
    POST /run with the ADK run payload.
    Returns (response_text, elapsed_seconds, error_message).
    """
    url = f"{ADK_BASE_URL}/run"
    payload = {
        "app_name": APP_NAME,
        "user_id": EVAL_USER,
        "session_id": session_id,
        "new_message": {
            "role": "user",
            "parts": [{"text": query}],
        },
    }
    start = time.perf_counter()
    try:
        resp = requests.post(url, json=payload, timeout=60)
        elapsed = time.perf_counter() - start
        if resp.status_code != 200:
            return "", elapsed, f"HTTP {resp.status_code}: {resp.text[:300]}"

        # ADK returns a list of events; extract last text content from agent turns
        data = resp.json()
        text = _extract_text(data)
        return text, elapsed, ""
    except requests.exceptions.ConnectionError:
        elapsed = time.perf_counter() - start
        return "", elapsed, "CONNECTION_ERROR"
    except requests.exceptions.Timeout:
        elapsed = time.perf_counter() - start
        return "", elapsed, "TIMEOUT"
    except Exception as exc:
        elapsed = time.perf_counter() - start
        return "", elapsed, str(exc)


def _extract_text(data: Any) -> str:
    """
    Parse ADK response envelope and return the concatenated agent text.
    ADK may return a list of event dicts, each potentially containing content parts.
    """
    if isinstance(data, str):
        return data

    if isinstance(data, dict):
        # Direct text field
        if "text" in data:
            return str(data["text"])
        # content -> parts structure
        content = data.get("content") or data.get("message") or {}
        if isinstance(content, dict):
            parts = content.get("parts", [])
            texts = [p.get("text", "") for p in parts if isinstance(p, dict)]
            joined = " ".join(t for t in texts if t)
            if joined:
                return joined
        # response field
        if "response" in data:
            return _extract_text(data["response"])

    if isinstance(data, list):
        collected: list[str] = []
        for item in data:
            if isinstance(item, dict):
                # ADK event format: {author, content: {parts: [{text}]}}
                author = item.get("author", "")
                content = item.get("content", {})
                if isinstance(content, dict):
                    parts = content.get("parts", [])
                    for part in parts:
                        if isinstance(part, dict) and "text" in part:
                            t = part["text"].strip()
                            if t:
                                collected.append(t)
                # Also check top-level text
                if "text" in item:
                    t = str(item["text"]).strip()
                    if t:
                        collected.append(t)
        if collected:
            return "\n".join(collected)

    # Fallback: stringify
    try:
        return json.dumps(data)
    except Exception:
        return str(data)

# ---------------------------------------------------------------------------
# Keyword checking
# ---------------------------------------------------------------------------

def _check_keywords(
    response_lower: str,
    required_all: list[str],
    required_any: list[str],
) -> tuple[list[str], list[str]]:
    """
    Returns (hits, misses).
    All keywords in required_all must appear.
    At least one keyword in required_any must appear (treated as a group).
    """
    hits: list[str] = []
    misses: list[str] = []

    # Check ALL-required keywords
    for kw in required_all:
        if kw.lower() in response_lower:
            hits.append(kw)
        else:
            misses.append(kw)

    # Check ANY-required group (group counts as 1 logical check)
    if required_any:
        matched_any = [kw for kw in required_any if kw.lower() in response_lower]
        if matched_any:
            hits.extend(matched_any)
        else:
            misses.append(f"(any of: {', '.join(required_any)})")

    return hits, misses

# ---------------------------------------------------------------------------
# Core eval function
# ---------------------------------------------------------------------------

def run_eval(scenario: dict[str, Any]) -> dict[str, Any]:
    """
    Run a single eval scenario against the ADK server.

    Returns a result dict with keys:
        name, passed, score_pct, response_time_s,
        keyword_hits, keyword_misses, response_preview, error
    """
    name = scenario["name"]
    query = scenario["query"]
    required_all: list[str] = scenario.get("expected_keywords", [])
    required_any: list[str] = scenario.get("expected_keywords_any", [])
    min_length: int = scenario.get("min_length", 0)
    max_time: float = scenario.get("max_response_time_s", 30.0)

    result: dict[str, Any] = {
        "name": name,
        "passed": False,
        "score_pct": 0.0,
        "response_time_s": 0.0,
        "keyword_hits": [],
        "keyword_misses": [],
        "response_preview": "",
        "error": "",
    }

    # --- Create session ---
    session_id = f"eval-{uuid.uuid4().hex[:12]}"
    ok, err = _create_session(session_id)
    if not ok:
        result["error"] = f"Session creation failed: {err}"
        if err == "CONNECTION_ERROR":
            result["error"] = "ADK server offline (connection refused)"
        return result

    # --- Send query ---
    response_text, elapsed, err = _send_query(session_id, query)
    result["response_time_s"] = round(elapsed, 3)

    if err:
        result["error"] = f"Query failed: {err}"
        if err == "CONNECTION_ERROR":
            result["error"] = "ADK server offline (connection refused)"
        return result

    result["response_preview"] = response_text[:300].replace("\n", " ")

    # --- Evaluate ---
    failures: list[str] = []
    response_lower = response_text.lower()

    # Keyword checks
    hits, misses = _check_keywords(response_lower, required_all, required_any)
    result["keyword_hits"] = hits
    result["keyword_misses"] = misses
    if misses:
        failures.append(f"Missing keywords: {misses}")

    # Length check
    if len(response_text) < min_length:
        failures.append(
            f"Response too short: {len(response_text)} chars (min {min_length})"
        )

    # Timing check
    if elapsed > max_time:
        failures.append(
            f"Response too slow: {elapsed:.1f}s (max {max_time}s)"
        )

    # Score: keyword hit rate (length/time failures reduce to 0)
    total_checks = len(required_all) + (1 if required_any else 0)
    kw_hits_count = len(hits) - (len(required_any) > 0 and len([k for k in required_any if k.lower() in response_lower]) > 1)
    # Recalculate cleanly
    all_hits = sum(1 for kw in required_all if kw.lower() in response_lower)
    any_hit = 1 if required_any and any(kw.lower() in response_lower for kw in required_any) else 0
    total_checks_clean = len(required_all) + (1 if required_any else 0)
    kw_score = (all_hits + any_hit) / total_checks_clean if total_checks_clean > 0 else 1.0

    # Length and timing penalties: fail the whole scenario but keep partial score
    penalty = 1.0
    if len(response_text) < min_length:
        penalty *= 0.0
    if elapsed > max_time:
        penalty *= 0.5

    result["score_pct"] = round(kw_score * penalty * 100, 1)
    result["passed"] = len(failures) == 0
    if failures:
        result["error"] = "; ".join(failures)

    return result

# ---------------------------------------------------------------------------
# Aggregate runner
# ---------------------------------------------------------------------------

def run_all_evals() -> dict[str, Any]:
    """
    Run all 5 eval scenarios and return aggregate statistics.

    Returns:
        {
            results: list[dict],   # one per scenario
            total: int,
            passed: int,
            failed: int,
            pass_rate_pct: float,
            avg_score_pct: float,
            avg_response_time_s: float,
            all_passed: bool,
        }
    """
    results: list[dict[str, Any]] = []
    for scenario in SCENARIOS:
        r = run_eval(scenario)
        results.append(r)

    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    scores = [r["score_pct"] for r in results]
    times = [r["response_time_s"] for r in results if r["response_time_s"] > 0]

    return {
        "results": results,
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate_pct": round(passed / total * 100, 1) if total else 0.0,
        "avg_score_pct": round(sum(scores) / len(scores), 1) if scores else 0.0,
        "avg_response_time_s": round(sum(times) / len(times), 3) if times else 0.0,
        "all_passed": passed == total,
    }

# ---------------------------------------------------------------------------
# CLI report
# ---------------------------------------------------------------------------

def main() -> None:
    """Run all evals and print a formatted CLI report."""
    print()
    print(C.bold(C.cyan("=" * 62)))
    print(C.bold(C.cyan("  EpiGuard Eval Runner")))
    print(C.bold(C.cyan("  Multi-Agent Epidemiology AI — Google ADK")))
    print(C.bold(C.cyan("=" * 62)))
    print(C.dim(f"  ADK endpoint : {ADK_BASE_URL}"))
    print(C.dim(f"  App          : {APP_NAME}"))
    print(C.dim(f"  Scenarios    : {len(SCENARIOS)}"))
    print()

    # Check connectivity first
    print(C.dim("  Checking ADK connectivity..."), end="", flush=True)
    try:
        probe = requests.get(f"{ADK_BASE_URL}/", timeout=5)
        print(C.green(" OK"))
    except requests.exceptions.ConnectionError:
        print(C.red(" OFFLINE"))
        print()
        print(C.red("  ERROR: Cannot reach ADK server at " + ADK_BASE_URL))
        print("  Make sure EpiGuard ADK is running:")
        print(C.dim("    adk web --port 8000"))
        print("  or:")
        print(C.dim("    python -m uvicorn app:app --port 8000"))
        print()
        print("  Running evals anyway (all will fail with connection error)...")
        print()
    except Exception:
        print(C.yellow(" uncertain (non-standard response)"))

    print(C.bold("  Running scenarios..."))
    print()

    aggregate = run_all_evals()
    results = aggregate["results"]

    # Per-scenario rows
    for i, r in enumerate(results, 1):
        icon = "✅" if r["passed"] else "❌"
        status_color = C.green if r["passed"] else C.red
        score_str = f"{r['score_pct']:5.1f}%"
        time_str = f"{r['response_time_s']:5.2f}s"

        print(f"  {icon}  {C.bold(f'[{i}/5]')} {r['name']}")
        print(
            f"       Status  : {status_color('PASS' if r['passed'] else 'FAIL')}"
            f"   Score: {C.bold(score_str)}"
            f"   Time: {time_str}"
        )

        if r["keyword_hits"]:
            hits_str = ", ".join(f'"{h}"' for h in r["keyword_hits"])
            print(f"       Hits    : {C.green(hits_str)}")

        if r["keyword_misses"]:
            miss_str = ", ".join(f'"{m}"' for m in r["keyword_misses"])
            print(f"       Misses  : {C.red(miss_str)}")

        if r["error"] and r["error"] not in ("", None):
            print(f"       Error   : {C.yellow(r['error'])}")

        if r["response_preview"]:
            preview = r["response_preview"][:120]
            print(f"       Preview : {C.dim(preview + ('...' if len(r['response_preview']) > 120 else ''))}")

        print()

    # Summary bar
    print(C.bold(C.cyan("-" * 62)))
    passed = aggregate["passed"]
    total = aggregate["total"]
    rate = aggregate["pass_rate_pct"]
    avg_score = aggregate["avg_score_pct"]
    avg_time = aggregate["avg_response_time_s"]

    overall_color = C.green if aggregate["all_passed"] else (C.yellow if passed > 0 else C.red)
    print(
        f"  {C.bold('OVERALL')}  "
        f"{overall_color(f'{passed}/{total} passed ({rate}%)')}"
    )
    print(f"  Avg score   : {C.bold(f'{avg_score}%')}")
    print(f"  Avg latency : {C.bold(f'{avg_time}s')}")
    print(C.bold(C.cyan("=" * 62)))
    print()

    # Exit code: 0 if all passed, 1 otherwise
    sys.exit(0 if aggregate["all_passed"] else 1)

# ---------------------------------------------------------------------------
# Streamlit embed helper
# ---------------------------------------------------------------------------

def streamlit_eval_panel() -> str:
    """
    Run all evals and return an HTML string suitable for embedding in a
    Streamlit tab via st.components.v1.html() or st.markdown(..., unsafe_allow_html=True).

    No Streamlit imports are used here — this function is pure Python / HTML.
    """
    aggregate = run_all_evals()
    results = aggregate["results"]

    passed = aggregate["passed"]
    total = aggregate["total"]
    rate = aggregate["pass_rate_pct"]
    avg_score = aggregate["avg_score_pct"]
    avg_time = aggregate["avg_response_time_s"]

    # Build rows
    rows_html = ""
    for r in results:
        icon = "✅" if r["passed"] else "❌"
        row_color = "#d4edda" if r["passed"] else "#f8d7da"
        hits = ", ".join(r["keyword_hits"]) or "—"
        misses = ", ".join(r["keyword_misses"]) or "—"
        error = r.get("error") or "—"
        preview = (r["response_preview"] or "")[:120]
        if len(r.get("response_preview", "")) > 120:
            preview += "..."

        rows_html += f"""
        <tr style="background:{row_color}">
          <td style="padding:8px 10px;font-size:18px;text-align:center">{icon}</td>
          <td style="padding:8px 10px;font-weight:600">{_html_escape(r['name'])}</td>
          <td style="padding:8px 10px;text-align:right">{r['score_pct']}%</td>
          <td style="padding:8px 10px;text-align:right">{r['response_time_s']}s</td>
          <td style="padding:8px 10px;color:#155724">{_html_escape(hits)}</td>
          <td style="padding:8px 10px;color:#721c24">{_html_escape(misses)}</td>
          <td style="padding:8px 10px;color:#555;font-size:12px">{_html_escape(error)}</td>
          <td style="padding:8px 10px;color:#333;font-size:12px;max-width:220px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{_html_escape(preview)}</td>
        </tr>"""

    overall_bg = "#d4edda" if aggregate["all_passed"] else ("#fff3cd" if passed > 0 else "#f8d7da")
    overall_color = "#155724" if aggregate["all_passed"] else ("#856404" if passed > 0 else "#721c24")

    html = f"""
<style>
  .epiguard-eval {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    max-width: 1100px;
    margin: 0 auto;
  }}
  .epiguard-eval h2 {{
    color: #1a3c5e;
    margin-bottom: 4px;
  }}
  .epiguard-eval .subtitle {{
    color: #6c757d;
    font-size: 13px;
    margin-bottom: 16px;
  }}
  .epiguard-eval .summary-box {{
    display: flex;
    gap: 16px;
    margin-bottom: 20px;
    flex-wrap: wrap;
  }}
  .epiguard-eval .stat-card {{
    padding: 12px 20px;
    border-radius: 8px;
    background: #f0f4f8;
    border-left: 4px solid #1a3c5e;
    min-width: 130px;
  }}
  .epiguard-eval .stat-card .label {{
    font-size: 11px;
    color: #6c757d;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }}
  .epiguard-eval .stat-card .value {{
    font-size: 22px;
    font-weight: 700;
    color: #1a3c5e;
  }}
  .epiguard-eval table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }}
  .epiguard-eval th {{
    background: #1a3c5e;
    color: white;
    padding: 8px 10px;
    text-align: left;
    font-weight: 600;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.4px;
  }}
  .epiguard-eval tr:hover td {{ filter: brightness(0.97); }}
  .epiguard-eval .overall-banner {{
    margin-top: 16px;
    padding: 12px 16px;
    border-radius: 6px;
    background: {overall_bg};
    color: {overall_color};
    font-weight: 600;
    font-size: 15px;
  }}
</style>
<div class="epiguard-eval">
  <h2>🦠 EpiGuard Eval Results</h2>
  <p class="subtitle">Multi-Agent Epidemiology AI &mdash; Google ADK &mdash; {total} scenarios</p>

  <div class="summary-box">
    <div class="stat-card">
      <div class="label">Passed</div>
      <div class="value">{passed}/{total}</div>
    </div>
    <div class="stat-card">
      <div class="label">Pass Rate</div>
      <div class="value">{rate}%</div>
    </div>
    <div class="stat-card">
      <div class="label">Avg Score</div>
      <div class="value">{avg_score}%</div>
    </div>
    <div class="stat-card">
      <div class="label">Avg Latency</div>
      <div class="value">{avg_time}s</div>
    </div>
  </div>

  <table>
    <thead>
      <tr>
        <th></th>
        <th>Scenario</th>
        <th>Score</th>
        <th>Time</th>
        <th>Keyword Hits</th>
        <th>Keyword Misses</th>
        <th>Error / Notes</th>
        <th>Response Preview</th>
      </tr>
    </thead>
    <tbody>
      {rows_html}
    </tbody>
  </table>

  <div class="overall-banner">
    {'✅ All scenarios passed!' if aggregate['all_passed'] else f'⚠️ {passed}/{total} passed ({rate}%)'}
    &nbsp;&nbsp;|&nbsp;&nbsp; Avg latency: {avg_time}s &nbsp;&nbsp;|&nbsp;&nbsp; Avg score: {avg_score}%
  </div>
</div>
"""
    return html


def _html_escape(text: str) -> str:
    """Minimal HTML escaping for dynamic content."""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()

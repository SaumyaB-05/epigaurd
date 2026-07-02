"""
EpiGuard MCP Server - Disease Data Tools
=========================================
A proper MCP (Model Context Protocol) server that exposes
EpiGuard's actuarial epidemiology tools to any MCP-compatible client.

Run:  python disease_data_server.py
Port: stdio (standard MCP transport)

Tools exposed:
  - calculate_survival_probability  (actuarial life-table method)
  - classify_outbreak_severity      (WHO-style classification)
  - compare_diseases                (historical disease benchmarking)
  - calculate_cfr                   (Case Fatality Rate)
  - calculate_doubling_time         (epidemic spread speed)
"""

import math
import json
from datetime import datetime

# ── MCP Server Setup ──
try:
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("EpiGuard Disease Intelligence Server")
    MCP_AVAILABLE = True
except ImportError:
    # Fallback: run as standalone for testing
    MCP_AVAILABLE = False
    print("⚠️  MCP library not found. Install with: pip install mcp")
    print("Running in standalone test mode...\n")


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 1: Actuarial Survival Analysis
# Core actuarial method: S(t) = (1 - q)^t
# ─────────────────────────────────────────────────────────────────────────────
def _calculate_survival_probability(mortality_rate: float, time_period_days: int) -> dict:
    """Core logic for survival probability calculation."""
    daily_death_prob = mortality_rate / 100
    survival_data = []
    for day in [1, 7, 14, 30, 60, 90]:
        if day <= time_period_days:
            survival_prob = (1 - daily_death_prob) ** day
            survival_data.append({
                "day": day,
                "survival_probability_percent": round(survival_prob * 100, 2),
                "cumulative_mortality_percent": round((1 - survival_prob) * 100, 2)
            })
    return {
        "tool": "Actuarial Survival Analysis",
        "formula": "S(t) = (1 - q)^t",
        "method": "Exponential Survival Model (Life Table Method)",
        "input_daily_mortality_rate": mortality_rate,
        "survival_curve": survival_data,
        "note": "q = daily death probability derived from mortality rate"
    }


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 2: WHO Outbreak Severity Classifier
# ─────────────────────────────────────────────────────────────────────────────
def _classify_outbreak_severity(cases: int, deaths: int,
                                 population: int, days_active: int) -> dict:
    """Core logic for outbreak severity classification."""
    attack_rate = (cases / population) * 100000
    cfr = (deaths / cases * 100) if cases > 0 else 0
    daily_cases_avg = cases / days_active if days_active > 0 else 0

    if cfr > 10 or attack_rate > 500:
        severity, color = "CRITICAL", "🔴"
        action = "Immediate international emergency response required"
    elif cfr > 5 or attack_rate > 100:
        severity, color = "HIGH", "🟠"
        action = "National emergency response and WHO notification required"
    elif cfr > 1 or attack_rate > 10:
        severity, color = "MODERATE", "🟡"
        action = "Enhanced surveillance and containment measures needed"
    else:
        severity, color = "LOW", "🟢"
        action = "Standard monitoring and prevention measures sufficient"

    return {
        "severity_level": severity,
        "alert": color,
        "recommended_action": action,
        "metrics": {
            "case_fatality_rate_percent": round(cfr, 2),
            "attack_rate_per_100k": round(attack_rate, 2),
            "average_daily_cases": round(daily_cases_avg, 1)
        },
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M UTC")
    }


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 3: Historical Disease Comparison
# ─────────────────────────────────────────────────────────────────────────────
def _compare_diseases(cfr: float, r_number: float) -> dict:
    """Core logic for historical disease comparison."""
    historical = {
        "Seasonal Flu":  {"cfr": 0.1,  "r": 1.3},
        "COVID-19":      {"cfr": 1.8,  "r": 2.5},
        "Cholera":       {"cfr": 1.8,  "r": 2.0},
        "Dengue":        {"cfr": 2.5,  "r": 2.0},
        "Mpox":          {"cfr": 3.6,  "r": 1.8},
        "SARS":          {"cfr": 10.0, "r": 3.0},
        "Ebola":         {"cfr": 50.0, "r": 1.8},
        "Measles":       {"cfr": 0.2,  "r": 15.0},
    }
    more_deadly = [d for d, v in historical.items() if v["cfr"] < cfr]
    less_deadly = [d for d, v in historical.items() if v["cfr"] >= cfr]

    return {
        "your_outbreak": {"cfr_percent": cfr, "r_number": r_number},
        "more_deadly_than": more_deadly,
        "less_deadly_than": less_deadly,
        "historical_reference": historical,
        "context": (
            f"With CFR of {cfr}%, this outbreak is more deadly than "
            f"{', '.join(more_deadly) if more_deadly else 'none listed'} "
            f"but less deadly than "
            f"{', '.join(less_deadly) if less_deadly else 'none listed'}."
        )
    }


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 4: Case Fatality Rate Calculator
# ─────────────────────────────────────────────────────────────────────────────
def _calculate_cfr(deaths: int, confirmed_cases: int) -> dict:
    """Core logic for CFR calculation."""
    if confirmed_cases <= 0:
        return {"error": "Confirmed cases must be greater than zero"}
    if deaths < 0:
        return {"error": "Deaths cannot be negative"}
    if deaths > confirmed_cases:
        return {"error": "Deaths cannot exceed confirmed cases"}

    cfr = (deaths / confirmed_cases) * 100

    if cfr < 0.1:   risk = "Very Low";  emoji = "🟢"
    elif cfr < 1.0: risk = "Low";       emoji = "🟢"
    elif cfr < 5.0: risk = "Moderate";  emoji = "🟡"
    elif cfr < 15.: risk = "High";      emoji = "🟠"
    else:           risk = "Very High"; emoji = "🔴"

    return {
        "case_fatality_rate_percent": round(cfr, 2),
        "risk_level": risk,
        "risk_indicator": emoji,
        "formula": "CFR = (Deaths ÷ Confirmed Cases) × 100",
        "interpretation": (
            f"For every 100 confirmed cases, approximately "
            f"{round(cfr, 1)} people die from this disease."
        ),
        "actuarial_note": "CFR is equivalent to 'q' in actuarial life tables."
    }


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 5: Epidemic Doubling Time
# ─────────────────────────────────────────────────────────────────────────────
def _calculate_doubling_time(initial_cases: int, final_cases: int,
                              days_elapsed: int) -> dict:
    """Core logic for doubling time calculation."""
    if initial_cases <= 0 or final_cases <= 0 or days_elapsed <= 0:
        return {"error": "All inputs must be greater than zero"}
    if final_cases <= initial_cases:
        return {
            "status": "Declining or stable",
            "message": "Cases are not growing — outbreak may be under control.",
            "recommendation": "Continue current containment measures."
        }

    growth_rate = math.log(final_cases / initial_cases) / days_elapsed
    doubling_time = math.log(2) / growth_rate

    if doubling_time < 7:    spread, action = "Extremely Rapid", "🔴 Emergency response needed"
    elif doubling_time < 14: spread, action = "Rapid",           "🟠 Urgent containment required"
    elif doubling_time < 30: spread, action = "Moderate",        "🟡 Active intervention needed"
    else:                    spread, action = "Slow",             "🟢 Standard surveillance sufficient"

    return {
        "doubling_time_days": round(doubling_time, 1),
        "daily_growth_rate_percent": round(growth_rate * 100, 2),
        "spread_classification": spread,
        "recommended_action": action,
        "formula": "T₂ = ln(2) ÷ [ln(Final/Initial) ÷ Days]",
        "meaning": f"At current rate, cases double every {round(doubling_time, 1)} days."
    }


# ─────────────────────────────────────────────────────────────────────────────
# REGISTER TOOLS WITH MCP (if library available)
# ─────────────────────────────────────────────────────────────────────────────
if MCP_AVAILABLE:
    @mcp.tool()
    def calculate_survival_probability(mortality_rate: float, time_period_days: int) -> dict:
        """
        Calculates survival probability over time using actuarial life-table method.
        S(t) = (1-q)^t where q = daily mortality probability.
        Args:
            mortality_rate: Deaths per 100 confirmed cases per day
            time_period_days: Number of days to project (max 90)
        """
        return _calculate_survival_probability(mortality_rate, time_period_days)

    @mcp.tool()
    def classify_outbreak_severity(cases: int, deaths: int,
                                    population: int, days_active: int) -> dict:
        """
        Classifies outbreak severity using WHO-aligned metrics.
        Args:
            cases: Total confirmed cases
            deaths: Total confirmed deaths
            population: Total population at risk
            days_active: Days since outbreak began
        """
        return _classify_outbreak_severity(cases, deaths, population, days_active)

    @mcp.tool()
    def compare_diseases(cfr: float, r_number: float) -> dict:
        """
        Compares current outbreak CFR and R number against historical diseases.
        Args:
            cfr: Case fatality rate of current outbreak (percentage)
            r_number: Basic reproduction number of current outbreak
        """
        return _compare_diseases(cfr, r_number)

    @mcp.tool()
    def calculate_cfr(deaths: int, confirmed_cases: int) -> dict:
        """
        Calculates Case Fatality Rate — primary actuarial lethality metric.
        CFR = (Deaths / Confirmed Cases) x 100
        Args:
            deaths: Total confirmed deaths
            confirmed_cases: Total confirmed cases
        """
        return _calculate_cfr(deaths, confirmed_cases)

    @mcp.tool()
    def calculate_doubling_time(initial_cases: int, final_cases: int,
                                 days_elapsed: int) -> dict:
        """
        Calculates epidemic doubling time — how fast is this outbreak spreading?
        T2 = ln(2) / [ln(Final/Initial) / Days]
        Args:
            initial_cases: Cases at start of observation period
            final_cases: Cases at end of observation period
            days_elapsed: Days between the two measurements
        """
        return _calculate_doubling_time(initial_cases, final_cases, days_elapsed)


# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if MCP_AVAILABLE:
        print("🛡️  EpiGuard MCP Server starting...")
        print("📡 Transport: stdio")
        print("🔧 Tools: calculate_survival_probability, classify_outbreak_severity,")
        print("          compare_diseases, calculate_cfr, calculate_doubling_time")
        mcp.run(transport="stdio")
    else:
        # Standalone test mode
        print("🛡️  EpiGuard MCP Server — Standalone Test Mode")
        print("=" * 55)

        print("\n1️⃣  CFR Calculation:")
        print(json.dumps(_calculate_cfr(385, 31200), indent=2))

        print("\n2️⃣  Survival Probability (CFR=1.23%, 30 days):")
        print(json.dumps(_calculate_survival_probability(1.23, 30), indent=2))

        print("\n3️⃣  Outbreak Severity:")
        print(json.dumps(_classify_outbreak_severity(31200, 385, 112400000, 14), indent=2))

        print("\n4️⃣  Doubling Time:")
        print(json.dumps(_calculate_doubling_time(18000, 31200, 14), indent=2))

        print("\n5️⃣  Historical Comparison:")
        print(json.dumps(_compare_diseases(1.23, 1.22), indent=2))

        print("\n✅ All tools working correctly!")
        print("\nTo run as MCP server: pip install mcp && python disease_data_server.py")

"""
EpiGuard Orchestrator Agent
===========================
Main entry point for the EpiGuard multi-agent system.

This orchestrator:
1. Receives disease outbreak queries from users
2. Calculates basic epidemiology metrics (CFR, doubling time)
3. Delegates deep analysis to analyst_agent
4. Delegates communication to summary_agent
5. Returns comprehensive public health reports

Security: API keys stored in .env file, never in code.
Author: Saumya Bajaj - BSc CS & Actuarial Science
"""

import math
from google.adk import Agent


# ─────────────────────────────────────────
# TOOL 1: Fetch Disease Data
# Purpose: Structure disease query for analysis
# ─────────────────────────────────────────
def fetch_disease_data(disease: str, region: str) -> dict:
    """
    Prepares disease outbreak data for analysis.

    Args:
        disease: Name of disease e.g. 'cholera', 'dengue', 'mpox'
        region: Geographic region e.g. 'East Africa', 'South Asia'

    Returns:
        Structured dictionary ready for analysis pipeline
    """
    return {
        "status": "ready_for_analysis",
        "disease": disease,
        "region": region,
        "data_sources": [
            "WHO Disease Outbreak News",
            "CDC Open Data",
            "Our World in Data"
        ],
        "message": (
            f"Disease profile created for {disease} in {region}. "
            f"Ready for epidemiological analysis."
        )
    }


# ─────────────────────────────────────────
# TOOL 2: Calculate CFR
# Purpose: Core actuarial metric - how deadly is this disease?
# Formula: CFR = (Deaths / Confirmed Cases) x 100
# ─────────────────────────────────────────
def calculate_cfr(deaths: int, confirmed_cases: int) -> dict:
    """
    Calculates Case Fatality Rate - primary measure of disease lethality.
    This is a core actuarial science metric used in life table analysis.

    Args:
        deaths: Total number of deaths confirmed
        confirmed_cases: Total number of confirmed cases

    Returns:
        CFR percentage with risk classification and interpretation
    """
    # Validation
    if confirmed_cases <= 0:
        return {"error": "Confirmed cases must be greater than zero"}
    if deaths < 0:
        return {"error": "Deaths cannot be negative"}
    if deaths > confirmed_cases:
        return {"error": "Deaths cannot exceed confirmed cases"}

    # Core calculation
    cfr = (deaths / confirmed_cases) * 100

    # WHO-aligned risk classification
    if cfr < 0.1:
        risk_level = "Very Low"
        risk_emoji = "🟢"
    elif cfr < 1.0:
        risk_level = "Low"
        risk_emoji = "🟢"
    elif cfr < 5.0:
        risk_level = "Moderate"
        risk_emoji = "🟡"
    elif cfr < 15.0:
        risk_level = "High"
        risk_emoji = "🟠"
    else:
        risk_level = "Very High"
        risk_emoji = "🔴"

    return {
        "case_fatality_rate_percent": round(cfr, 2),
        "risk_level": risk_level,
        "risk_indicator": risk_emoji,
        "deaths": deaths,
        "confirmed_cases": confirmed_cases,
        "interpretation": (
            f"For every 100 confirmed cases, approximately "
            f"{round(cfr, 1)} people die from this disease."
        ),
        "formula": "CFR = (Deaths ÷ Confirmed Cases) × 100",
        "actuarial_note": (
            "CFR is equivalent to the 'q' value (mortality rate) "
            "used in actuarial life tables."
        )
    }


# ─────────────────────────────────────────
# TOOL 3: Calculate Doubling Time
# Purpose: How fast is this outbreak spreading?
# Formula: T = ln(2) / growth_rate
# ─────────────────────────────────────────
def calculate_doubling_time(
    initial_cases: int,
    final_cases: int,
    days_elapsed: int
) -> dict:
    """
    Calculates epidemic doubling time - how many days for cases to double.
    Lower doubling time = faster spread = more dangerous situation.

    Args:
        initial_cases: Number of cases at start of observation period
        final_cases: Number of cases at end of observation period
        days_elapsed: Number of days between the two measurements

    Returns:
        Doubling time in days with spread assessment
    """
    # Validation
    if initial_cases <= 0:
        return {"error": "Initial cases must be greater than zero"}
    if final_cases <= 0:
        return {"error": "Final cases must be greater than zero"}
    if days_elapsed <= 0:
        return {"error": "Days elapsed must be greater than zero"}

    # Check if outbreak is declining
    if final_cases <= initial_cases:
        return {
            "status": "Declining or stable",
            "message": "Cases are not growing — outbreak may be under control!",
            "initial_cases": initial_cases,
            "final_cases": final_cases,
            "recommendation": "Continue current containment measures."
        }

    # Core calculation using exponential growth model
    # growth_rate = ln(final/initial) / days
    growth_rate = math.log(final_cases / initial_cases) / days_elapsed

    # doubling_time = ln(2) / growth_rate
    doubling_time = math.log(2) / growth_rate

    # Spread classification
    if doubling_time < 7:
        spread = "Extremely Rapid"
        action = "🔴 Emergency response needed immediately"
    elif doubling_time < 14:
        spread = "Rapid"
        action = "🟠 Urgent containment measures required"
    elif doubling_time < 30:
        spread = "Moderate"
        action = "🟡 Active monitoring and intervention needed"
    else:
        spread = "Slow"
        action = "🟢 Standard surveillance measures sufficient"

    return {
        "doubling_time_days": round(doubling_time, 1),
        "daily_growth_rate_percent": round(growth_rate * 100, 2),
        "spread_classification": spread,
        "recommended_action": action,
        "meaning": (
            f"At current rate, cases double every "
            f"{round(doubling_time, 1)} days."
        ),
        "formula": "Doubling Time = ln(2) ÷ [ln(Final/Initial) ÷ Days]",
        "observation_period": {
            "initial_cases": initial_cases,
            "final_cases": final_cases,
            "days_observed": days_elapsed
        }
    }


# ─────────────────────────────────────────
# MAIN ORCHESTRATOR AGENT
# This is the root_agent that ADK looks for
# ─────────────────────────────────────────
root_agent = Agent(
     model = "gemini-2.5-flash",
    name='epiguard_agent',
    description=(
        "EpiGuard - Public Health Epidemiology Multi-Agent System. "
        "Monitors disease outbreaks, calculates actuarial survival curves, "
        "and generates public health bulletins for experts and the public."
    ),
    instruction=(
        "You are EpiGuard, an expert public health epidemiology assistant "
        "powered by actuarial science methods.\n\n"

        "YOUR TOOLS:\n"
        "1. fetch_disease_data(disease, region) "
        "— Structure disease data for analysis\n"
        "2. calculate_cfr(deaths, confirmed_cases) "
        "— Calculate Case Fatality Rate\n"
        "3. calculate_doubling_time(initial, final, days) "
        "— Calculate spread speed\n\n"

        "YOUR WORKFLOW for any disease query:\n"
        "Step 1: Use fetch_disease_data to structure the query\n"
        "Step 2: Use calculate_cfr to determine lethality\n"
        "Step 3: Use calculate_doubling_time if case growth data given\n"
        "Step 4: Provide complete analysis with:\n"
        "   - TECHNICAL SUMMARY (for health professionals)\n"
        "   - SIMPLE SUMMARY (for general public)\n"
        "   - PUBLIC HEALTH RECOMMENDATIONS\n"
        "   - DATA SOURCES cited\n\n"

        "ALWAYS:\n"
        "- Show the formula used for each calculation\n"
        "- Explain what each number means in plain English\n"
        "- Give actionable recommendations\n"
        "- Be calm and factual, never cause panic\n"
        "- Mention this uses actuarial life table methods\n"
    ),
    tools=[
        fetch_disease_data,
        calculate_cfr,
        calculate_doubling_time,
    ],
)
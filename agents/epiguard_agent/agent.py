"""
EpiGuard Orchestrator Agent
Routes requests between specialist sub-agents:
- Data Fetcher: fetches and calculates disease metrics
- Analyst: performs actuarial survival analysis
- Summary Writer: generates public health bulletins
"""

from google.adk import Agent

# Import sub-agents
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyst_agent.agent import analyst_agent
from summary_agent.agent import summary_agent

def fetch_disease_data(disease: str, region: str) -> dict:
    """Fetches disease outbreak information."""
    return {
        "status": "ready",
        "disease": disease,
        "region": region,
        "message": f"Ready to analyze {disease} in {region}"
    }


def calculate_cfr(deaths: int, confirmed_cases: int) -> dict:
    """Calculates Case Fatality Rate."""
    if confirmed_cases == 0:
        return {"error": "No confirmed cases provided"}
    cfr = (deaths / confirmed_cases) * 100
    if cfr < 1.0:
        risk = "Low"
    elif cfr < 5.0:
        risk = "Moderate"
    elif cfr < 15.0:
        risk = "High"
    else:
        risk = "Very High"
    return {
        "case_fatality_rate": round(cfr, 2),
        "risk_level": risk,
        "interpretation": (
            f"For every 100 confirmed cases, "
            f"approximately {round(cfr, 1)} people die."
        )
    }


def calculate_doubling_time(
    initial_cases: int,
    final_cases: int,
    days_elapsed: int
) -> dict:
    """Calculates how fast disease is spreading."""
    import math
    if initial_cases <= 0 or final_cases <= 0 or days_elapsed <= 0:
        return {"error": "All values must be positive"}
    if final_cases <= initial_cases:
        return {"message": "Cases not growing - good news!"}
    growth_rate = math.log(final_cases / initial_cases) / days_elapsed
    doubling_time = math.log(2) / growth_rate
    if doubling_time < 7:
        spread = "Extremely Rapid - Emergency response needed"
    elif doubling_time < 14:
        spread = "Rapid - Urgent attention required"
    elif doubling_time < 30:
        spread = "Moderate - Active monitoring needed"
    else:
        spread = "Slow - Situation more controlled"
    return {
        "doubling_time_days": round(doubling_time, 1),
        "spread_assessment": spread,
        "meaning": f"Cases doubling every {round(doubling_time, 1)} days"
    }


# ── Main Orchestrator ──
root_agent = Agent(
    model='gemini-2.5-flash',
    name='epiguard_agent',
    description=(
        "EpiGuard - Public Health Epidemiology Multi-Agent System. "
        "Monitors disease outbreaks using actuarial analysis."
    ),
    instruction=(
        "You are EpiGuard, a public health surveillance system.\n\n"
        "You have specialist sub-agents:\n"
        "- analyst_agent: For survival curves and risk scoring\n"
        "- summary_agent: For generating health bulletins\n\n"
        "Your own tools:\n"
        "- fetch_disease_data: Get disease info\n"
        "- calculate_cfr: Calculate fatality rate\n"
        "- calculate_doubling_time: Calculate spread speed\n\n"
        "Workflow for any disease query:\n"
        "1. Calculate CFR and doubling time yourself\n"
        "2. Transfer to analyst_agent for survival analysis\n"
        "3. Transfer to summary_agent for health bulletin\n"
        "4. Present complete report to user\n\n"
        "Always be clear, accurate, and helpful."
    ),
    tools=[
        fetch_disease_data,
        calculate_cfr,
        calculate_doubling_time,
    ],
    sub_agents=[analyst_agent, summary_agent],
)
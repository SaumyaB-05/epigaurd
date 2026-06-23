"""
EpiGuard Analyst Agent
Performs actuarial survival analysis and outbreak severity scoring.
This is where your BSc Actuarial Science knowledge shines!
"""

from google.adk import Agent


def calculate_survival_curve(
    mortality_rate: float,
    days: int
) -> dict:
    """
    Calculates survival probability over time using actuarial life table method.
    S(t) = (1 - q)^t where q = daily mortality probability.

    Args:
        mortality_rate: Deaths per 100 confirmed cases per day
        days: Number of days to project

    Returns:
        Survival curve data points
    """
    import math

    daily_q = mortality_rate / 100
    curve = []

    for day in range(1, min(days + 1, 91)):
        if day in [1, 7, 14, 30, 60, 90]:
            survival = (1 - daily_q) ** day
            curve.append({
                "day": day,
                "survival_probability_percent": round(survival * 100, 2),
                "cumulative_deaths_percent": round((1 - survival) * 100, 2)
            })

    return {
        "method": "Actuarial Life Table - Exponential Survival Model",
        "formula": "S(t) = (1 - q)^t",
        "daily_mortality_rate": mortality_rate,
        "survival_curve": curve,
        "actuarial_note": (
            "This method is derived from life table analysis "
            "used in insurance and public health actuarial science."
        )
    }


def score_outbreak_risk(
    cases: int,
    deaths: int,
    population: int,
    days_active: int,
    has_vaccine: bool = False,
    is_airborne: bool = False
) -> dict:
    """
    Scores outbreak risk on a 0-100 scale using multiple factors.
    Higher score = more dangerous outbreak.

    Args:
        cases: Total confirmed cases
        deaths: Total deaths
        population: Total population at risk
        days_active: Days since outbreak started
        has_vaccine: Whether a vaccine exists
        is_airborne: Whether disease spreads through air

    Returns:
        Risk score with breakdown and recommendations
    """
    score = 0
    breakdown = {}

    # Factor 1: Case Fatality Rate (0-30 points)
    cfr = (deaths / cases * 100) if cases > 0 else 0
    cfr_score = min(30, cfr * 3)
    score += cfr_score
    breakdown["cfr_score"] = round(cfr_score, 1)

    # Factor 2: Attack Rate (0-25 points)
    attack_rate = (cases / population) * 100
    attack_score = min(25, attack_rate * 50)
    score += attack_score
    breakdown["attack_rate_score"] = round(attack_score, 1)

    # Factor 3: Speed of spread (0-25 points)
    daily_cases = cases / days_active if days_active > 0 else 0
    speed_score = min(25, daily_cases / 10)
    score += speed_score
    breakdown["spread_speed_score"] = round(speed_score, 1)

    # Factor 4: Modifiers (0-20 points)
    modifier = 20
    if has_vaccine:
        modifier -= 10
    if is_airborne:
        modifier += 0  # already at max
    score += modifier
    breakdown["risk_modifier_score"] = modifier

    # Final score
    final_score = min(100, round(score, 1))

    # Classification
    if final_score >= 75:
        level = "CRITICAL"
        color = "🔴"
        action = "Immediate international emergency response"
    elif final_score >= 50:
        level = "HIGH"
        color = "🟠"
        action = "National emergency declaration recommended"
    elif final_score >= 25:
        level = "MODERATE"
        color = "🟡"
        action = "Enhanced surveillance and containment"
    else:
        level = "LOW"
        color = "🟢"
        action = "Standard monitoring sufficient"

    return {
        "risk_score": final_score,
        "risk_level": level,
        "alert": color,
        "recommended_action": action,
        "score_breakdown": breakdown,
        "key_metrics": {
            "cfr_percent": round(cfr, 2),
            "attack_rate_percent": round(attack_rate, 4),
            "avg_daily_cases": round(daily_cases, 1)
        }
    }


def compare_to_historical(cfr: float, r_number: float) -> dict:
    """
    Compares current outbreak metrics to historical diseases.

    Args:
        cfr: Case fatality rate of current outbreak
        r_number: Reproduction number of current outbreak

    Returns:
        Comparison with known diseases
    """
    historical = {
        "Seasonal Flu":   {"cfr": 0.1,  "r": 1.3},
        "COVID-19":       {"cfr": 1.8,  "r": 2.5},
        "Cholera":        {"cfr": 1.8,  "r": 2.0},
        "Dengue":         {"cfr": 2.5,  "r": 2.0},
        "Mpox":           {"cfr": 3.6,  "r": 1.8},
        "SARS":           {"cfr": 10.0, "r": 3.0},
        "Ebola":          {"cfr": 50.0, "r": 1.8},
        "Measles":        {"cfr": 0.2,  "r": 15.0},
    }

    more_deadly = []
    less_deadly = []

    for disease, data in historical.items():
        if data["cfr"] < cfr:
            less_deadly.append(disease)
        else:
            more_deadly.append(disease)

    return {
        "your_outbreak": {"cfr": cfr, "r_number": r_number},
        "more_deadly_diseases": more_deadly,
        "less_deadly_diseases": less_deadly,
        "historical_reference": historical,
        "context": (
            f"With CFR of {cfr}%, this outbreak is more deadly than "
            f"{', '.join(less_deadly) if less_deadly else 'none'} "
            f"but less deadly than "
            f"{', '.join(more_deadly) if more_deadly else 'none'}."
        )
    }


# ── Analyst Agent definition ──
analyst_agent = Agent(
     model = "gemini-2.5-flash",
    name='analyst_agent',
    description=(
        "Specialist epidemiology analyst agent. "
        "Performs actuarial survival analysis, outbreak risk scoring, "
        "and historical disease comparisons."
    ),
    instruction=(
        "You are an expert epidemiology analyst with actuarial science training.\n\n"
        "Your tools:\n"
        "1. calculate_survival_curve: Project survival probabilities over time\n"
        "2. score_outbreak_risk: Score outbreak danger from 0-100\n"
        "3. compare_to_historical: Compare to known diseases\n\n"
        "Always:\n"
        "- Show your calculations clearly\n"
        "- Explain what the numbers mean in plain English\n"
        "- Mention the actuarial method used\n"
        "- End with a clear risk verdict\n"
    ),
    tools=[
        calculate_survival_curve,
        score_outbreak_risk,
        compare_to_historical,
    ],
)
root_agent = analyst_agent
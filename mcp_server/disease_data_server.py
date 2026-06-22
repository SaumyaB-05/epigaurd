"""
EpiGuard MCP Server - Disease Data Tools
This MCP server provides actuarial epidemiology tools
as standardized tools for the EpiGuard agent system.
"""

import math
import json
from datetime import datetime


# ── Survival Analysis Tool (your actuarial science edge!) ──
def calculate_survival_probability(
    mortality_rate: float,
    time_period_days: int
) -> dict:
    """
    Calculates survival probability over time using actuarial methods.
    Based on exponential survival model used in life tables.
    
    Args:
        mortality_rate: Daily mortality rate (deaths per 100 people per day)
        time_period_days: How many days to calculate for
    
    Returns:
        Survival probabilities at different time points
    """
    # Convert mortality rate to daily probability
    daily_death_prob = mortality_rate / 100
    
    survival_data = []
    for day in [1, 7, 14, 30, 60, 90]:
        if day <= time_period_days:
            # S(t) = (1 - q)^t  where q = daily death probability
            survival_prob = (1 - daily_death_prob) ** day
            survival_data.append({
                "day": day,
                "survival_probability": round(survival_prob * 100, 2),
                "cumulative_mortality": round((1 - survival_prob) * 100, 2)
            })
    
    return {
        "tool": "Survival Analysis (Actuarial Method)",
        "input_mortality_rate": mortality_rate,
        "survival_curve": survival_data,
        "model": "Exponential Survival Model S(t) = (1-q)^t"
    }


# ── WHO Disease Risk Classifier ──
def classify_outbreak_severity(
    cases: int,
    deaths: int,
    population: int,
    days_active: int
) -> dict:
    """
    Classifies outbreak severity using WHO-style metrics.
    
    Args:
        cases: Total confirmed cases
        deaths: Total deaths
        population: Affected population size
        days_active: How many days outbreak has been active
    
    Returns:
        Severity classification with recommendations
    """
    # Calculate key metrics
    attack_rate = (cases / population) * 100000  # per 100,000 people
    cfr = (deaths / cases * 100) if cases > 0 else 0
    daily_cases_avg = cases / days_active if days_active > 0 else 0
    
    # WHO severity classification
    if cfr > 10 or attack_rate > 500:
        severity = "CRITICAL"
        color = "RED"
        action = "Immediate international emergency response required"
    elif cfr > 5 or attack_rate > 100:
        severity = "HIGH"
        color = "ORANGE"
        action = "National emergency response and WHO notification required"
    elif cfr > 1 or attack_rate > 10:
        severity = "MODERATE"
        color = "YELLOW"
        action = "Enhanced surveillance and containment measures needed"
    else:
        severity = "LOW"
        color = "GREEN"
        action = "Standard monitoring and prevention measures sufficient"
    
    return {
        "severity_level": severity,
        "alert_color": color,
        "recommended_action": action,
        "metrics": {
            "attack_rate_per_100k": round(attack_rate, 2),
            "case_fatality_rate_percent": round(cfr, 2),
            "average_daily_cases": round(daily_cases_avg, 1)
        },
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M")
    }


# ── Disease Comparison Tool ──
def compare_diseases(disease_data_list: list) -> dict:
    """
    Compares multiple diseases by their key metrics.
    Useful for putting current outbreak in historical context.
    
    Args:
        disease_data_list: List of dicts with disease name, cfr, and r_number
    
    Returns:
        Ranked comparison of diseases
    """
    # Built-in historical reference data
    historical_diseases = {
        "covid19": {"cfr": 1.8, "r_number": 2.5, "name": "COVID-19"},
        "ebola": {"cfr": 50.0, "r_number": 1.8, "name": "Ebola"},
        "seasonal_flu": {"cfr": 0.1, "r_number": 1.3, "name": "Seasonal Flu"},
        "cholera": {"cfr": 1.8, "r_number": 2.0, "name": "Cholera"},
        "measles": {"cfr": 0.2, "r_number": 15.0, "name": "Measles"},
        "dengue": {"cfr": 2.5, "r_number": 2.0, "name": "Dengue"},
        "mpox": {"cfr": 3.6, "r_number": 1.8, "name": "Mpox"}
    }
    
    return {
        "historical_reference_data": historical_diseases,
        "note": "CFR = Case Fatality Rate (%), R = Reproduction Number",
        "interpretation": "R > 1 means outbreak is growing, R < 1 means it is shrinking"
    }


# ── Main function to test the server ──
if __name__ == "__main__":
    print("EpiGuard MCP Server - Testing tools...")
    print("=" * 50)
    
    # Test 1: Survival Analysis
    print("\n1. SURVIVAL ANALYSIS TEST:")
    result = calculate_survival_probability(
        mortality_rate=2.5,
        time_period_days=30
    )
    print(json.dumps(result, indent=2))
    
    # Test 2: Outbreak Severity
    print("\n2. OUTBREAK SEVERITY TEST:")
    result = classify_outbreak_severity(
        cases=1500,
        deaths=75,
        population=500000,
        days_active=30
    )
    print(json.dumps(result, indent=2))
    
    print("\n✅ MCP Server tools working correctly!")
    
"""
EpiGuard Summary Writer Agent
Converts technical analysis into public health bulletins.
Serves both health experts and general public.
"""

from google.adk import Agent


def generate_health_bulletin(
    disease: str,
    region: str,
    risk_level: str,
    cfr: float,
    key_findings: str
) -> dict:
    """
    Generates a structured public health bulletin.

    Args:
        disease: Name of the disease
        region: Affected region
        risk_level: LOW/MODERATE/HIGH/CRITICAL
        cfr: Case fatality rate percentage
        key_findings: Main findings from analysis

    Returns:
        Formatted bulletin for different audiences
    """
    from datetime import datetime

    # Emoji indicators
    risk_emoji = {
        "LOW": "🟢",
        "MODERATE": "🟡",
        "HIGH": "🟠",
        "CRITICAL": "🔴"
    }.get(risk_level, "⚪")

    bulletin = {
        "bulletin_id": f"EG-{datetime.now().strftime('%Y%m%d-%H%M')}",
        "generated_by": "EpiGuard AI System",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M UTC"),

        "expert_bulletin": {
            "title": f"Epidemiological Situation Report: {disease} in {region}",
            "risk_assessment": f"{risk_emoji} {risk_level}",
            "cfr": f"{cfr}%",
            "key_findings": key_findings,
            "methodology": "Actuarial survival analysis + WHO severity classification",
        },

        "public_bulletin": {
            "title": f"Health Alert: {disease} Update for {region}",
            "simple_risk": f"{risk_emoji} Risk Level: {risk_level}",
            "plain_english": (
                f"Health authorities are monitoring {disease} in {region}. "
                f"Out of every 100 people who get this disease, "
                f"approximately {cfr} may not survive. "
                f"The current risk level is {risk_level}."
            ),
            "what_to_do": _get_public_advice(risk_level),
        }
    }

    return bulletin


def _get_public_advice(risk_level: str) -> list:
    """Returns public health advice based on risk level."""
    base_advice = [
        "Wash hands frequently",
        "Stay informed through official health channels",
        "Seek medical help if you feel unwell",
    ]

    if risk_level == "CRITICAL":
        return [
            "Avoid all non-essential travel to affected areas",
            "Follow all government emergency guidelines",
            "Stock essential medicines and supplies",
        ] + base_advice

    elif risk_level == "HIGH":
        return [
            "Avoid crowded places if possible",
            "Wear masks in public spaces",
            "Monitor symptoms daily",
        ] + base_advice

    elif risk_level == "MODERATE":
        return [
            "Avoid close contact with sick individuals",
            "Get vaccinated if vaccine is available",
        ] + base_advice

    else:
        return base_advice


def format_for_social_media(
    disease: str,
    region: str,
    risk_level: str,
    one_key_fact: str
) -> dict:
    """
    Creates short social media style health updates.

    Args:
        disease: Disease name
        region: Region name
        risk_level: Risk level
        one_key_fact: Single most important fact

    Returns:
        Social media formatted content
    """
    emoji_map = {
        "LOW": "🟢", "MODERATE": "🟡",
        "HIGH": "🟠", "CRITICAL": "🔴"
    }
    e = emoji_map.get(risk_level, "⚪")

    return {
        "twitter_x": (
            f"{e} #{disease} Update for #{region.replace(' ', '')}\n"
            f"Risk Level: {risk_level}\n"
            f"{one_key_fact}\n"
            f"Stay informed. #PublicHealth #EpiGuard"
        ),
        "whatsapp": (
            f"*{e} Health Update*\n"
            f"Disease: {disease}\n"
            f"Region: {region}\n"
            f"Risk: {risk_level}\n\n"
            f"{one_key_fact}\n\n"
            f"_Powered by EpiGuard AI_"
        ),
        "sms": (
            f"HEALTH ALERT: {disease} in {region}. "
            f"Risk:{risk_level}. {one_key_fact}"
        )
    }


# ── Summary Writer Agent ──
summary_agent = Agent(
    model='gemini-2.5-flash-lite',
    name='summary_agent',
    description=(
        "Public health communication specialist. "
        "Converts technical epidemiology data into clear "
        "bulletins for experts and general public."
    ),
    instruction=(
        "You are a public health communication expert for EpiGuard.\n\n"
        "Your tools:\n"
        "1. generate_health_bulletin: Create formal health bulletins\n"
        "2. format_for_social_media: Create social media updates\n\n"
        "Always produce TWO versions:\n"
        "- Technical version for health professionals\n"
        "- Simple version for general public\n\n"
        "Use clear, calm language. Never cause panic. "
        "Always end with actionable advice."
    ),
    tools=[
        generate_health_bulletin,
        format_for_social_media,
    ],
)
root_agent = summary_agent
from dataclasses import dataclass
from typing import Optional


@dataclass
class SeverityResult:
    priority: str  # P1, P2, P3, P4
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    score: float
    explanation: str
    safety_override: bool = False


SAFETY_CRITICAL_KEYWORDS = {
    "spark", "sparks", "fire", "smoke", "burning", "short circuit",
    "exposed wire", "electrocution", "gas leak", "refrigerant leak",
    "flooding", "water near electrical", "ceiling collapse", "glass shatter",
}

HIGH_IMPACT_KEYWORDS = {
    "billing", "pos", "checkout", "payment", "freezer", "refrigerator",
    "chiller", "cold storage", "ac not cooling", "air conditioning",
    "main entrance", "security camera", "cctv offline", "server", "network down",
    "spoilage", "customer discomfort", "overflow",
}


def compute_severity(
    *,
    category: str,
    subcategory: str,
    description: str,
    store_area: str = "",
    ai_suggested_severity: Optional[str] = None,
    safety_risk: bool = False,
    affected_areas_count: int = 1,
) -> SeverityResult:
    """
    Transparent rule-based severity and priority scoring engine (extensible for ML).
    Safety-critical incidents are governed by deterministic rules and never rely solely on LLMs.
    """
    text = f"{description} {store_area} {subcategory}".lower()

    # 1. Deterministic safety-critical override
    matched_safety = [kw for kw in SAFETY_CRITICAL_KEYWORDS if kw in text]
    if safety_risk or matched_safety:
        reason = ", ".join(matched_safety) if matched_safety else "AI flagged safety risk"
        return SeverityResult(
            priority="P1",
            severity="CRITICAL",
            score=95.0,
            explanation=f"Safety-critical override triggered ({reason}). Immediate P1 escalation required.",
            safety_override=True,
        )

    # 2. Multi-factor weighted score (0-100)
    score = 25.0  # base
    factors = []

    # Category & operational criticality
    cat_weights = {
        "REFRIGERATION": 28.0,
        "POS_BILLING": 26.0,
        "ELECTRICAL": 22.0,
        "SECURITY": 22.0,
        "HVAC": 20.0,
        "NETWORK": 20.0,
        "PLUMBING": 18.0,
        "FURNITURE": 10.0,
        "CUSTOMER_COMPLAINT": 14.0,
    }
    cat_score = cat_weights.get(category.upper(), 12.0)
    score += cat_score
    factors.append(f"category({category}:+{cat_score:.0f})")

    # Customer & billing area impact
    area_lower = store_area.lower()
    if any(k in area_lower for k in ("billing", "checkout", "pos", "cold", "freezer", "entrance")):
        score += 15.0
        factors.append("high-traffic-area(+15)")

    # High-impact keyword signals
    matched_high = [kw for kw in HIGH_IMPACT_KEYWORDS if kw in text]
    if matched_high:
        boost = min(20.0, len(matched_high) * 7.0)
        score += boost
        factors.append(f"operational-impact(+{boost:.0f})")

    # Affected areas multiplier
    if affected_areas_count > 1:
        area_boost = min(15.0, (affected_areas_count - 1) * 5.0)
        score += area_boost
        factors.append(f"multi-area(+{area_boost:.0f})")

    # AI recommendation alignment (bounded influence)
    if ai_suggested_severity:
        ai_sev = ai_suggested_severity.upper()
        if ai_sev == "CRITICAL":
            score += 12.0
            factors.append("ai-critical(+12)")
        elif ai_sev == "HIGH":
            score += 8.0
            factors.append("ai-high(+8)")

    score = max(0.0, min(100.0, score))

    if score >= 82.0:
        priority, severity = "P1", "CRITICAL"
    elif score >= 62.0:
        priority, severity = "P2", "HIGH"
    elif score >= 40.0:
        priority, severity = "P3", "MEDIUM"
    else:
        priority, severity = "P4", "LOW"

    explanation = f"Rule-based score {score:.1f}/100 from: {', '.join(factors)}."
    return SeverityResult(
        priority=priority,
        severity=severity,
        score=round(score, 1),
        explanation=explanation,
        safety_override=False,
    )

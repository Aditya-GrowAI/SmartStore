import base64
import json
import re
from typing import List, Optional, Tuple

from app.core.config import get_settings
from app.schemas.ai import AIIncidentAnalysis

settings = get_settings()

# Deterministic taxonomy mapping for reliable fallback & validation
SUBCATEGORY_RULES: List[Tuple[List[str], str, str, str, str, str]] = [
    # (keywords, category, subcategory, specialization, department, default_severity)
    (["ac ", "air condition", "hvac", "not cooling", "thermostat", "chiller vent"], "HVAC", "AC_MALFUNCTION", "AC_TECHNICIAN", "FACILITIES", "HIGH"),
    (["refrigerat", "freezer", "cold storage", "dairy cooler", "ice cream", "compressor"], "REFRIGERATION", "REFRIGERATION_FAILURE", "REFRIGERATION_TECHNICIAN", "FACILITIES", "CRITICAL"),
    (["light", "bulb", "lamp", "tube", "flicker", "dim", "dark"], "ELECTRICAL", "LIGHTING_FAILURE", "ELECTRICIAN", "FACILITIES", "MEDIUM"),
    (["wiring", "wire", "spark", "breaker", "power", "outage", "socket", "panel", "short circuit"], "ELECTRICAL", "ELECTRICAL_WIRING", "ELECTRICIAN", "FACILITIES", "HIGH"),
    (["pipe", "leak", "water", "plumb", "drain", "sink", "toilet", "restroom", "clog"], "PLUMBING", "PLUMBING_LEAKAGE", "PLUMBER", "FACILITIES", "HIGH"),
    (["furniture", "shelf", "rack", "chair", "table", "counter", "door", "hinge", "cabinet", "broken wood"], "FURNITURE", "FURNITURE_DAMAGE", "CARPENTER", "FACILITIES", "MEDIUM"),
    (["pos", "billing", "register", "scanner", "card reader", "receipt printer", "checkout terminal"], "POS_BILLING", "POS_MALFUNCTION", "IT_TECHNICIAN", "IT_OPERATIONS", "HIGH"),
    (["wifi", "network", "internet", "router", "switch", "lan", "connectivity"], "NETWORK", "NETWORK_OUTAGE", "IT_TECHNICIAN", "IT_OPERATIONS", "HIGH"),
    (["camera", "cctv", "alarm", "access control", "security", "lock", "sensor"], "SECURITY", "SECURITY_CAMERA_FAILURE", "SECURITY_TECHNICIAN", "LOSS_PREVENTION", "HIGH"),
    (["customer", "complaint", "queue", "service", "cleanliness", "spill"], "CUSTOMER_COMPLAINT", "CUSTOMER_EXPERIENCE", "STORE_OPERATIONS", "STORE_OPERATIONS", "MEDIUM"),
]


def _severity_to_priority(severity: str) -> str:
    return {
        "CRITICAL": "P1",
        "HIGH": "P2",
        "MEDIUM": "P3",
        "LOW": "P4",
    }.get(severity.upper(), "P3")


def _deterministic_analyze(
    title: str,
    description: str,
    store_area: str = "",
    voice_transcript: Optional[str] = None,
) -> AIIncidentAnalysis:
    combined = f"{title} {description} {voice_transcript or ''} {store_area}".lower()

    matched_rule = None
    for keywords, cat, subcat, spec, dept, sev in SUBCATEGORY_RULES:
        if any(kw in combined for kw in keywords):
            matched_rule = (cat, subcat, spec, dept, sev)
            break

    if not matched_rule:
        matched_rule = ("GENERAL_MAINTENANCE", "GENERAL_ISSUE", "GENERAL_TECHNICIAN", "FACILITIES", "MEDIUM")

    cat, subcat, spec, dept, sev = matched_rule
    safety_risk = any(w in combined for w in ("spark", "fire", "smoke", "exposed wire", "gas", "flood", "shock"))
    if safety_risk:
        sev = "CRITICAL"

    missing_info: List[str] = []
    if not store_area or len(store_area.strip()) < 2:
        missing_info.append("Exact store area / aisle")
    if len(description.strip()) < 20:
        missing_info.append("Detailed symptom description or equipment ID")

    suggested_title = title.strip() if title and len(title.strip()) > 4 else (
        f"{subcat.replace('_', ' ').title()} in {store_area or 'Store'}"
    )

    actions_map = {
        "ELECTRICIAN": ["Isolate affected circuit if safe", "Inspect lighting/electrical connections", "Verify voltage stability"],
        "AC_TECHNICIAN": ["Check thermostat and breaker", "Inspect condenser airflow and refrigerant pressure", "Clean clogged filters"],
        "REFRIGERATION_TECHNICIAN": ["Check compressor and temperature logs", "Move perishable stock if temp > 5C", "Inspect door seals and condenser"],
        "PLUMBER": ["Shut off local water valve if leaking", "Place caution signage to prevent slips", "Inspect pipe joints and drain line"],
        "CARPENTER": ["Cordon off damaged fixture", "Inspect structural fasteners", "Repair or replace damaged component"],
        "IT_TECHNICIAN": ["Check power and network cabling", "Restart terminal/router", "Test backup POS lane"],
        "SECURITY_TECHNICIAN": ["Verify NVR/power supply status", "Inspect camera feed and cabling", "Log blind-spot coverage"],
    }

    impact_map = {
        "HVAC": "Customer and staff thermal discomfort",
        "REFRIGERATION": "Risk of perishable inventory spoilage",
        "ELECTRICAL": "Reduced visibility or electrical safety hazard",
        "PLUMBING": "Slip hazard and hygiene disruption",
        "POS_BILLING": "Checkout delays and revenue impact",
        "NETWORK": "Disrupted billing and inventory sync",
        "SECURITY": "Reduced store surveillance coverage",
        "FURNITURE": "Display disruption or minor safety hazard",
    }

    return AIIncidentAnalysis(
        suggested_title=suggested_title[:180],
        category=cat,
        subcategory=subcat,
        severity=sev,
        priority=_severity_to_priority(sev),
        internal_department=dept,
        required_specialization=spec,
        external_dispatch_required=(spec != "STORE_OPERATIONS"),
        customer_impact=impact_map.get(cat, "Operational disruption in store area"),
        safety_risk=safety_risk,
        recommended_actions=actions_map.get(spec, ["Inspect affected area", "Document evidence", "Coordinate repair"]),
        missing_information=missing_info,
        confidence=0.84,
        model_source="deterministic-nlp-engine",
    )


def analyze_incident_multimodal(
    *,
    title: str = "",
    description: str,
    store_area: str = "",
    voice_transcript: Optional[str] = None,
    image_base64: Optional[str] = None,
    image_mime_type: str = "image/jpeg",
) -> AIIncidentAnalysis:
    """
    Uses Gemini API when GEMINI_API_KEY is configured; validates output strictly via Pydantic.
    Falls back cleanly to deterministic NLP engine when key is absent or API fails.
    AI never invents service authority names or contacts.
    """
    if not settings.GEMINI_API_KEY:
        return _deterministic_analyze(title, description, store_area, voice_transcript)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        prompt = f"""
You are SmartStore AI, a retail incident classification engine.
Analyze the incident and return ONLY valid JSON matching this schema:
{{
  "suggested_title": "string",
  "category": "ELECTRICAL | HVAC | REFRIGERATION | PLUMBING | FURNITURE | POS_BILLING | NETWORK | SECURITY | CUSTOMER_COMPLAINT | GENERAL_MAINTENANCE",
  "subcategory": "LIGHTING_FAILURE | ELECTRICAL_WIRING | AC_MALFUNCTION | REFRIGERATION_FAILURE | PLUMBING_LEAKAGE | FURNITURE_DAMAGE | POS_MALFUNCTION | NETWORK_OUTAGE | SECURITY_CAMERA_FAILURE | CUSTOMER_EXPERIENCE | GENERAL_ISSUE",
  "severity": "CRITICAL | HIGH | MEDIUM | LOW",
  "priority": "P1 | P2 | P3 | P4",
  "internal_department": "FACILITIES | IT_OPERATIONS | LOSS_PREVENTION | STORE_OPERATIONS",
  "required_specialization": "ELECTRICIAN | AC_TECHNICIAN | REFRIGERATION_TECHNICIAN | PLUMBER | CARPENTER | IT_TECHNICIAN | SECURITY_TECHNICIAN | STORE_OPERATIONS",
  "external_dispatch_required": true,
  "customer_impact": "string",
  "safety_risk": false,
  "recommended_actions": ["string"],
  "missing_information": ["string"],
  "confidence": 0.92
}}

NEVER include any person names, contractor names, phone numbers, or emails.
Title: {title}
Store Area: {store_area}
Description: {description}
Voice Transcript: {voice_transcript or "N/A"}
"""
        contents: list = [prompt]
        if image_base64:
            raw_bytes = base64.b64decode(image_base64)
            contents.append(types.Part.from_bytes(data=raw_bytes, mime_type=image_mime_type))

        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        raw_text = (response.text or "").strip()
        json_match = re.search(r"\{.*\}", raw_text, re.DOTALL)
        parsed = json.loads(json_match.group(0) if json_match else raw_text)
        parsed["model_source"] = f"gemini:{settings.GEMINI_MODEL}"
        return AIIncidentAnalysis.model_validate(parsed)
    except Exception:
        return _deterministic_analyze(title, description, store_area, voice_transcript)

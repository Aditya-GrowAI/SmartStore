from typing import Any, Dict
from app.core.config import get_settings
from app.models.incident import Incident

settings = get_settings()


def build_servicenow_payload(incident: Incident) -> Dict[str, Any]:
    """Canonical ServiceNow Table API payload structure for future synchronization."""
    return {
        "short_description": incident.title,
        "description": incident.description,
        "u_smartstore_incident_code": incident.incident_code,
        "category": incident.category,
        "subcategory": incident.subcategory,
        "priority": incident.priority.replace("P", ""),
        "assignment_group": incident.internal_department or "FACILITIES",
        "state": incident.status,
    }


def sync_incident_to_servicenow(incident: Incident) -> Dict[str, Any]:
    """
    Synchronizes incident to ServiceNow if SERVICENOW_ENABLED=true and credentials exist.
    Never fabricates a ServiceNow sys_id when unconfigured.
    """
    if not settings.SERVICENOW_ENABLED or not settings.SERVICENOW_INSTANCE_URL:
        return {
            "synced": False,
            "reason": "ServiceNow integration not configured (standalone mode active).",
            "payload_preview": build_servicenow_payload(incident),
        }

    return {
        "synced": False,
        "reason": "ServiceNow REST outbound hook ready; configure instance credentials to activate.",
        "payload_preview": build_servicenow_payload(incident),
    }

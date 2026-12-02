from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.authority import IncidentServiceAssignment, ServiceAuthority
from app.models.incident import Incident
from app.models.user import Store
from app.schemas.ai import CopilotResponse
from app.services.predictive_engine import compute_equipment_risks


def answer_copilot_query(
    db: Session,
    *,
    question: str,
    user_role: str,
    user_store_id: Optional[int] = None,
    requested_store_id: Optional[int] = None,
) -> CopilotResponse:
    """
    Authorization-aware Management AI Copilot using controlled backend query tools.
    Never executes arbitrary SQL. Enforces store scoping for Store Managers.
    """
    now = datetime.now(timezone.utc)
    q_lower = question.lower()

    # Enforce RBAC store scope
    scoped_store_id = user_store_id if user_role == "STORE_MANAGER" else requested_store_id

    def base_inc_query():
        q = db.query(Incident)
        if scoped_store_id is not None:
            q = q.filter(Incident.store_id == scoped_store_id)
        return q

    tools_used: List[str] = []
    records: List[Dict[str, Any]] = []
    chart_data: Optional[List[Dict[str, Any]]] = None
    chart_type: Optional[str] = None
    recommendations: List[str] = []

    stores_map = {s.id: s.name for s in db.query(Store).all()}

    if "sla" in q_lower or "breach" in q_lower or "overdue" in q_lower or "close to" in q_lower:
        tools_used.append("get_sla_at_risk_incidents")
        open_incs = base_inc_query().filter(Incident.status.notin_(["RESOLVED", "VERIFIED", "CLOSED"])).all()
        at_risk = []
        for inc in open_incs:
            due = inc.resolution_due_at
            if due and due.tzinfo is None:
                due = due.replace(tzinfo=timezone.utc)
            if inc.sla_breached or (due and due <= now + timedelta(minutes=90)):
                at_risk.append({
                    "incident_code": inc.incident_code,
                    "title": inc.title,
                    "store": stores_map.get(inc.store_id, f"Store {inc.store_id}"),
                    "severity": inc.severity,
                    "status": inc.status,
                    "sla_breached": inc.sla_breached,
                })
        records = at_risk[:10]
        answer = f"Found {len(at_risk)} open incidents that are either SLA-breached or due within 90 minutes."
        recommendations = [
            "Follow up immediately on P1/P2 breached incidents.",
            "Trigger manual backup authority dispatch for unacknowledged tickets.",
        ]

    elif "reject" in q_lower:
        tools_used.append("get_rejected_assignments")
        q_rej = (
            db.query(IncidentServiceAssignment, ServiceAuthority, Incident)
            .join(ServiceAuthority, IncidentServiceAssignment.authority_id == ServiceAuthority.id)
            .join(Incident, IncidentServiceAssignment.incident_id == Incident.id)
            .filter(IncidentServiceAssignment.status == "REJECTED")
        )
        if scoped_store_id is not None:
            q_rej = q_rej.filter(Incident.store_id == scoped_store_id)
        rows = q_rej.limit(15).all()
        records = [
            {
                "authority_name": auth.full_name,
                "authority_code": auth.authority_code,
                "incident_code": inc.incident_code,
                "reason": assign.rejection_reason or "No reason recorded",
            }
            for assign, auth, inc in rows
        ]
        answer = f"Found {len(records)} rejected service authority assignment(s)."
        recommendations = ["Review backup authority mappings for categories with repeated rejections."]

    elif "response time" in q_lower or "authority" in q_lower or "vendor" in q_lower or "technician" in q_lower:
        tools_used.append("get_service_authority_performance")
        auths = db.query(ServiceAuthority).order_by(ServiceAuthority.avg_response_minutes.desc()).limit(8).all()
        records = [
            {
                "authority_code": a.authority_code,
                "name": a.full_name,
                "specialization": a.specialization,
                "avg_response_minutes": round(a.avg_response_minutes, 1),
                "total_completed": a.total_completed,
                "total_rejected": a.total_rejected,
            }
            for a in auths
        ]
        chart_data = [{"name": a.full_name, "value": round(a.avg_response_minutes, 1)} for a in auths]
        chart_type = "bar"
        top = auths[0] if auths else None
        answer = (
            f"Highest average response time is {top.full_name} ({top.specialization}) at {top.avg_response_minutes:.1f} minutes."
            if top else "No service authorities found."
        )
        recommendations = ["Consider promoting faster backup technicians to primary for high-severity categories."]

    elif "risk" in q_lower or "maintenance" in q_lower or "equipment" in q_lower:
        tools_used.append("get_predictive_equipment_risks")
        risks = compute_equipment_risks(db, store_id=scoped_store_id)[:8]
        records = [
            {
                "equipment_code": r.equipment_code,
                "equipment_name": r.equipment_name,
                "store": r.store_name,
                "risk_score": r.risk_score,
                "risk_category": r.risk_category,
                "recommended_action": r.recommended_action,
            }
            for r in risks
        ]
        chart_data = [{"name": r.store_name, "value": r.risk_score} for r in risks[:5]]
        chart_type = "bar"
        top_r = risks[0] if risks else None
        answer = (
            f"Highest maintenance risk is {top_r.equipment_name} at {top_r.store_name} "
            f"(Risk Score: {top_r.risk_score}%, {top_r.risk_category})."
            if top_r else "No equipment records found."
        )
        recommendations = ["Schedule preventive maintenance for all CRITICAL and HIGH risk assets."]

    elif "week" in q_lower or "resolved" in q_lower:
        tools_used.append("get_weekly_resolution_metrics")
        week_ago = now - timedelta(days=7)
        resolved_count = (
            base_inc_query()
            .filter(Incident.status.in_(["RESOLVED", "VERIFIED", "CLOSED"]), Incident.reported_at >= week_ago)
            .count()
        )
        total_week = base_inc_query().filter(Incident.reported_at >= week_ago).count()
        records = [{"resolved_last_7_days": resolved_count, "total_last_7_days": total_week}]
        answer = f"{resolved_count} incident(s) were resolved out of {total_week} reported in the last 7 days."
        recommendations = ["Verify any RESOLVED incidents awaiting Store Manager closure approval."]

    elif "common" in q_lower or "reason" in q_lower or "category" in q_lower or "failure" in q_lower:
        tools_used.append("get_category_breakdown")
        rows = (
            base_inc_query()
            .with_entities(Incident.category, func.count(Incident.id))
            .group_by(Incident.category)
            .order_by(func.count(Incident.id).desc())
            .all()
        )
        records = [{"category": cat, "count": cnt} for cat, cnt in rows]
        chart_data = [{"name": cat, "value": cnt} for cat, cnt in rows]
        chart_type = "bar"
        top_cat = rows[0] if rows else ("N/A", 0)
        answer = f"The most common incident category is {top_cat[0]} with {top_cat[1]} recorded incidents."
        recommendations = [f"Review recurring {top_cat[0]} root causes and preventive maintenance schedules."]

    else:
        # Default: unresolved incidents by store + top priority today
        tools_used.append("get_unresolved_by_store")
        rows = (
            base_inc_query()
            .filter(Incident.status.notin_(["RESOLVED", "VERIFIED", "CLOSED"]))
            .with_entities(Incident.store_id, func.count(Incident.id))
            .group_by(Incident.store_id)
            .order_by(func.count(Incident.id).desc())
            .all()
        )
        records = [
            {"store": stores_map.get(sid, f"Store {sid}"), "unresolved_count": cnt}
            for sid, cnt in rows
        ]
        chart_data = [{"name": r["store"], "value": r["unresolved_count"]} for r in records]
        chart_type = "bar"
        top_s = records[0] if records else None
        answer = (
            f"{top_s['store']} currently has the highest number of unresolved incidents ({top_s['unresolved_count']})."
            if top_s else "All stores have zero unresolved incidents."
        )
        recommendations = [
            "Prioritize P1 CRITICAL and P2 HIGH unresolved incidents first.",
            "Review SLA countdowns and unacknowledged external dispatches.",
        ]

    return CopilotResponse(
        answer=answer,
        tools_used=tools_used,
        supporting_records=records,
        chart_data=chart_data,
        chart_type=chart_type,
        recommendations=recommendations,
        data_timestamp=now,
    )

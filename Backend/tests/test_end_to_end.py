import re
from datetime import datetime, timedelta, timezone

from app.models.incident import Incident


def _login(client, email: str, password: str = "SmartStore@2026") -> str:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_rbac_enforcement(client):
    emp_token = _login(client, "employee1@smartstore.ai")
    # Employee cannot call management copilot or admin endpoints
    r1 = client.post("/api/ai/copilot", json={"question": "Which store has most unresolved?"}, headers=_auth_header(emp_token))
    assert r1.status_code == 403
    r2 = client.get("/api/admin/audit-logs", headers=_auth_header(emp_token))
    assert r2.status_code == 403


def test_full_ac_malfunction_end_to_end_workflow(client):
    emp_token = _login(client, "employee1@smartstore.ai")
    mgr_token = _login(client, "manager1@smartstore.ai")

    # 1. Employee submits AC malfunction
    create_resp = client.post(
        "/api/incidents",
        json={
            "title": "Main billing AC not cooling",
            "description": "The AC unit near the billing counter is not cooling properly and customers are experiencing discomfort.",
            "store_id": 1,
            "store_area": "First Floor — Billing Area",
            "auto_dispatch": True,
        },
        headers=_auth_header(emp_token),
    )
    assert create_resp.status_code == 201, create_resp.text
    inc = create_resp.json()
    assert inc["category"] == "HVAC"
    assert inc["subcategory"] == "AC_MALFUNCTION"
    assert inc["required_specialization"] == "AC_TECHNICIAN"
    assert inc["status"] == "NOTIFIED"
    assert len(inc["service_assignments"]) >= 1
    assert inc["service_assignments"][0]["specialization"] == "AC_TECHNICIAN"

    # 2. Fetch sandbox notification & extract external portal token
    notif_resp = client.get(f"/api/notifications?incident_id={inc['id']}", headers=_auth_header(mgr_token))
    assert notif_resp.status_code == 200
    notifs = [n for n in notif_resp.json() if n["recipient_type"] == "SERVICE_AUTHORITY"]
    assert len(notifs) >= 1
    assert notifs[0]["status"] == "SENT"

    match = re.search(r"token=([^\s]+)", notifs[0]["message_body"])
    assert match, "External portal token missing from notification"
    ext_token = match.group(1)

    # 3. External Authority verifies link, acknowledges, accepts with ETA, marks in progress, completes
    ver_resp = client.post("/api/external/verify", json={"token": ext_token})
    assert ver_resp.status_code == 200
    assignment_id = ver_resp.json()["assignment_id"]

    ext_headers = _auth_header(ext_token)
    assert client.post(f"/api/external/assignments/{assignment_id}/acknowledge", headers=ext_headers).status_code == 200
    acc_resp = client.post(
        f"/api/external/assignments/{assignment_id}/accept",
        json={"estimated_arrival_minutes": 25, "notes": "On my way with HVAC gauges"},
        headers=ext_headers,
    )
    assert acc_resp.status_code == 200
    assert acc_resp.json()["estimated_arrival_minutes"] == 25

    prog_resp = client.patch(
        f"/api/external/assignments/{assignment_id}/status",
        json={"status": "WORK_IN_PROGRESS", "notes": "Cleaning condenser coil and topping refrigerant"},
        headers=ext_headers,
    )
    assert prog_resp.status_code == 200

    comp_resp = client.post(
        f"/api/external/assignments/{assignment_id}/complete",
        json={"completion_notes": "Replaced faulty capacitor and restored cooling to 21C", "root_cause": "Capacitor failure"},
        headers=ext_headers,
    )
    assert comp_resp.status_code == 200
    assert comp_resp.json()["status"] == "RESOLVED"

    # 4. Store Manager verifies and closes
    close_resp = client.post(
        f"/api/incidents/{inc['id']}/verify",
        json={"approved": True, "verification_notes": "Verified cooling restored at billing counter."},
        headers=_auth_header(mgr_token),
    )
    assert close_resp.status_code == 200
    assert close_resp.json()["status"] == "CLOSED"


def test_category_routing_lighting_furniture_plumbing(client):
    emp_token = _login(client, "employee2@smartstore.ai")
    scenarios = [
        ("Lights near billing counter are flickering and off", "Checkout", "ELECTRICIAN"),
        ("Wooden display shelf is broken and tilting", "Apparel Aisle", "CARPENTER"),
        ("Water pipe leaking under restroom sink", "Ground Floor Restroom", "PLUMBER"),
    ]
    for desc, area, expected_spec in scenarios:
        r = client.post(
            "/api/incidents",
            json={"description": desc, "store_id": 2, "store_area": area, "auto_dispatch": True},
            headers=_auth_header(emp_token),
        )
        assert r.status_code == 201, r.text
        data = r.json()
        assert data["required_specialization"] == expected_spec
        assert data["service_assignments"][0]["specialization"] == expected_spec


def test_rejection_triggers_backup_authority_fallback(client):
    emp_token = _login(client, "employee1@smartstore.ai")
    mgr_token = _login(client, "manager1@smartstore.ai")

    r = client.post(
        "/api/incidents",
        json={"description": "Electrical panel sparking near entrance", "store_id": 1, "store_area": "Main Entrance", "auto_dispatch": True},
        headers=_auth_header(emp_token),
    )
    assert r.status_code == 201
    inc = r.json()
    assert inc["severity"] == "CRITICAL"
    assert inc["priority"] == "P1"
    first_auth_id = inc["service_assignments"][0]["authority_id"]

    # Primary rejects -> backup electrician must be dispatched
    rej = client.post(
        f"/api/dispatch/{inc['id']}/reject",
        json={"reason": "Currently on another emergency job"},
        headers=_auth_header(mgr_token),
    )
    assert rej.status_code == 200
    assert rej.json()["fallback_dispatched"] is True
    assert rej.json()["fallback_authority_id"] != first_auth_id


def test_sla_timeout_triggers_escalation(client, test_db_session_factory):
    emp_token = _login(client, "employee1@smartstore.ai")
    mgr_token = _login(client, "manager1@smartstore.ai")

    r = client.post(
        "/api/incidents",
        json={"description": "AC compressor stopped in menswear", "store_id": 1, "store_area": "Menswear", "auto_dispatch": True},
        headers=_auth_header(emp_token),
    )
    inc_id = r.json()["id"]

    # Backdate ack_due_at to simulate SLA timeout
    db = test_db_session_factory()
    inc_row = db.query(Incident).filter(Incident.id == inc_id).first()
    inc_row.ack_due_at = datetime.now(timezone.utc) - timedelta(minutes=10)
    db.commit()
    db.close()

    sla_resp = client.post("/api/admin/sla-check", headers=_auth_header(mgr_token))
    assert sla_resp.status_code == 200
    assert sla_resp.json()["escalated"] >= 1


def test_predictive_correlation_and_copilot(client):
    reg_token = _login(client, "regional@smartstore.ai")
    headers = _auth_header(reg_token)

    pred_resp = client.get("/api/predictions/equipment-risk", headers=headers)
    assert pred_resp.status_code == 200
    risks = pred_resp.json()
    assert len(risks) >= 10
    assert risks[0]["is_simulated_data"] is True

    corr_resp = client.get("/api/ai/find-related-incidents?query_text=AC+not+cooling+billing", headers=headers)
    assert corr_resp.status_code == 200
    assert corr_resp.json()["requires_human_confirmation"] is True
    assert len(corr_resp.json()["related_incidents"]) >= 1

    cop_resp = client.post(
        "/api/ai/copilot",
        json={"question": "Which store has the most unresolved incidents?"},
        headers=headers,
    )
    assert cop_resp.status_code == 200
    assert "answer" in cop_resp.json()
    assert len(cop_resp.json()["tools_used"]) >= 1

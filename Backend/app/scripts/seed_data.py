import random
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.authority import (
    IncidentServiceAssignment,
    ServiceAuthority,
    ServiceAuthorityCategory,
    ServiceAuthorityStore,
    ServiceCategory,
)
from app.models.equipment import Equipment, EquipmentMaintenance, EquipmentSensorReading
from app.models.incident import (
    Incident,
    IncidentAssignment,
    IncidentHistory,
    IncidentResolution,
    SLAPolicy,
)
from app.models.notification import Notification, NotificationLog
from app.models.user import Role, Store, Team, User


def seed_all(db: Session) -> dict:
    if db.query(Role).count() > 0:
        return {"skipped": True, "message": "Database already seeded."}

    now = datetime.now(timezone.utc)
    demo_pwd = hash_password("SmartStore@2026")

    # 1. Roles (Regional Manager removed per specification)
    roles_data = [
        ("STORE_EMPLOYEE", "Frontline store associate reporting incidents"),
        ("STORE_MANAGER", "Store manager overseeing store incidents & service authorities"),
        ("OPERATIONS_TEAM", "Store-specific internal operations team member"),
        ("EXTERNAL_AUTHORITY", "External service contractor / technician"),
        ("SYSTEM_ADMIN", "System administrator"),
    ]
    roles = {}
    for name, desc in roles_data:
        r = Role(name=name, description=desc)
        db.add(r)
        db.flush()
        roles[name] = r

    # 2. Stores (5)
    stores_data = [
        ("STR-HYD-01", "Hyderabad Central Store", "South", "Hyderabad", "Banjara Hills Road No. 12, Hyderabad 500034", "+91-40-5550-0101"),
        ("STR-BLR-02", "Bengaluru Indiranagar Flagship", "South", "Bengaluru", "100 Feet Road, Indiranagar, Bengaluru 560038", "+91-80-5550-0102"),
        ("STR-MUM-03", "Mumbai Bandra West Store", "West", "Mumbai", "Linking Road, Bandra West, Mumbai 400050", "+91-22-5550-0103"),
        ("STR-CHE-04", "Chennai Phoenix Market Store", "South", "Chennai", "Velachery Main Road, Chennai 600042", "+91-44-5550-0104"),
        ("STR-DEL-05", "Delhi Connaught Place Store", "North", "New Delhi", "Block B, Connaught Place, New Delhi 110001", "+91-11-5550-0105"),
    ]
    stores = []
    for code, name, region, city, addr, phone in stores_data:
        s = Store(store_code=code, name=name, region=region, city=city, address=addr, phone=phone)
        db.add(s)
        db.flush()
        stores.append(s)

    # 3. Users: 1 Admin, 5 Store Managers, 5 Store-Specific Ops Teams & Members, 20 Employees
    admin_user = User(
        employee_code="ADM-001",
        full_name="Aarav Mehta",
        email="admin@smartstore.ai",
        phone="+91-90000-00001",
        designation="Platform System Administrator",
        hashed_password=demo_pwd,
        role_id=roles["SYSTEM_ADMIN"].id,
    )
    db.add(admin_user)
    db.flush()

    managers = []
    mgr_names = ["Vikram Rao", "Ananya Iyer", "Rohan Deshmukh", "Karthik Subramanian", "Neha Kapoor"]
    for idx, st in enumerate(stores):
        m = User(
            employee_code=f"MGR-{idx+1:03d}",
            full_name=mgr_names[idx],
            email=f"manager{idx+1}@smartstore.ai",
            phone=f"+91-90000-0010{idx+1}",
            designation="Store Manager",
            hashed_password=demo_pwd,
            role_id=roles["STORE_MANAGER"].id,
            store_id=st.id,
        )
        db.add(m)
        db.flush()
        st.manager_id = m.id
        managers.append(m)

    # 4. Store-Specific Operational Teams (1-2 per store) & Operational Members
    teams = []
    ops_members = []
    ops_names = ["Siddharth Verma", "Deepika Joshi", "Arjun Menon", "Kavya Reddy", "Rohit Kulkarni"]
    for idx, st in enumerate(stores):
        t_fac = Team(name=f"{st.city} Facilities Ops", specialization="FACILITIES", store_id=st.id)
        t_it = Team(name=f"{st.city} IT & POS Ops", specialization="IT_OPERATIONS", store_id=st.id)
        db.add_all([t_fac, t_it])
        db.flush()
        teams.extend([t_fac, t_it])

        om = User(
            employee_code=f"OPS-{idx+1:03d}",
            full_name=ops_names[idx],
            email=f"ops{idx+1}@smartstore.ai",
            phone=f"+91-90000-0020{idx+1}",
            designation="Store Operations Specialist",
            specialization="FACILITIES",
            hashed_password=demo_pwd,
            role_id=roles["OPERATIONS_TEAM"].id,
            store_id=st.id,
            team_id=t_fac.id,
        )
        db.add(om)
        db.flush()
        ops_members.append(om)

    # 20 Store Employees (4 per store)
    emp_users = []
    first_names = ["Rahul", "Sneha", "Amit", "Pooja", "Kiran", "Divya", "Manish", "Swati", "Nikhil", "Ritu",
                   "Suresh", "Meera", "Varun", "Nandini", "Gaurav", "Shreya", "Tarun", "Anjali", "Pranav", "Lavanya"]
    for i in range(20):
        st = stores[i % len(stores)]
        u = User(
            employee_code=f"EMP-{i+1:03d}",
            full_name=f"{first_names[i]} Sharma",
            email=f"employee{i+1}@smartstore.ai",
            phone=f"+91-90000-003{i+1:02d}",
            designation="Store Associate",
            hashed_password=demo_pwd,
            role_id=roles["STORE_EMPLOYEE"].id,
            store_id=st.id,
        )
        db.add(u)
        db.flush()
        emp_users.append(u)

    # 5. SLA Policies (P1-P4)
    sla_defs = [
        ("Critical Safety & Outage SLA", "P1", "CRITICAL", 15, 45, 120, 15),
        ("High Business Impact SLA", "P2", "HIGH", 30, 90, 240, 30),
        ("Medium Operational SLA", "P3", "MEDIUM", 120, 240, 480, 120),
        ("Low Routine Maintenance SLA", "P4", "LOW", 480, 720, 1440, 480),
    ]
    sla_map = {}
    for name, prio, sev, ack, arr, res, esc in sla_defs:
        p = SLAPolicy(
            name=name,
            priority=prio,
            severity=sev,
            ack_target_minutes=ack,
            arrival_target_minutes=arr,
            resolution_target_minutes=res,
            escalation_after_minutes=esc,
        )
        db.add(p)
        db.flush()
        sla_map[prio] = p

    # 6. Service Categories (10)
    cat_defs = [
        ("ELECTRICAL", "LIGHTING_FAILURE", "Lighting Failure", "ELECTRICIAN", "FACILITIES"),
        ("ELECTRICAL", "ELECTRICAL_WIRING", "Electrical Wiring & Panel", "ELECTRICIAN", "FACILITIES"),
        ("HVAC", "AC_MALFUNCTION", "Air Conditioning Malfunction", "AC_TECHNICIAN", "FACILITIES"),
        ("REFRIGERATION", "REFRIGERATION_FAILURE", "Refrigeration & Cold Storage Failure", "REFRIGERATION_TECHNICIAN", "FACILITIES"),
        ("PLUMBING", "PLUMBING_LEAKAGE", "Plumbing & Water Leakage", "PLUMBER", "FACILITIES"),
        ("FURNITURE", "FURNITURE_DAMAGE", "Furniture & Fixture Damage", "CARPENTER", "FACILITIES"),
        ("POS_BILLING", "POS_MALFUNCTION", "POS & Billing Terminal Failure", "IT_TECHNICIAN", "IT_OPERATIONS"),
        ("NETWORK", "NETWORK_OUTAGE", "Store Network & Wi-Fi Outage", "IT_TECHNICIAN", "IT_OPERATIONS"),
        ("SECURITY", "SECURITY_CAMERA_FAILURE", "CCTV & Security System Failure", "SECURITY_TECHNICIAN", "LOSS_PREVENTION"),
        ("GENERAL_MAINTENANCE", "GENERAL_ISSUE", "General Store Maintenance", "ELECTRICIAN", "FACILITIES"),
    ]
    cat_objs = {}
    for ccode, scode, dname, spec, dept in cat_defs:
        c = ServiceCategory(
            category_code=ccode,
            subcategory_code=scode,
            display_name=dname,
            required_specialization=spec,
            default_internal_department=dept,
        )
        db.add(c)
        db.flush()
        cat_objs[scode] = c

    # 7. External Service Authorities (12 — Primary & Backup across specializations)
    auth_defs = [
        ("ELECTRICIAN_01", "Rajesh Kumar", "Senior Licensed Electrician", "+91-98000-10001", "rajesh.elec@demo-vendor.local", "ELECTRICIAN", "ELECTRICAL", "All Metro Stores", "WHATSAPP", "AVAILABLE", 14.0, 65.0, 32, 1, ["LIGHTING_FAILURE", "ELECTRICAL_WIRING", "GENERAL_ISSUE"], True, 1),
        ("ELECTRICIAN_02", "Imran Shaikh", "Backup Electrical Contractor", "+91-98000-10002", "imran.elec@demo-vendor.local", "ELECTRICIAN", "ELECTRICAL", "All Metro Stores", "SMS", "AVAILABLE", 22.0, 80.0, 18, 2, ["LIGHTING_FAILURE", "ELECTRICAL_WIRING"], False, 2),
        ("AC_TECHNICIAN_01", "Sandeep Kulkarni", "Master HVAC & AC Technician", "+91-98000-10003", "sandeep.hvac@demo-vendor.local", "AC_TECHNICIAN", "HVAC", "All Metro Stores", "WHATSAPP", "AVAILABLE", 18.0, 95.0, 29, 0, ["AC_MALFUNCTION"], True, 1),
        ("AC_TECHNICIAN_02", "Manoj Tiwari", "Backup HVAC Specialist", "+91-98000-10004", "manoj.hvac@demo-vendor.local", "AC_TECHNICIAN", "HVAC", "All Metro Stores", "SMS", "AVAILABLE", 28.0, 110.0, 14, 1, ["AC_MALFUNCTION"], False, 2),
        ("REFRIG_TECH_01", "Venkatesh Murthy", "Cold Chain & Chiller Engineer", "+91-98000-10005", "venkatesh.cold@demo-vendor.local", "REFRIGERATION_TECHNICIAN", "REFRIGERATION", "All Metro Stores", "WHATSAPP", "AVAILABLE", 12.0, 75.0, 24, 0, ["REFRIGERATION_FAILURE"], True, 1),
        ("REFRIG_TECH_02", "Farhan Ali", "Backup Refrigeration Technician", "+91-98000-10006", "farhan.cold@demo-vendor.local", "REFRIGERATION_TECHNICIAN", "REFRIGERATION", "All Metro Stores", "SMS", "AVAILABLE", 25.0, 90.0, 11, 1, ["REFRIGERATION_FAILURE"], False, 2),
        ("PLUMBER_01", "Ramesh Yadav", "Commercial Plumbing Specialist", "+91-98000-10007", "ramesh.plumb@demo-vendor.local", "PLUMBER", "PLUMBING", "All Metro Stores", "SMS", "AVAILABLE", 19.0, 70.0, 21, 1, ["PLUMBING_LEAKAGE"], True, 1),
        ("PLUMBER_02", "Harish Gowda", "Backup Plumbing Contractor", "+91-98000-10008", "harish.plumb@demo-vendor.local", "PLUMBER", "PLUMBING", "All Metro Stores", "WHATSAPP", "AVAILABLE", 30.0, 85.0, 9, 0, ["PLUMBING_LEAKAGE"], False, 2),
        ("CARPENTER_01", "Mohan Vishwakarma", "Retail Fixture & Carpentry Lead", "+91-98000-10009", "mohan.carp@demo-vendor.local", "CARPENTER", "FURNITURE", "All Metro Stores", "EMAIL", "AVAILABLE", 35.0, 120.0, 19, 0, ["FURNITURE_DAMAGE"], True, 1),
        ("IT_TECH_01", "Nitin Bansal", "POS & Retail Network Engineer", "+91-98000-10010", "nitin.it@demo-vendor.local", "IT_TECHNICIAN", "POS_BILLING", "All Metro Stores", "WHATSAPP", "AVAILABLE", 15.0, 50.0, 41, 1, ["POS_MALFUNCTION", "NETWORK_OUTAGE"], True, 1),
        ("IT_TECH_02", "Sameer Deshpande", "Backup POS & Network Technician", "+91-98000-10011", "sameer.it@demo-vendor.local", "IT_TECHNICIAN", "NETWORK", "All Metro Stores", "EMAIL", "AVAILABLE", 24.0, 65.0, 16, 0, ["POS_MALFUNCTION", "NETWORK_OUTAGE"], False, 2),
        ("SEC_TECH_01", "Balaji Naidu", "CCTV & Access Control Engineer", "+91-98000-10012", "balaji.sec@demo-vendor.local", "SECURITY_TECHNICIAN", "SECURITY", "All Metro Stores", "SMS", "AVAILABLE", 20.0, 80.0, 15, 0, ["SECURITY_CAMERA_FAILURE"], True, 1),
    ]
    authorities = []
    for code, fname, desig, phone, email, spec, scat, cov, chan, avail, avg_resp, avg_res, comp, rej, subcodes, is_prim, rank in auth_defs:
        a = ServiceAuthority(
            authority_code=code,
            full_name=fname,
            designation=desig,
            phone=phone,
            email=email,
            hashed_password=demo_pwd,
            specialization=spec,
            service_category=scat,
            coverage_area=cov,
            preferred_channel=chan,
            availability_status=avail,
            avg_response_minutes=avg_resp,
            avg_resolution_minutes=avg_res,
            total_completed=comp,
            total_rejected=rej,
        )
        db.add(a)
        db.flush()
        authorities.append(a)
        for st in stores:
            db.add(ServiceAuthorityStore(authority_id=a.id, store_id=st.id, is_primary_for_store=is_prim))
        for sc in subcodes:
            if sc in cat_objs:
                db.add(ServiceAuthorityCategory(authority_id=a.id, service_category_id=cat_objs[sc].id, is_primary=is_prim, priority_rank=rank))

    # 8. Equipment & Simulated Sensor Telemetry (15 items across 5 stores)
    eq_templates = [
        ("HVAC-ROOF-01", "Main Floor HVAC Chiller Unit", "HVAC", "First Floor Ceiling", "Daikin", 46, 14200, 4, 27.8, 5.4, 4.8),
        ("REF-DAIRY-02", "Dairy & Frozen Walk-In Cooler", "REFRIGERATION", "Cold Chain Aisle 4", "BlueStar", 38, 18500, 3, 6.2, 4.1, 3.9),
        ("POS-LANE-01", "Primary Billing POS Server", "POS", "Ground Floor Checkout", "NCR", 22, 7400, 1, 36.0, 1.1, 0.8),
    ]
    equipment_items = []
    eq_idx = 1
    for st in stores:
        for code_pfx, ename, etype, area, mfg, age, hrs, fails, temp, tvar, vib in eq_templates:
            eq = Equipment(
                equipment_code=f"{st.store_code}-{code_pfx}",
                name=f"{ename} ({st.city})",
                equipment_type=etype,
                store_id=st.id,
                location_area=area,
                manufacturer=mfg,
                install_date=now - timedelta(days=age * 30),
                operating_hours=hrs + (eq_idx * 120),
                age_months=age + (eq_idx % 12),
                historical_failures=fails + (1 if st.id == stores[0].id and etype == "HVAC" else 0),
                status="DEGRADED" if (etype == "HVAC" and st.id in (stores[0].id, stores[2].id)) else "OPERATIONAL",
                is_simulated_sensor=True,
            )
            db.add(eq)
            db.flush()
            equipment_items.append(eq)

            db.add(EquipmentMaintenance(
                equipment_id=eq.id,
                maintenance_type="PREVENTIVE",
                performed_by="Vendor Maintenance Team",
                notes="Quarterly inspection and filter/coil cleaning.",
                cost=4500.0,
                performed_at=now - timedelta(days=95 + eq_idx * 5),
            ))
            db.add(EquipmentSensorReading(
                equipment_id=eq.id,
                temperature_c=temp + (1.5 if st.id == stores[0].id else 0.0),
                temperature_variance=tvar + (1.2 if st.id == stores[0].id else 0.0),
                vibration_mm_s=vib,
                power_draw_kw=4.2,
                is_simulated=True,
                recorded_at=now - timedelta(minutes=15),
            ))
            eq_idx += 1

    # 9. 110+ Historical Incidents across stores, categories, priorities & statuses
    rng = random.Random(2026)
    sample_scenarios = [
        ("AC unit not cooling near billing counter", "The AC unit near the billing area is blowing warm air and customers are experiencing discomfort.", "HVAC", "AC_MALFUNCTION", "AC_TECHNICIAN", "HIGH", "P2", 72.0, "First Floor — Billing Area"),
        ("Ceiling lights flickering in electronics aisle", "Four LED ceiling panels near aisle 3 are flickering and two went completely dark.", "ELECTRICAL", "LIGHTING_FAILURE", "ELECTRICIAN", "MEDIUM", "P3", 48.0, "Aisle 3 — Electronics"),
        ("Dairy chiller temperature rising above 7C", "Walk-in dairy refrigerator compressor is making loud rattling noise and temp crossed 7C.", "REFRIGERATION", "REFRIGERATION_FAILURE", "REFRIGERATION_TECHNICIAN", "CRITICAL", "P1", 92.0, "Cold Chain — Dairy Section"),
        ("Water leakage near restroom sink pipe", "Steady water leak from the supply pipe under the customer restroom sink.", "PLUMBING", "PLUMBING_LEAKAGE", "PLUMBER", "HIGH", "P2", 65.0, "Ground Floor — Restroom"),
        ("Display rack shelf hinge broken", "Wooden display shelf in apparel section has a broken support bracket and is tilting.", "FURNITURE", "FURNITURE_DAMAGE", "CARPENTER", "LOW", "P4", 32.0, "Apparel — Menswear"),
        ("POS terminal 2 card reader unresponsive", "Checkout lane 2 POS terminal freezes during card tap and fails to print receipts.", "POS_BILLING", "POS_MALFUNCTION", "IT_TECHNICIAN", "HIGH", "P2", 74.0, "Ground Floor — Checkout Lane 2"),
        ("CCTV camera 4 offline at rear exit", "Security camera covering the loading dock and rear exit shows no video feed.", "SECURITY", "SECURITY_CAMERA_FAILURE", "SECURITY_TECHNICIAN", "HIGH", "P2", 68.0, "Rear Loading Dock"),
        ("Store Wi-Fi router dropping packets", "Handheld inventory scanners losing connection intermittently across floor 1.", "NETWORK", "NETWORK_OUTAGE", "IT_TECHNICIAN", "MEDIUM", "P3", 54.0, "Back Office & Floor 1"),
    ]

    statuses_pool = ["CLOSED", "CLOSED", "CLOSED", "RESOLVED", "IN_PROGRESS", "ACCEPTED", "NOTIFIED", "ESCALATED"]

    for i in range(112):
        st = stores[i % len(stores)]
        emp = emp_users[i % len(emp_users)]
        title, desc, cat, subcat, spec, sev, prio, score, area = sample_scenarios[i % len(sample_scenarios)]
        rep_at = now - timedelta(days=rng.randint(0, 28), hours=rng.randint(0, 23))
        inc_status = statuses_pool[i % len(statuses_pool)] if i < 95 else rng.choice(["NOTIFIED", "ACCEPTED", "IN_PROGRESS", "RESOLVED"])
        sla = sla_map[prio]
        ack_at = rep_at + timedelta(minutes=rng.randint(6, 28)) if inc_status != "NOTIFIED" else None
        arr_at = rep_at + timedelta(minutes=rng.randint(25, 65)) if inc_status in ("IN_PROGRESS", "RESOLVED", "CLOSED") else None
        res_at = rep_at + timedelta(minutes=rng.randint(55, 160)) if inc_status in ("RESOLVED", "CLOSED") else None
        breached = (i % 9 == 0)

        inc = Incident(
            incident_code=f"INC-2026-{i+1:05d}",
            title=f"{title} ({st.city})",
            description=desc,
            store_id=st.id,
            store_area=area,
            reporter_id=emp.id,
            category=cat,
            subcategory=subcat,
            priority=prio,
            severity=sev,
            severity_score=score,
            severity_explanation=f"Seeded historical severity {score}/100",
            status=inc_status,
            internal_department="IT_OPERATIONS" if cat in ("POS_BILLING", "NETWORK") else "FACILITIES",
            required_specialization=spec,
            external_dispatch_required=True,
            sla_policy_id=sla.id,
            ack_due_at=rep_at + timedelta(minutes=sla.ack_target_minutes),
            arrival_due_at=rep_at + timedelta(minutes=sla.arrival_target_minutes),
            resolution_due_at=rep_at + timedelta(minutes=sla.resolution_target_minutes),
            acknowledged_at=ack_at,
            arrived_at=arr_at,
            resolved_at=res_at,
            verified_at=res_at + timedelta(minutes=15) if inc_status == "CLOSED" and res_at else None,
            closed_at=res_at + timedelta(minutes=15) if inc_status == "CLOSED" and res_at else None,
            sla_breached=breached,
            escalated_count=1 if inc_status == "ESCALATED" else 0,
            reported_at=rep_at,
        )
        db.add(inc)
        db.flush()

        db.add(IncidentHistory(
            incident_id=inc.id,
            from_status="REPORTED",
            to_status=inc_status,
            actor_type="SYSTEM",
            actor_name="SmartStore AI",
            note=f"Triaged as {cat}/{subcat} ({sev}).",
            created_at=rep_at,
        ))

        matching_auth = next((a for a in authorities if a.specialization == spec), authorities[0])
        sa_status = "RESOLVED" if inc_status in ("RESOLVED", "CLOSED") else ("WORK_IN_PROGRESS" if inc_status == "IN_PROGRESS" else "NOTIFIED")
        db.add(IncidentServiceAssignment(
            incident_id=inc.id,
            authority_id=matching_auth.id,
            assignment_role="PRIMARY",
            status=sa_status,
            idempotency_key=f"seed-sa-{inc.id}",
            assigned_at=rep_at + timedelta(minutes=1),
            acknowledged_at=ack_at,
            completed_at=res_at,
        ))

        # Link store-specific operational team & member assignment
        store_idx = i % len(stores)
        store_team = teams[store_idx * 2]
        store_ops_member = ops_members[store_idx]
        db.add(IncidentAssignment(
            incident_id=inc.id,
            team_id=store_team.id,
            assigned_user_id=store_ops_member.id,
            status="COMPLETED" if inc_status in ("RESOLVED", "CLOSED") else ("IN_PROGRESS" if inc_status == "IN_PROGRESS" else "ASSIGNED"),
            notes="Store-specific operational team assignment.",
        ))

        if inc_status in ("RESOLVED", "CLOSED") and res_at:
            db.add(IncidentResolution(
                incident_id=inc.id,
                resolved_by_type="EXTERNAL_AUTHORITY",
                resolved_by_name=matching_auth.full_name,
                root_cause="Component wear / power fluctuation",
                resolution_notes="Replaced faulty component and verified normal operation.",
                first_time_fix=(i % 10 != 0),
                resolved_at=res_at,
            ))

        if i < 25:
            notif = Notification(
                incident_id=inc.id,
                recipient_type="SERVICE_AUTHORITY",
                recipient_id=matching_auth.id,
                recipient_name=matching_auth.full_name,
                recipient_contact=matching_auth.phone,
                channel=matching_auth.preferred_channel,
                subject=f"Service Request {inc.incident_code}",
                message_body=f"Sandbox notification for {inc.incident_code} at {st.name}",
                status="ACKNOWLEDGED" if ack_at else "SENT",
                provider_message_id=f"sandbox-seed-{inc.id}",
                idempotency_key=f"seed-notif-{inc.id}",
                sent_at=rep_at + timedelta(minutes=1),
                acknowledged_at=ack_at,
            )
            db.add(notif)
            db.flush()
            db.add(NotificationLog(
                notification_id=notif.id,
                attempt_number=1,
                provider=f"sandbox_{matching_auth.preferred_channel.lower()}",
                status=notif.status,
                provider_response=notif.provider_message_id,
            ))

    db.commit()
    return {
        "seeded": True,
        "stores": len(stores),
        "users": 31,
        "authorities": len(authorities),
        "incidents": 112,
        "equipment": len(equipment_items),
    }


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        res = seed_all(session)
        print("Seed result:", res)
    finally:
        session.close()

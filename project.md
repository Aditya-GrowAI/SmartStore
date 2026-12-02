# SmartStore AI — Master Architecture & Engineering Plan

**Challenge:** RET-01: Smart Store Incident Manager | Accenture & ServiceNow HackNow Challenge  
**Version:** 1.0.0  
**Status:** Phase 1 — Architecture & Specification Analysis

---

## Executive Summary

**SmartStore AI** is an enterprise-grade, AI-powered retail incident management and predictive store operations platform. Unlike traditional ticketing tools that only log issues, SmartStore AI performs multimodal incident understanding (text, image, voice, video), automated severity scoring, intelligent dispatch to registered external service authorities (Electrician, AC Technician, Plumber, Carpenter, IT/POS, Refrigeration, Security), direct multi-channel notifications (SMS, WhatsApp, Email, In-App), SLA & escalation enforcement, ML-driven predictive maintenance, semantic incident correlation/RCA, and an authorization-aware Management AI Copilot.

---

## MVP vs. Advanced Functionality

### MVP (Core End-to-End Operational Platform)
1. **Authentication & RBAC:** JWT auth, password hashing (`bcrypt`), 6 roles (`Store Employee`, `Store Manager`, `Operations Team`, `Regional Manager`, `External Service Authority`, `System Administrator`), backend-enforced permissions, audit logging.
2. **Database & Seeding:** Normalized 24-table schema with SQLAlchemy + Alembic migrations (PostgreSQL + `pgvector` in production, SQLite fallback for local/CI verification) and realistic seeded demo data (5 stores, 20 employees, 5 managers, 4 teams, 12+ service authorities, 110+ historical incidents, equipment & sensor data).
3. **Employee Incident Reporting:** Multimodal intake (text, image, voice/video metadata), AI prefill & structured classification (Gemini API + deterministic fallback when API key is absent), unique `INC-YYYY-NNNNN` IDs, confirmation summary.
4. **Intelligent Severity & Prioritization:** Transparent rule-based P1–P4 scoring engine with safety-critical overrides + extensible ML hook.
5. **Service Authority Management & Category Mapping:** Full CRUD for external professionals, multi-store/multi-specialization assignments, primary/backup mapping per category/subcategory.
6. **Automatic Service Authority Dispatch & External Portal:** Automated selection engine (specialization, store coverage, availability, working hours, workload, response history), expiring signed token/OTP portal for external technicians to acknowledge, accept/reject, set ETA, update progress, upload repair evidence, and submit resolution.
7. **Multi-Channel Notification Engine:** Provider-ready adapters for SMS (Twilio/MSG91), WhatsApp (Twilio/Cloud API), Email (SMTP), and In-App notifications, with `PENDING/SENT/DELIVERED/FAILED/ACKNOWLEDGED` states, sandbox/test mode by default, retry queue, and delivery logs.
8. **SLA & Escalation Engine:** Background scheduler checking acknowledgement/arrival/resolution targets, countdowns, overdue alerts, and automatic backup authority + manager escalation.
9. **Core Role Dashboards & Analytics:** All 21 frontend screens implemented cleanly with light enterprise SaaS theme (white/light-gray surfaces, navy/blue primary, teal accents), Recharts visualizations, and live database-backed KPIs.

### Advanced Functionality (Intelligence, Prediction & Enterprise Readiness)
1. **Predictive Maintenance Engine:** Scikit-learn / XGBoost model trained on equipment age, historical failures, maintenance frequency, operating hours, and synthetic sensor readings (clearly tagged as simulated vs. real) to output risk score, failure probability, risk tier, and preventive actions.
2. **Incident Correlation & Root Cause Analysis (RCA):** Sentence-Transformer / Gemini embeddings + cosine similarity (or `pgvector`) to detect duplicates, recurring equipment failures, and regional spikes, requiring human confirmation before marking root causes as established.
3. **Management AI Copilot:** Controlled tool-calling assistant for Store & Regional Managers that queries authorized backend services (never raw SQL) to answer operational questions with natural language, supporting records, charts, recommendations, and timestamps.
4. **ServiceNow Integration Readiness:** Canonical incident payload, assignment group mapping, status transition hooks, and outbound/inbound sync adapter interface (disabled cleanly unless ServiceNow credentials are configured).

---

## 1. System Architecture Diagram

```mermaid
flowchart TB
    subgraph Clients["Client Applications"]
        WebApp["React + TypeScript + Vite SPA (Internal Roles)"]
        ExtPortal["Mobile-First External Authority Portal (Token / OTP)"]
    end

    subgraph Edge["API Gateway & Security"]
        FastAPI["FastAPI Application Server"]
        AuthMW["JWT Auth, RBAC & Signed External Token Middleware"]
        RateLimit["Rate Limiter & Audit Logger"]
    end

    subgraph CoreServices["Core Domain Services"]
        IncidentSvc["Incident & Lifecycle Service"]
        DispatchSvc["Auto-Dispatch & Fallback Engine"]
        AuthoritySvc["Service Authority & Mapping Service"]
        SLASvc["SLA Monitor & Escalation Scheduler"]
        NotifySvc["Notification Orchestrator & Retry Worker"]
        AnalyticsSvc["Database-Backed Analytics Service"]
        SNOWAdapter["ServiceNow Sync Adapter (Ready)"]
    end

    subgraph AILayer["AI & ML Intelligence Layer"]
        MultimodalAI["Gemini Multimodal & Vision Analyzer + Pydantic Validator"]
        SeverityEngine["Rule + ML Severity Scoring Engine"]
        CorrEngine["Embeddings & Semantic Correlation / RCA"]
        PredMaint["Scikit-Learn / XGBoost Predictive Maintenance"]
        CopilotSvc["Controlled Tool-Calling Management Copilot"]
    end

    subgraph DataInfra["Data, Storage & External Providers"]
        PG[("PostgreSQL + pgvector")]
        ObjStore["Configurable Object Storage (Local / S3)"]
        SMS["Twilio / MSG91 SMS"]
        WA["WhatsApp Business / Twilio"]
        SMTP["SMTP Email Provider"]
    end

    WebApp --> FastAPI
    ExtPortal --> FastAPI
    FastAPI --> AuthMW --> RateLimit
    RateLimit --> CoreServices
    CoreServices --> AILayer
    CoreServices --> PG
    AILayer --> PG
    IncidentSvc --> ObjStore
    NotifySvc --> SMS
    NotifySvc --> WA
    NotifySvc --> SMTP
```

---

## 2. Database ER Diagram

All 24 normalized PostgreSQL tables with foreign keys, indexes, and auditability:

```mermaid
erDiagram
    roles ||--o{ users : "assigned_to"
    stores ||--o{ users : "employs"
    stores ||--o{ teams : "hosts"
    stores ||--o{ incidents : "occurs_at"
    users ||--o{ incidents : "reports"
    incidents ||--o{ incident_media : "attaches"
    incidents ||--o{ incident_assignments : "internal_owner"
    teams ||--o{ incident_assignments : "handles"
    incidents ||--o{ incident_history : "tracks"
    incidents ||--o{ incident_comments : "discusses"
    incidents ||--o{ incident_resolutions : "resolves"
    sla_policies ||--o{ incidents : "governs"

    service_categories ||--o{ service_authority_categories : "maps"
    service_authorities ||--o{ service_authority_categories : "specializes_in"
    service_authorities ||--o{ service_authority_stores : "covers"
    stores ||--o{ service_authority_stores : "covered_by"

    incidents ||--o{ incident_service_assignments : "dispatches_to"
    service_authorities ||--o{ incident_service_assignments : "receives"
    incident_service_assignments ||--o{ service_authority_responses : "logs_response"

    incidents ||--o{ notifications : "triggers"
    notifications ||--o{ notification_logs : "records_attempts"

    stores ||--o{ equipment : "contains"
    equipment ||--o{ equipment_maintenance : "serviced_via"
    equipment ||--o{ equipment_sensor_readings : "emits"
    equipment ||--o{ incident_predictions : "forecasts"
    users ||--o{ audit_logs : "performs"
```

### Key Table Groups (24 Tables)
1. **Identity & Org:** `roles`, `users`, `stores`, `teams`
2. **Incident Core:** `incidents`, `incident_media`, `incident_assignments`, `incident_history`, `incident_comments`, `incident_resolutions`, `sla_policies`
3. **Service Authority & Dispatch:** `service_authorities`, `service_categories`, `service_authority_categories`, `service_authority_stores`, `incident_service_assignments`, `service_authority_responses`
4. **Notifications:** `notifications`, `notification_logs`
5. **Predictive Maintenance & Correlation:** `equipment`, `equipment_maintenance`, `equipment_sensor_readings`, `incident_predictions`
6. **Governance:** `audit_logs`

---

## 3. Complete Folder Structure

```text
Smart Store Management/
├── project.md
├── docker-compose.yml
├── .gitignore
├── Backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── .env.example
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── security.py
│   │   │   ├── permissions.py
│   │   │   ├── rate_limit.py
│   │   │   └── storage.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py          # roles, users, stores, teams
│   │   │   ├── incident.py      # incidents, media, assignments, history, comments, resolutions, sla_policies
│   │   │   ├── authority.py     # service_authorities, service_categories, mappings, store coverage, service_assignments, responses
│   │   │   ├── notification.py  # notifications, notification_logs
│   │   │   ├── equipment.py     # equipment, maintenance, sensor_readings, predictions
│   │   │   └── audit.py         # audit_logs
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── incident.py
│   │   │   ├── authority.py
│   │   │   ├── dispatch.py
│   │   │   ├── notification.py
│   │   │   ├── ai.py
│   │   │   ├── analytics.py
│   │   │   └── prediction.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── incident_service.py
│   │   │   ├── severity_engine.py
│   │   │   ├── ai_analyzer.py
│   │   │   ├── authority_service.py
│   │   │   ├── dispatch_engine.py
│   │   │   ├── notification_service.py
│   │   │   ├── sla_scheduler.py
│   │   │   ├── predictive_engine.py
│   │   │   ├── correlation_service.py
│   │   │   ├── copilot_service.py
│   │   │   ├── analytics_service.py
│   │   │   └── servicenow_adapter.py
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── routes/
│   │   │       ├── auth.py
│   │   │       ├── incidents.py
│   │   │       ├── ai.py
│   │   │       ├── authorities.py
│   │   │       ├── dispatch.py
│   │   │       ├── notifications.py
│   │   │       ├── analytics.py
│   │   │       ├── predictions.py
│   │   │       ├── external.py
│   │   │       └── admin.py
│   │   └── scripts/
│   │       └── seed_data.py
│   └── tests/
│       ├── conftest.py
│       ├── test_auth_rbac.py
│       ├── test_incidents_dispatch.py
│       ├── test_external_portal_lifecycle.py
│       ├── test_sla_escalation.py
│       └── test_ai_predictions_copilot.py
└── Frontend/
    ├── Dockerfile
    ├── package.json
    ├── tsconfig.json
    ├── vite.config.ts
    ├── index.html
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── index.css
        ├── lib/
        │   ├── api.ts
        │   ├── auth.tsx
        │   └── utils.ts
        ├── types/
        │   └── index.ts
        ├── components/
        │   ├── layout/
        │   │   ├── AppShell.tsx
        │   │   ├── Sidebar.tsx
        │   │   └── Topbar.tsx
        │   ├── ui/              # Reusable enterprise UI primitives
        │   └── shared/          # StatusBadge, SeverityBadge, SLACountdown, DataTable, EmptyState
        └── pages/
            ├── LoginPage.tsx
            ├── EmployeeDashboardPage.tsx
            ├── ReportIncidentPage.tsx
            ├── IncidentDetailPage.tsx
            ├── OperationsDashboardPage.tsx
            ├── StoreManagerDashboardPage.tsx
            ├── ServiceAuthorityDirectoryPage.tsx
            ├── ServiceAuthorityFormPage.tsx
            ├── ServiceCategoryMappingPage.tsx
            ├── NotificationTrackingPage.tsx
            ├── ServiceAuthorityPerformancePage.tsx
            ├── ExternalPortalPage.tsx
            ├── RegionalDashboardPage.tsx
            ├── PredictiveMaintenancePage.tsx
            ├── IncidentAnalyticsPage.tsx
            ├── AICopilotPage.tsx
            ├── UserManagementPage.tsx
            ├── StoreManagementPage.tsx
            ├── TeamManagementPage.tsx
            ├── SLAConfigurationPage.tsx
            └── SystemSettingsPage.tsx
```

---

## 4. Frontend & Backend Module Breakdown

### Backend Modules
- **`core/`**: Settings (`pydantic-settings`), DB session/engine, JWT & password hashing, RBAC dependency decorators, rate limiter, local/S3 file storage.
- **`models/`**: 24 SQLAlchemy ORM models with explicit constraints, indexes, and JSON/vector metadata fields.
- **`services/ai_analyzer.py`**: Gemini multimodal integration (text + image + audio transcript) with strict Pydantic output validation (`AIIncidentAnalysis`) and deterministic NLP keyword/vision fallback when offline/unconfigured. Never fabricates service authority names or contacts.
- **`services/severity_engine.py`**: Transparent weighted rule-based scoring (safety, customer impact, operational disruption, financial impact, urgency, affected area count) + hard safety-critical overrides (e.g., exposed wiring, gas/refrigerant leak, fire hazard -> P1).
- **`services/dispatch_engine.py`**: Matches validated category/subcategory -> required specialization -> registered active authorities covering the store -> checks availability & working hours -> scores by primary/backup rank, active workload, and historical response time -> creates `incident_service_assignments` -> triggers `notification_service`.
- **`services/sla_scheduler.py`**: Async background loop checking `ACKNOWLEDGED`, `ARRIVAL`, and `RESOLUTION` SLA deadlines; triggers backup authority dispatch and manager/regional escalation on breach.
- **`services/predictive_engine.py`**: Scikit-learn `RandomForestClassifier` / `GradientBoostingClassifier` (plus XGBoost if available) trained on equipment age, failure counts, operating hours, temperature variance, and maintenance intervals.
- **`services/correlation_service.py`**: Generates vector embeddings (Sentence Transformers / Gemini embeddings / TF-IDF fallback) for incident descriptions and computes cosine similarity to flag potential duplicates, recurring equipment failures, and regional spikes.
- **`services/copilot_service.py`**: Controlled tool-calling agent for Store & Regional Managers with strict role-scoped query tools (`get_unresolved_by_store`, `get_sla_at_risk`, `get_authority_performance`, `get_high_risk_equipment`, `get_failure_trends`, `get_rejected_assignments`).

### Frontend Modules (21 Screens)
1. **Auth & Intake:** `LoginPage`, `EmployeeDashboardPage`, `ReportIncidentPage` (text, image, voice recorder/upload, AI prefill + confirmation card), `IncidentDetailPage` (full timeline, evidence, comments, internal + external assignment status, manager verification/closure).
2. **Operations & Store Management:** `OperationsDashboardPage`, `StoreManagerDashboardPage`, `ServiceAuthorityDirectoryPage`, `ServiceAuthorityFormPage`, `ServiceCategoryMappingPage`, `NotificationTrackingPage`, `ServiceAuthorityPerformancePage`.
3. **External Authority:** `ExternalPortalPage` (mobile-first, token/OTP verified, accept/reject with reason, ETA input, status progression, repair evidence upload, completion notes).
4. **Regional & Intelligence:** `RegionalDashboardPage`, `PredictiveMaintenancePage`, `IncidentAnalyticsPage`, `AICopilotPage`.
5. **System Administration:** `UserManagementPage`, `StoreManagementPage`, `TeamManagementPage`, `SLAConfigurationPage`, `SystemSettingsPage`.

---

## 5. API Specifications

| Group | Method & Endpoint | Purpose | Auth / Roles |
|---|---|---|---|
| **Auth** | `POST /api/auth/login` | Authenticate & issue JWT | Public |
| | `POST /api/auth/register` | Register employee/user | Admin |
| | `GET /api/auth/me` | Current user profile & role | Authenticated |
| **Incidents** | `GET /api/incidents` | List incidents (role & filter scoped) | Authenticated |
| | `POST /api/incidents` | Submit incident + trigger AI + auto-dispatch | Employee, Manager, Ops, Admin |
| | `GET /api/incidents/{id}` | Full incident details, timeline, assignments | Scoped Authenticated |
| | `POST /api/incidents/{id}/assign` | Manual internal team or authority assignment | Manager, Ops, Admin |
| | `PATCH /api/incidents/{id}/status` | Update lifecycle state (incl. verify/close) | Scoped Authenticated |
| | `POST /api/incidents/{id}/resolve` | Submit resolution & evidence | Ops, Manager, Admin |
| | `POST /api/incidents/{id}/comments` | Add comment / evidence | Scoped Authenticated |
| **AI** | `POST /api/ai/analyze-incident` | Multimodal AI extraction & prefill | Authenticated |
| | `POST /api/ai/classify` | Classify category, subcategory, severity | Authenticated |
| | `POST /api/ai/recommend-assignment` | Recommend authority & internal team | Manager, Ops, Admin |
| | `GET /api/ai/find-related-incidents` | Semantic similarity & RCA candidates | Manager, Regional, Ops, Admin |
| | `POST /api/ai/copilot` | Tool-calling Management Copilot query | Store Manager, Regional Manager, Admin |
| **Authorities** | `GET/POST /api/service-authorities` | List / register external authorities | Manager, Regional, Admin |
| | `GET/PATCH/DELETE /api/service-authorities/{id}` | Update / deactivate authority | Manager, Admin |
| | `PATCH /api/service-authorities/{id}/availability` | Update availability status | Manager, Admin |
| | `GET/POST /api/service-categories` | List / configure categories | Manager, Admin |
| | `GET/POST/DELETE /api/service-category-mappings` | Primary & backup category-authority mappings | Manager, Admin |
| **Dispatch** | `POST /api/dispatch/{incident_id}` | Trigger or re-trigger authority dispatch | Manager, Ops, Admin |
| | `POST /api/dispatch/{incident_id}/acknowledge` | Acknowledge dispatch | Manager, Authority |
| | `POST /api/dispatch/{incident_id}/accept` | Accept dispatch + ETA | Manager, Authority |
| | `POST /api/dispatch/{incident_id}/reject` | Reject with reason + trigger fallback | Manager, Authority |
| | `PATCH /api/dispatch/{incident_id}/status` | Update work status (`ON_THE_WAY`, `WORK_IN_PROGRESS`) | Manager, Authority |
| | `POST /api/dispatch/{incident_id}/complete` | Submit repair evidence & completion notes | Manager, Authority |
| **Notifications** | `GET /api/notifications` | List notifications & delivery logs | Authenticated (scoped) |
| | `GET /api/notifications/{id}` | Notification detail & retry history | Scoped Authenticated |
| | `POST /api/notifications/{id}/retry` | Retry failed notification | Manager, Admin |
| **Analytics** | `GET /api/analytics/overview` | KPI summary cards | Manager, Regional, Ops, Admin |
| | `GET /api/analytics/stores` | Store-wise comparison metrics | Regional, Admin, Manager |
| | `GET /api/analytics/teams` | Internal team performance | Ops, Manager, Regional, Admin |
| | `GET /api/analytics/service-authorities` | Authority response/resolution metrics | Manager, Regional, Admin |
| | `GET /api/analytics/trends` | Time-series incident & SLA trends | Manager, Regional, Admin |
| **Predictions** | `GET /api/predictions/equipment-risk` | ML equipment risk scores & actions | Manager, Regional, Ops, Admin |
| | `GET /api/predictions/forecast` | Store/category failure forecast | Manager, Regional, Admin |
| **External Portal** | `POST /api/external/verify` | Verify signed link token / OTP | External Token / Public |
| | `GET /api/external/assignments` | List assignments scoped to authority | External Token |
| | `GET /api/external/assignments/{id}` | Assignment detail (sanitized, no PII) | External Token |
| **Admin** | `CRUD /api/admin/users, stores, teams, sla-policies, settings` | System administration & audit logs | System Admin (read subset for Manager) |

---

## 6. AI Integration Design

1. **Multimodal Intake (`ai_analyzer.py`):**
   - Accepts text description, optional uploaded image(s), and optional voice audio/transcript.
   - Calls Gemini API (`gemini-2.5-flash` / multimodal) when `GEMINI_API_KEY` is configured; falls back gracefully to a deterministic structured NLP classifier when unconfigured or in offline tests.
   - All AI responses are strictly validated via Pydantic (`AIIncidentAnalysis`): `category`, `subcategory`, `severity`, `internal_department`, `required_specialization`, `external_dispatch_required`, `customer_impact`, `recommended_actions`, `missing_information`, `confidence`.
   - **Guardrail:** AI outputs *never* contain service authority names, phone numbers, or emails; the backend independently queries `service_authorities` and `service_authority_categories`.
2. **Severity Engine (`severity_engine.py`):**
   - Computes transparent 0–100 score across 6 weighted dimensions + deterministic safety rules (e.g., electrical sparks, smoke, refrigerant leak, flooding near power -> forced `P1 CRITICAL`).
3. **Incident Correlation & RCA (`correlation_service.py`):**
   - Computes text embeddings on incident title + description + category; compares against historical incidents in a rolling window to surface duplicates, recurring equipment issues, and regional spikes with confidence scores. Flags RCA as *Suspected (Requires Human Confirmation)*.
4. **Predictive Maintenance (`predictive_engine.py`):**
   - Trains Scikit-learn model on `equipment` + `equipment_maintenance` + `equipment_sensor_readings` features; outputs `risk_score`, `failure_probability`, `risk_category`, `recommended_action`, and `is_simulated=True` marker for demo sensor data.
5. **Management AI Copilot (`copilot_service.py`):**
   - Uses controlled function/tool calling against scoped Python query services. No arbitrary SQL generation or execution. Every answer includes data timestamp, supporting record IDs, optional chart series, and actionable recommendations.

---

## 7. Service Authority Dispatch Workflow

```mermaid
sequenceDiagram
    participant Emp as Store Employee
    participant API as FastAPI + AI Engine
    participant Dispatch as Dispatch Engine
    participant Notify as Notification Worker
    participant Auth1 as Primary Service Authority
    participant Auth2 as Backup Service Authority
    participant Mgr as Store Manager

    Emp->>API: Submit Incident (text/image/voice)
    API->>API: AI Classify + Rule Severity + Create INC-ID
    API->>Dispatch: Request External Dispatch (Store + Subcategory)
    Dispatch->>Dispatch: Match Specialization + Store + Availability + Hours + Workload
    alt Registered Authority Found
        Dispatch->>Notify: Create Assignment & Queue SMS/WhatsApp/Email
        Notify-->>Auth1: Send Sanitized Request + Expiring Portal Link
        Notify-->>Mgr: Assignment Confirmation
        alt Primary Acknowledges within SLA Window
            Auth1->>API: Acknowledge -> Accept (ETA) -> On The Way -> In Progress -> Resolved + Evidence
            API-->>Mgr: Notify Repair Completed
            Mgr->>API: Verify & Close Incident
        else Primary Rejects or SLA Window Expires
            Dispatch->>Notify: Escalate to Backup Authority + Alert Manager
            Notify-->>Auth2: Send Sanitized Request + Expiring Portal Link
        end
    else No Authority Registered
        Dispatch-->>Mgr: Alert Store Manager for Manual Assignment
    end
```

---

## 8. Notification Architecture

- **Channels:** SMS (`Twilio` / `MSG91`), WhatsApp (`Twilio WhatsApp` / `WhatsApp Cloud API`), Email (`SMTP`), and In-App (`notifications` table).
- **Safe Default:** `NOTIFICATION_MODE=sandbox` by default so demo/test runs never send real messages to sample phone numbers; provider adapters log exact payloads and mark `SENT (SANDBOX)` or `FAILED` honestly—never fabricating live carrier `DELIVERED` receipts. When `NOTIFICATION_MODE=live` and valid credentials are present, real provider APIs are invoked and provider message IDs are recorded.
- **Privacy:** Outbound authority messages contain *only* Incident ID, Store name/address, Issue category, Store area, Severity, sanitized description, expected response target, Store Manager contact, and expiring secure link—never employee/customer PII.
- **Reliability:** Idempotency keys prevent duplicate dispatches; failed deliveries increment `retry_count` and trigger exponential backoff retries + manager failure alerts.

---

## 9. Development Milestones

1. **Milestone 1 (Phase 1–2):** Architecture (`project.md`), Backend skeleton, 24-table SQLAlchemy schema, Alembic migrations, JWT Auth & RBAC, Audit logging, Database Seeding script.
2. **Milestone 2 (Phase 3–4):** Frontend React + Vite + Tailwind + shadcn-style UI shell, Login, Role Dashboards, Incident Reporting (multimodal intake), Incident Detail & Lifecycle Timeline.
3. **Milestone 3 (Phase 5–6):** Service Authority Directory, Add/Edit Authority, Category-to-Authority Mapping, Notification Tracking, Notification Worker, Mobile-First External Service Authority Portal (token/OTP).
4. **Milestone 4 (Phase 7–8):** Gemini Multimodal AI Analyzer + Pydantic validation, Rule + ML Severity Engine, Automatic Dispatch Engine, SLA Monitor & Backup Escalation Scheduler.
5. **Milestone 5 (Phase 9–10):** Predictive Maintenance ML Engine, Semantic Incident Correlation / RCA, Management AI Copilot, Enterprise Analytics Dashboard, Admin Screens, ServiceNow Adapter, End-to-End QA & Acceptance Verification.

---

## 10. Technical Risks & Mitigation Strategies

| Risk | Impact | Mitigation |
|---|---|---|
| **LLM Hallucinating Authority Details** | Wrong person dispatched or invalid contact | Strict Pydantic schema omits authority fields; backend independently queries `service_authorities` table. |
| **LLM API Outage or Missing Key** | Incident intake blocked | Deterministic keyword/rule NLP fallback ensures classification and dispatch never fail. |
| **Accidental Real SMS/WhatsApp to Demo Numbers** | Spam / compliance risk | Default `NOTIFICATION_MODE=sandbox` blocks live carrier calls unless explicitly enabled with real credentials. |
| **Silent Incident Drops (No Authority / Rejection)** | Unresolved store hazard | Mandatory fallback to backup authority + immediate Store Manager alert + SLA escalation loop. |
| **Unauthorized Data Access in Copilot / External Portal** | Data leak across stores/roles | Copilot uses role-scoped backend query tools (no raw SQL); External Portal uses expiring signed tokens scoped to assigned incidents only. |
| **Local DB Environment Variance** | Setup friction without local Postgres | SQLAlchemy models + Alembic support PostgreSQL+`pgvector` in production and SQLite seamlessly for local dev/testing. |

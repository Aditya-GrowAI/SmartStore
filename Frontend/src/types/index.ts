export type RoleName =
  | "STORE_EMPLOYEE"
  | "STORE_MANAGER"
  | "OPERATIONS_TEAM"
  | "EXTERNAL_AUTHORITY"
  | "SYSTEM_ADMIN";

export interface User {
  id: number;
  auth_user_id?: string | null;
  employee_code: string;
  full_name: string;
  email: string;
  phone?: string | null;
  designation?: string | null;
  specialization?: string | null;
  role: RoleName;
  store_id?: number | null;
  store_name?: string | null;
  team_id?: number | null;
  team_name?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface Store {
  id: number;
  store_code: string;
  name: string;
  region: string;
  city: string;
  address: string;
  phone?: string | null;
  manager_id?: number | null;
  is_active: boolean;
}

export interface IncidentSummary {
  id: number;
  incident_code: string;
  title: string;
  description: string;
  store_id: number;
  store_name?: string | null;
  store_area: string;
  reporter_id: number;
  reporter_name?: string | null;
  category: string;
  subcategory: string;
  priority: string;
  severity: string;
  severity_score: number;
  status: string;
  required_specialization?: string | null;
  sla_breached: boolean;
  ack_due_at?: string | null;
  resolution_due_at?: string | null;
  reported_at: string;
  assigned_authority_name?: string | null;
  assigned_authority_status?: string | null;
}

export interface IncidentDetail extends IncidentSummary {
  severity_explanation?: string | null;
  internal_department?: string | null;
  external_dispatch_required: boolean;
  ai_analysis_json?: AIAnalysis | null;
  ai_confidence?: number | null;
  acknowledged_at?: string | null;
  arrived_at?: string | null;
  resolved_at?: string | null;
  verified_at?: string | null;
  closed_at?: string | null;
  escalated_count: number;
  media: { id: number; media_type: string; file_url: string; created_at: string }[];
  history: {
    id: number;
    from_status?: string | null;
    to_status: string;
    actor_type: string;
    actor_name: string;
    note?: string | null;
    created_at: string;
  }[];
  comments: {
    id: number;
    author_type: string;
    author_name: string;
    body: string;
    is_internal: boolean;
    created_at: string;
  }[];
  service_assignments: {
    id: number;
    authority_id: number;
    authority_code: string;
    authority_name: string;
    authority_designation: string;
    authority_phone: string;
    specialization: string;
    assignment_role: string;
    status: string;
    estimated_arrival_minutes?: number | null;
    assigned_at: string;
    acknowledged_at?: string | null;
    accepted_at?: string | null;
    completed_at?: string | null;
  }[];
  expected_response_minutes?: number | null;
  notification_status?: string | null;
}

export interface AIAnalysis {
  suggested_title: string;
  category: string;
  subcategory: string;
  severity: string;
  priority: string;
  internal_department: string;
  required_specialization: string;
  external_dispatch_required: boolean;
  customer_impact: string;
  safety_risk: boolean;
  recommended_actions: string[];
  missing_information: string[];
  confidence: number;
  model_source: string;
}

export interface ServiceAuthority {
  id: number;
  authority_code: string;
  full_name: string;
  designation: string;
  phone: string;
  alt_phone?: string | null;
  email: string;
  specialization: string;
  service_category: string;
  coverage_area: string;
  working_hours: string;
  availability_status: string;
  preferred_channel: string;
  is_active: boolean;
  avg_response_minutes: number;
  avg_resolution_minutes: number;
  total_completed: number;
  total_rejected: number;
  store_ids: number[];
  store_names: string[];
  category_subcodes: string[];
  created_at: string;
}

export interface ServiceCategory {
  id: number;
  category_code: string;
  subcategory_code: string;
  display_name: string;
  required_specialization: string;
  default_internal_department: string;
  description?: string | null;
  is_active: boolean;
}

export interface CategoryMapping {
  id: number;
  authority_id: number;
  authority_code: string;
  authority_name: string;
  service_category_id: number;
  category_code: string;
  subcategory_code: string;
  display_name: string;
  is_primary: boolean;
  priority_rank: number;
}

export interface NotificationItem {
  id: number;
  incident_id?: number | null;
  recipient_type: string;
  recipient_name: string;
  recipient_contact: string;
  channel: string;
  subject?: string | null;
  message_body: string;
  status: string;
  provider_message_id?: string | null;
  failure_reason?: string | null;
  retry_count: number;
  sent_at?: string | null;
  acknowledged_at?: string | null;
  created_at: string;
  logs: {
    id: number;
    attempt_number: number;
    provider: string;
    status: string;
    provider_response?: string | null;
    created_at: string;
  }[];
}

export interface EquipmentRisk {
  equipment_id: number;
  equipment_code: string;
  equipment_name: string;
  equipment_type: string;
  store_id: number;
  store_name: string;
  location_area: string;
  age_months: number;
  operating_hours: number;
  historical_failures: number;
  latest_temperature_c?: number | null;
  latest_temperature_variance?: number | null;
  risk_score: number;
  failure_probability: number;
  risk_category: string;
  recommended_action: string;
  maintenance_recommendation: string;
  is_simulated_data: boolean;
  generated_at: string;
}

export interface AnalyticsOverview {
  total_incidents: number;
  open_incidents: number;
  critical_incidents: number;
  overdue_incidents: number;
  avg_acknowledgement_minutes: number;
  avg_arrival_minutes: number;
  avg_resolution_minutes: number;
  sla_compliance_rate: number;
  recurrence_rate: number;
  first_time_resolution_rate: number;
  notification_delivery_rate: number;
  by_category: { name: string; value: number }[];
  by_severity: { name: string; value: number }[];
  by_status: { name: string; value: number }[];
}

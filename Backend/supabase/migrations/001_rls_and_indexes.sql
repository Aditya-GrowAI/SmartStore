-- SmartStore AI — Supabase Row Level Security (RLS), Store Isolation & Indexes

-- Helper functions to resolve current authenticated user's role & store_id from auth.uid()
CREATE OR REPLACE FUNCTION public.current_app_role()
RETURNS text
LANGUAGE sql
STABLE
SECURITY DEFINER
AS $$
  SELECT r.name
  FROM public.users u
  JOIN public.roles r ON r.id = u.role_id
  WHERE u.auth_user_id = auth.uid()::text
  LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.current_app_store_id()
RETURNS integer
LANGUAGE sql
STABLE
SECURITY DEFINER
AS $$
  SELECT u.store_id
  FROM public.users u
  WHERE u.auth_user_id = auth.uid()::text
  LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.current_app_user_id()
RETURNS integer
LANGUAGE sql
STABLE
SECURITY DEFINER
AS $$
  SELECT u.id
  FROM public.users u
  WHERE u.auth_user_id = auth.uid()::text
  LIMIT 1;
$$;

-- Enable RLS across core operational tables
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.stores ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.teams ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.incidents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.incident_media ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.incident_assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.incident_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.incident_comments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.incident_resolutions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;

-- Stores: Admin sees all; store users see their own store
DROP POLICY IF EXISTS stores_select_policy ON public.stores;
CREATE POLICY stores_select_policy ON public.stores
  FOR SELECT USING (
    public.current_app_role() = 'SYSTEM_ADMIN'
    OR id = public.current_app_store_id()
  );

-- Teams: Admin manages all; Store Manager & Ops Team see/manage only their store's teams
DROP POLICY IF EXISTS teams_store_isolation ON public.teams;
CREATE POLICY teams_store_isolation ON public.teams
  FOR ALL USING (
    public.current_app_role() = 'SYSTEM_ADMIN'
    OR store_id = public.current_app_store_id()
  );

-- Users: Admin sees all; Store Manager sees own store; users see themselves
DROP POLICY IF EXISTS users_store_isolation ON public.users;
CREATE POLICY users_store_isolation ON public.users
  FOR SELECT USING (
    public.current_app_role() = 'SYSTEM_ADMIN'
    OR id = public.current_app_user_id()
    OR (public.current_app_role() = 'STORE_MANAGER' AND store_id = public.current_app_store_id())
  );

-- Incidents: Admin sees all; Store Manager sees own store; Employee sees own reported; Ops Team sees assigned in own store
DROP POLICY IF EXISTS incidents_store_isolation ON public.incidents;
CREATE POLICY incidents_store_isolation ON public.incidents
  FOR SELECT USING (
    public.current_app_role() = 'SYSTEM_ADMIN'
    OR (public.current_app_role() = 'STORE_MANAGER' AND store_id = public.current_app_store_id())
    OR (public.current_app_role() = 'STORE_EMPLOYEE' AND reporter_id = public.current_app_user_id())
    OR (
      public.current_app_role() = 'OPERATIONS_TEAM'
      AND store_id = public.current_app_store_id()
      AND EXISTS (
        SELECT 1 FROM public.incident_assignments ia
        WHERE ia.incident_id = incidents.id
          AND (ia.assigned_user_id = public.current_app_user_id()
               OR ia.team_id = (SELECT team_id FROM public.users WHERE id = public.current_app_user_id()))
      )
    )
  );

-- Incident Assignments: strictly isolated by store
DROP POLICY IF EXISTS assignments_store_isolation ON public.incident_assignments;
CREATE POLICY assignments_store_isolation ON public.incident_assignments
  FOR ALL USING (
    public.current_app_role() = 'SYSTEM_ADMIN'
    OR EXISTS (
      SELECT 1 FROM public.incidents i
      WHERE i.id = incident_assignments.incident_id
        AND i.store_id = public.current_app_store_id()
    )
  );

-- Audit logs: Admin only
DROP POLICY IF EXISTS audit_logs_admin_only ON public.audit_logs;
CREATE POLICY audit_logs_admin_only ON public.audit_logs
  FOR SELECT USING (public.current_app_role() = 'SYSTEM_ADMIN');

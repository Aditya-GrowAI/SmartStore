import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "./lib/auth";
import { AppShell } from "./components/layout/AppShell";
import { LoginPage } from "./pages/LoginPage";
import { EmployeeDashboardPage } from "./pages/EmployeeDashboardPage";
import { ReportIncidentPage } from "./pages/ReportIncidentPage";
import { IncidentDetailPage } from "./pages/IncidentDetailPage";
import { OperationsDashboardPage } from "./pages/OperationsDashboardPage";
import { StoreManagerDashboardPage } from "./pages/StoreManagerDashboardPage";
import { ServiceAuthorityDirectoryPage } from "./pages/ServiceAuthorityDirectoryPage";
import { ServiceAuthorityFormPage } from "./pages/ServiceAuthorityFormPage";
import { ServiceCategoryMappingPage } from "./pages/ServiceCategoryMappingPage";
import { NotificationTrackingPage } from "./pages/NotificationTrackingPage";
import { ServiceAuthorityPerformancePage } from "./pages/ServiceAuthorityPerformancePage";
import { ExternalPortalPage } from "./pages/ExternalPortalPage";
import { DuplicateIncidentsPage } from "./pages/DuplicateIncidentsPage";
import { StoreOperationsTeamPage } from "./pages/StoreOperationsTeamPage";
import { PredictiveMaintenancePage } from "./pages/PredictiveMaintenancePage";
import { IncidentAnalyticsPage } from "./pages/IncidentAnalyticsPage";
import { AICopilotPage } from "./pages/AICopilotPage";
import { UserManagementPage } from "./pages/UserManagementPage";
import { StoreManagementPage } from "./pages/StoreManagementPage";
import { TeamManagementPage } from "./pages/TeamManagementPage";
import { SLAConfigurationPage } from "./pages/SLAConfigurationPage";
import { SystemSettingsPage } from "./pages/SystemSettingsPage";
import { LoadingState } from "./components/shared/Badges";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8"><LoadingState text="Restoring session..." /></div>;
  if (!user) return <Navigate to="/login" replace />;
  return <AppShell>{children}</AppShell>;
}

function DefaultRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8"><LoadingState /></div>;
  if (!user) return <Navigate to="/login" replace />;
  if (user.role === "STORE_MANAGER") return <Navigate to="/manager" replace />;
  if (user.role === "OPERATIONS_TEAM") return <Navigate to="/operations" replace />;
  if (user.role === "SYSTEM_ADMIN") return <Navigate to="/admin/settings" replace />;
  return <Navigate to="/employee" replace />;
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/external-portal" element={<ExternalPortalPage />} />

            <Route path="/employee" element={<ProtectedRoute><EmployeeDashboardPage /></ProtectedRoute>} />
            <Route path="/report" element={<ProtectedRoute><ReportIncidentPage /></ProtectedRoute>} />
            <Route path="/incidents/:id" element={<ProtectedRoute><IncidentDetailPage /></ProtectedRoute>} />
            <Route path="/operations" element={<ProtectedRoute><OperationsDashboardPage /></ProtectedRoute>} />
            <Route path="/manager" element={<ProtectedRoute><StoreManagerDashboardPage /></ProtectedRoute>} />
            <Route path="/authorities" element={<ProtectedRoute><ServiceAuthorityDirectoryPage /></ProtectedRoute>} />
            <Route path="/authorities/new" element={<ProtectedRoute><ServiceAuthorityFormPage /></ProtectedRoute>} />
            <Route path="/authorities/:id/edit" element={<ProtectedRoute><ServiceAuthorityFormPage /></ProtectedRoute>} />
            <Route path="/category-mapping" element={<ProtectedRoute><ServiceCategoryMappingPage /></ProtectedRoute>} />
            <Route path="/notifications" element={<ProtectedRoute><NotificationTrackingPage /></ProtectedRoute>} />
            <Route path="/authority-performance" element={<ProtectedRoute><ServiceAuthorityPerformancePage /></ProtectedRoute>} />
            <Route path="/duplicates" element={<ProtectedRoute><DuplicateIncidentsPage /></ProtectedRoute>} />
            <Route path="/store-operations" element={<ProtectedRoute><StoreOperationsTeamPage /></ProtectedRoute>} />
            <Route path="/predictive" element={<ProtectedRoute><PredictiveMaintenancePage /></ProtectedRoute>} />
            <Route path="/analytics" element={<ProtectedRoute><IncidentAnalyticsPage /></ProtectedRoute>} />
            <Route path="/copilot" element={<ProtectedRoute><AICopilotPage /></ProtectedRoute>} />
            <Route path="/admin/users" element={<ProtectedRoute><UserManagementPage /></ProtectedRoute>} />
            <Route path="/admin/stores" element={<ProtectedRoute><StoreManagementPage /></ProtectedRoute>} />
            <Route path="/admin/teams" element={<ProtectedRoute><TeamManagementPage /></ProtectedRoute>} />
            <Route path="/admin/sla" element={<ProtectedRoute><SLAConfigurationPage /></ProtectedRoute>} />
            <Route path="/admin/settings" element={<ProtectedRoute><SystemSettingsPage /></ProtectedRoute>} />

            <Route path="/" element={<DefaultRedirect />} />
            <Route path="*" element={<DefaultRedirect />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;

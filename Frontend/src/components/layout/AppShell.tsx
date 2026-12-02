import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bell,
  Bot,
  Building2,
  ClipboardList,
  Clock,
  Cpu,
  GitMerge,
  LayoutDashboard,
  LogOut,
  Menu,
  PlusCircle,
  Settings,
  ShieldCheck,
  Store,
  Users,
  UserCog,
  Wrench,
  X,
} from "lucide-react";
import { useAuth } from "../../lib/auth";
import { cn } from "../../lib/utils";
import type { RoleName } from "../../types";

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
  roles: RoleName[];
}

const NAV_ITEMS: NavItem[] = [
  { label: "Employee Portal", to: "/employee", icon: <LayoutDashboard className="w-4 h-4" />, roles: ["STORE_EMPLOYEE", "STORE_MANAGER", "SYSTEM_ADMIN"] },
  { label: "Report Incident", to: "/report", icon: <PlusCircle className="w-4 h-4" />, roles: ["STORE_EMPLOYEE", "STORE_MANAGER", "OPERATIONS_TEAM", "SYSTEM_ADMIN"] },
  { label: "Operations Queue", to: "/operations", icon: <ClipboardList className="w-4 h-4" />, roles: ["OPERATIONS_TEAM", "STORE_MANAGER", "REGIONAL_MANAGER", "SYSTEM_ADMIN"] },
  { label: "Store Manager", to: "/manager", icon: <Store className="w-4 h-4" />, roles: ["STORE_MANAGER", "REGIONAL_MANAGER", "SYSTEM_ADMIN"] },
  { label: "Service Authorities", to: "/authorities", icon: <Wrench className="w-4 h-4" />, roles: ["STORE_MANAGER", "REGIONAL_MANAGER", "SYSTEM_ADMIN"] },
  { label: "Category Mapping", to: "/category-mapping", icon: <GitMerge className="w-4 h-4" />, roles: ["STORE_MANAGER", "REGIONAL_MANAGER", "SYSTEM_ADMIN"] },
  { label: "Notifications", to: "/notifications", icon: <Bell className="w-4 h-4" />, roles: ["STORE_MANAGER", "OPERATIONS_TEAM", "REGIONAL_MANAGER", "SYSTEM_ADMIN"] },
  { label: "Authority Metrics", to: "/authority-performance", icon: <Activity className="w-4 h-4" />, roles: ["STORE_MANAGER", "REGIONAL_MANAGER", "SYSTEM_ADMIN"] },
  { label: "Regional View", to: "/regional", icon: <Building2 className="w-4 h-4" />, roles: ["REGIONAL_MANAGER", "SYSTEM_ADMIN"] },
  { label: "Predictive Maint.", to: "/predictive", icon: <Cpu className="w-4 h-4" />, roles: ["STORE_MANAGER", "OPERATIONS_TEAM", "REGIONAL_MANAGER", "SYSTEM_ADMIN"] },
  { label: "Incident Analytics", to: "/analytics", icon: <BarChart3 className="w-4 h-4" />, roles: ["STORE_MANAGER", "REGIONAL_MANAGER", "SYSTEM_ADMIN"] },
  { label: "AI Copilot", to: "/copilot", icon: <Bot className="w-4 h-4" />, roles: ["STORE_MANAGER", "REGIONAL_MANAGER", "SYSTEM_ADMIN"] },
  { label: "Users", to: "/admin/users", icon: <Users className="w-4 h-4" />, roles: ["SYSTEM_ADMIN", "REGIONAL_MANAGER"] },
  { label: "Stores", to: "/admin/stores", icon: <Store className="w-4 h-4" />, roles: ["SYSTEM_ADMIN"] },
  { label: "Teams", to: "/admin/teams", icon: <UserCog className="w-4 h-4" />, roles: ["SYSTEM_ADMIN"] },
  { label: "SLA Policies", to: "/admin/sla", icon: <Clock className="w-4 h-4" />, roles: ["SYSTEM_ADMIN", "STORE_MANAGER"] },
  { label: "System Settings", to: "/admin/settings", icon: <Settings className="w-4 h-4" />, roles: ["SYSTEM_ADMIN", "REGIONAL_MANAGER"] },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  if (!user) return <>{children}</>;

  const visibleNav = NAV_ITEMS.filter((item) => item.roles.includes(user.role));

  const sidebarContent = (
    <div className="flex flex-col h-full bg-slate-900 text-slate-100 w-64">
      <div className="flex items-center gap-2.5 px-5 py-4 border-b border-slate-800">
        <div className="w-8 h-8 rounded-lg bg-teal-600 flex items-center justify-center">
          <ShieldCheck className="w-5 h-5 text-white" />
        </div>
        <div>
          <div className="text-sm font-bold tracking-tight text-white">SmartStore AI</div>
          <div className="text-[11px] text-teal-400 font-medium">Retail Operations</div>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {visibleNav.map((item) => {
          const active = location.pathname === item.to || (item.to !== "/" && location.pathname.startsWith(item.to + "/"));
          return (
            <Link
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "flex items-center gap-2.5 px-3 py-2 rounded-md text-xs font-medium transition-colors",
                active
                  ? "bg-blue-700 text-white"
                  : "text-slate-300 hover:bg-slate-800 hover:text-white"
              )}
            >
              {item.icon}
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="p-4 border-t border-slate-800 bg-slate-950/40">
        <div className="text-xs font-semibold text-white truncate">{user.full_name}</div>
        <div className="text-[11px] text-slate-400 truncate">{user.role.replace(/_/g, " ")}</div>
        {user.store_name && <div className="text-[11px] text-teal-400 truncate mt-0.5">{user.store_name}</div>}
        <button
          onClick={() => {
            logout();
            navigate("/login");
          }}
          className="mt-3 w-full flex items-center justify-center gap-1.5 px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 transition-colors cursor-pointer"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="hidden lg:block shrink-0">{sidebarContent}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="relative z-10">{sidebarContent}</div>
          <div className="flex-1 bg-black/50" onClick={() => setMobileOpen(false)} />
          <button
            onClick={() => setMobileOpen(false)}
            className="absolute top-3 right-3 z-20 p-2 rounded-full bg-white text-slate-900"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 bg-white border-b border-slate-200 px-4 lg:px-6 flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-md border border-slate-200 text-slate-600"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Enterprise Incident & Predictive Store Operations
            </span>
          </div>
          <div className="flex items-center gap-3">
            <Link
              to="/external-portal"
              className="text-xs font-medium text-teal-700 hover:text-teal-800 border border-teal-200 bg-teal-50 px-2.5 py-1 rounded-md"
            >
              External Portal
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}

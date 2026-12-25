import {
  NavLink,
  Link
} from "react-router-dom";

import {
  ShieldCheck,
  LayoutDashboard,
  Users,
  ScanFace,
  Camera,
  FileText,
  BarChart3,
  Activity,
  Shield,
  Database,
  Settings,
  LogOut
} from "lucide-react";

const workspace = [

  {
    name: "Dashboard",
    path: "dashboard",
    icon: LayoutDashboard
  },
  {
    name: "Manage Users",
    path: "users",
    icon: Users
  },
  {
    name: "AI Detections",
    path: "detections",
    icon: ScanFace
  },
  {
    name: "Live Verifications",
    path: "verifications",
    icon: Camera
  },
  {
    name: "Reports",
    path: "reports",
    icon: FileText
  },
  {
    name: "Analytics",
    path: "analytics",
    icon: BarChart3
  }

];

const security = [

  {
    name: "Login Activity",
    path: "login-activity",
    icon: Activity
  },
  {
    name: "Audit Logs",
    path: "audit-logs",
    icon: Shield
  },
  {
    name: "Database Backups",
    path: "backups",
    icon: Database
  },
  {
    name: "Settings",
    path: "settings",
    icon: Settings
  }

];

export default function AdminSidebar({
  onLogout,
  open,
  onClose
}) {

  function renderLinks(items) {

    return items.map(item => {

      const Icon = item.icon;

      return (

        <NavLink
          key={item.path}
          to={`/admin/${item.path}`}
          onClick={onClose}
          className={({ isActive }) =>
            `dg-nav-link ${
              isActive ? "dg-nav-active" : ""
            }`
          }
        >

          <Icon size={19} />

          <span>{item.name}</span>

        </NavLink>
      );
    });
  }

  return (

    <aside
      className={`dg-sidebar ${
        open ? "dg-sidebar-open" : ""
      }`}
    >

      <Link to="/" className="dg-brand">

        <ShieldCheck size={30} />

        <span>
          DeepGuard <b>AI</b>
        </span>

      </Link>

      <div className="dg-admin-label">
        ADMIN PORTAL
      </div>

      <nav>

        <div className="dg-nav-heading">
          WORKSPACE
        </div>

        {renderLinks(workspace)}

        <div className="dg-nav-heading">
          SECURITY
        </div>

        {renderLinks(security)}

      </nav>

      <div className="dg-sidebar-bottom">

        <button
          className="dg-logout-btn"
          onClick={onLogout}
        >

          <LogOut size={19} />

          Logout

        </button>

        <small>
          DeepGuard AI · Admin Console
        </small>

      </div>

    </aside>
  );
}
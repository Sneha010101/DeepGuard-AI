import {
  Menu,
  ShieldCheck
} from "lucide-react";

import {
  useAuth
} from "../context/AuthContext";

export default function AdminNavbar({
  onMenu
}) {

  const { user } = useAuth();

  const initials = (
    user?.name || "Admin"
  )
    .split(" ")
    .slice(0, 2)
    .map(word => word[0])
    .join("")
    .toUpperCase();

  return (

    <header className="dg-navbar">

      <div className="dg-navbar-left">

        <button
          className="dg-menu-btn"
          onClick={onMenu}
          aria-label="Open navigation"
        >

          <Menu size={24} />

        </button>

        <span>Administration Console</span>

      </div>

      <div className="dg-navbar-right">

        <div className="dg-secure-label">

          <ShieldCheck size={17} />

          Admin Session

        </div>

        <div className="dg-avatar">

          {initials}

        </div>

        <div className="dg-profile">

          <strong>
            {user?.name}
          </strong>

          <small>Administrator</small>

        </div>

      </div>

    </header>
  );
}
import { useState } from "react";

import {
  Outlet,
  useNavigate
} from "react-router-dom";

import AdminSidebar from
  "../components/AdminSidebar";

import AdminNavbar from
  "../components/AdminNavbar";

import {
  useAuth
} from "../context/AuthContext";

import {
  getErrorMessage
} from "../services/api";

export default function AdminLayout() {

  const { logout } = useAuth();

  const navigate = useNavigate();

  const [menuOpen, setMenuOpen] =
    useState(false);

  const [error, setError] = useState("");

  async function handleLogout() {

    if (!window.confirm(
      "Do you want to logout?"
    )) {
      return;
    }

    try {

      await logout();

      navigate(
        "/admin/login",
        { replace: true }
      );

    } catch (err) {

      setError(
        getErrorMessage(err)
      );
    }
  }

  return (

    <div className="dg-admin">

      {menuOpen && (

        <button
          className="dg-overlay"
          aria-label="Close navigation"
          onClick={() => setMenuOpen(false)}
        />

      )}

      <AdminSidebar
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
        onLogout={handleLogout}
      />

      <div className="dg-main">

        <AdminNavbar
          onMenu={() =>
            setMenuOpen(!menuOpen)
          }
        />

        <main className="dg-content">

          {error && (

            <div
              className="dg-error"
              role="alert"
            >

              {error}

            </div>
          )}

          <Outlet />

        </main>

      </div>

    </div>
  );
}
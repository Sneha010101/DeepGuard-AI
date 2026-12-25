import {
  Navigate,
  Outlet
} from "react-router-dom";

import {
  useAuth
} from "../context/AuthContext";

export default function ProtectedRoute() {

  const { user, loading } = useAuth();

  if (loading) {

    return (

      <div className="dg-loading">

        <div className="dg-spinner" />

        <p>Verifying secure session...</p>

      </div>
    );
  }

  if (
    !user ||
    user.role !== "admin" ||
    user.status !== "active"
  ) {

    return (

      <Navigate
        to="/admin/login"
        replace
      />
    );
  }

  return <Outlet />;
}
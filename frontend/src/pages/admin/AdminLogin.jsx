import { useState } from "react";

import {
  Link,
  Navigate,
  useNavigate
} from "react-router-dom";

import {
  ShieldCheck,
  Mail,
  LockKeyhole,
  Eye,
  EyeOff,
  ArrowRight
} from "lucide-react";

import {
  useAuth
} from "../../context/AuthContext";

import {
  getErrorMessage
} from "../../services/api";

export default function AdminLogin() {

  const { login, user, loading } = useAuth();

  const navigate = useNavigate();

  const [email, setEmail] = useState("");

  const [password, setPassword] = useState("");

  const [showPassword, setShowPassword] =
    useState(false);

  const [error, setError] = useState("");

  const [submitting, setSubmitting] =
    useState(false);

  async function handleSubmit(event) {

    event.preventDefault();

    setError("");

    setSubmitting(true);

    try {

      await login(
        email.trim(),
        password
      );

      setPassword("");

      navigate(
        "/admin/dashboard",
        { replace: true }
      );

    } catch (err) {

      setError(
        err.response
          ? getErrorMessage(err)
          : err.message
      );

    } finally {

      setSubmitting(false);
    }
  }

  if (loading) {

    return (

      <div className="dg-loading">
        Verifying session...
      </div>
    );
  }

  if (
    user?.role === "admin" &&
    user?.status === "active"
  ) {

    return (

      <Navigate
        to="/admin/dashboard"
        replace
      />
    );
  }

  return (

    <div className="dg-login-page">

      <div className="dg-login-intro">

        <div className="dg-brand">

          <ShieldCheck size={36} />

          <span>
            DeepGuard <b>AI</b>
          </span>

        </div>

        <div className="dg-login-art">

          <ShieldCheck size={110} />

        </div>

        <span className="dg-eyebrow">
          ADMINISTRATION CONSOLE
        </span>

        <h1>
          Secure Access.
          <br />
          Intelligent Control.
        </h1>

        <p>
          Monitor AI detections, manage users
          and maintain the security of your
          digital authenticity platform.
        </p>

      </div>

      <div className="dg-login-side">

        <div className="dg-login-card">

          <div className="dg-login-icon">
            <LockKeyhole size={30} />
          </div>

          <h2>Administrator Login</h2>

          <p>
            Sign in with your authorized
            administrator account.
          </p>

          {error && (

            <div
              className="dg-error"
              role="alert"
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit}>

            <label htmlFor="admin-email">
              Email Address
            </label>

            <div className="dg-input">

              <Mail size={19} />

              <input
                id="admin-email"
                type="email"
                placeholder="Enter admin email"
                autoComplete="username"
                value={email}
                onChange={e =>
                  setEmail(e.target.value)
                }
                required
              />

            </div>

            <label htmlFor="admin-password">
              Password
            </label>

            <div className="dg-input">

              <LockKeyhole size={19} />

              <input
                id="admin-password"
                type={
                  showPassword
                    ? "text"
                    : "password"
                }
                placeholder="Enter password"
                autoComplete="current-password"
                value={password}
                onChange={e =>
                  setPassword(e.target.value)
                }
                required
              />

              <button
                type="button"
                aria-label={
                  showPassword
                    ? "Hide password"
                    : "Show password"
                }
                onClick={() =>
                  setShowPassword(!showPassword)
                }
              >

                {showPassword
                  ? <EyeOff size={19} />
                  : <Eye size={19} />}

              </button>

            </div>

            <button
              className="dg-primary-btn"
              type="submit"
              disabled={submitting}
            >

              {submitting
                ? "Authenticating..."
                : "Sign In to Admin Panel"}

              <ArrowRight size={18} />

            </button>

            <a
             href="/admin/forgot-password"
             className="dg-forgot-password-link"
            >
              Forgot Password?
            </a>

          </form>

          <div className="dg-login-notice">

            <ShieldCheck size={17} />

            Authorized administrators only

          </div>

          <Link
            to="/"
            className="dg-back-link"
          >
            Back to Homepage
          </Link>

        </div>

      </div>

    </div>
  );
}
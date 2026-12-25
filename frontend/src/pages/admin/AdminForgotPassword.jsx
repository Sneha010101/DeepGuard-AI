import { useState } from "react";

import { Link } from "react-router-dom";

import {
  ShieldCheck,
  Mail,
  KeyRound,
  Lock,
  Eye,
  EyeOff,
  ArrowLeft,
  CheckCircle
} from "lucide-react";

import {
  recoverAdminPassword
} from "../../services/authService";

import {
  getErrorMessage
} from "../../services/api";

import "../../styles/Recovery.css";


export default function AdminForgotPassword() {

  const [email, setEmail] = useState("");
  const [recoveryKey, setRecoveryKey] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] =
    useState("");

  const [showPassword, setShowPassword] =
    useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);


  async function handleSubmit(event) {

    event.preventDefault();

    if (loading) return;

    setError("");

    if (password.length < 12) {

      setError(
        "Password must contain at least 12 characters."
      );

      return;
    }

    if (password !== confirmPassword) {

      setError("Passwords do not match.");

      return;
    }

    setLoading(true);

    try {

      await recoverAdminPassword(
        email.trim(),
        recoveryKey.trim(),
        password,
        confirmPassword
      );

      setRecoveryKey("");
      setPassword("");
      setConfirmPassword("");

      setSuccess(true);

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setLoading(false);
    }
  }


  return (

    <main className="dg-recovery-page">

      <div className="dg-recovery-brand">

        <ShieldCheck size={42} />

        <h1>
          DeepGuard <span>AI</span>
        </h1>

      </div>

      <p className="dg-recovery-eyebrow">
        SECURE ADMIN RECOVERY
      </p>

      <section className="dg-recovery-card">

        {success ? (

          <div className="dg-recovery-success">

            <CheckCircle size={65} />

            <h2>Password Reset Successful</h2>

            <p>
              Your password has been updated.
              Your previous sessions have been revoked.
            </p>

            <Link
              to="/admin/login"
              className="dg-recovery-submit"
            >
              Back to Sign In
            </Link>

          </div>

        ) : (

          <>

            <h2>Forgot Password</h2>

            <p className="dg-recovery-description">
              Recover access to your administrator account.
            </p>

            {error && (

              <div
                className="dg-recovery-error"
                role="alert"
              >
                {error}
              </div>

            )}

            <form
              className="dg-recovery-form"
              onSubmit={handleSubmit}
            >

              <label htmlFor="recovery-email">
                Registered Email
              </label>

              <div className="dg-recovery-input">

                <Mail size={18} />

                <input
                  id="recovery-email"
                  type="email"
                  placeholder="Enter administrator email"
                  autoComplete="username"
                  value={email}
                  maxLength={254}
                  onChange={e => setEmail(e.target.value)}
                  required
                />

              </div>


              <label htmlFor="recovery-key">
                Recovery Key
              </label>

              <div className="dg-recovery-input">

                <KeyRound size={18} />

                <input
                  id="recovery-key"
                  type="password"
                  placeholder="Enter recovery key"
                  autoComplete="off"
                  value={recoveryKey}
                  maxLength={43}
                  onChange={e =>
                    setRecoveryKey(e.target.value)
                  }
                  required
                />

              </div>


              <label htmlFor="recovery-password">
                New Password
              </label>

              <div className="dg-recovery-input">

                <Lock size={18} />

                <input
                  id="recovery-password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Minimum 12 characters"
                  autoComplete="new-password"
                  value={password}
                  minLength={12}
                  maxLength={128}
                  onChange={e =>
                    setPassword(e.target.value)
                  }
                  required
                />

                <button
                  type="button"
                  aria-label="Toggle password visibility"
                  onClick={() => setShowPassword(v => !v)}
                >

                  {showPassword
                    ? <EyeOff size={18} />
                    : <Eye size={18} />
                  }

                </button>

              </div>


              <label htmlFor="recovery-confirm">
                Confirm Password
              </label>

              <div className="dg-recovery-input">

                <Lock size={18} />

                <input
                  id="recovery-confirm"
                  type="password"
                  placeholder="Confirm new password"
                  autoComplete="new-password"
                  value={confirmPassword}
                  minLength={12}
                  maxLength={128}
                  onChange={e =>
                    setConfirmPassword(e.target.value)
                  }
                  required
                />

              </div>


              <button
                type="submit"
                className="dg-recovery-submit"
                disabled={loading}
              >

                {loading
                  ? "Resetting Password..."
                  : "Reset Password"
                }

              </button>

            </form>

            <Link
              to="/admin/login"
              className="dg-recovery-back"
            >

              <ArrowLeft size={17} />
              Back to Sign In

            </Link>

          </>

        )}

      </section>

      <p className="dg-recovery-footer">

        <Lock size={14} />

        Authorized administrators only

      </p>

    </main>
  );
}
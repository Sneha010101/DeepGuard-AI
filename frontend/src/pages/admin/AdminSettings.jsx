import { useEffect, useState } from "react";
import { ShieldCheck, User, Database } from "lucide-react";

import api, {
  getErrorMessage
} from "../../services/api";

export default function AdminSettings() {
  const [user, setUser] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        const response = await api.get("/auth/me");

        const account =
          response.data.user ??
          response.data.result?.user ??
          response.data.result;

        if (!account?.email) {
          throw new Error("Account details unavailable.");
        }

        if (active) setUser(account);
      } catch (err) {
        if (active) {
          setError(
            err.response
              ? getErrorMessage(err)
              : err.message
          );
        }
      }
    }

    load();

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="dg-dashboard">
      <div className="dg-page-heading">
        <div>
          <span className="dg-eyebrow">
            SYSTEM CONFIGURATION
          </span>
          <h1>Administrator Settings</h1>
          <p>Account details and security configuration summary.</p>
        </div>
      </div>

      {error && (
        <div className="dg-error">{error}</div>
      )}

      <section className="dg-panel">
        <h2 className="dg-final-heading">
          <User size={22} />
          Administrator Profile
        </h2>

        {!user && !error && <p>Loading account...</p>}

        {user && (
          <>
            {[
              ["Name", user.name],
              ["Email", user.email],
              ["Role", user.role],
              ["Account Status", user.status]
            ].map(([label, value]) => (
              <div className="dg-record-detail" key={label}>
                <span>{label}</span>
                <strong>{value}</strong>
              </div>
            ))}
          </>
        )}
      </section>

      <section className="dg-panel">
        <h2 className="dg-final-heading">
          <ShieldCheck size={22} />
          Security Configuration
        </h2>

        {[
          ["Password Hashing", "Argon2"],
          ["CSRF Protection", "Enabled"],
          ["Session Authentication", "Database-backed"],
          ["Session Duration", "30 minutes"],
          ["Role-based Access", "Administrator / User"],
          ["Rate Limiting", "Enabled"],
          ["Audit Logging", "Enabled"],
          ["Deployment Mode", "Local development"]
        ].map(([label, value]) => (
          <div className="dg-final-setting" key={label}>
            <span>{label}</span>
            <strong>{value}</strong>
          </div>
        ))}

        <p className="dg-record-notice">
          Configuration summary based on the current
          backend implementation, not a live security audit.
        </p>
      </section>

      <section className="dg-panel">
        <h2 className="dg-final-heading">
          <Database size={22} />
          Database Configuration
        </h2>

        <div className="dg-final-setting">
          <span>Database Engine</span>
          <strong>SQLite</strong>
        </div>

        <div className="dg-final-setting">
          <span>Database Location</span>
          <strong>instance/deepguard.db</strong>
        </div>

        <div className="dg-final-setting">
          <span>Backup Directory</span>
          <strong>backups/database</strong>
        </div>
      </section>
    </div>
  );
}
import { useEffect, useState } from "react";

import {
  Database,
  ShieldCheck,
  RefreshCw,
  Plus,
  X
} from "lucide-react";

import {
  getBackups,
  createBackup,
  verifyBackup
} from "../../services/adminService";

import { getErrorMessage } from "../../services/api";
import { formatDate } from "../../components/AdminRecords";

export default function AdminBackups() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [modal, setModal] = useState(false);
  const [password, setPassword] = useState("");
  const [verification, setVerification] = useState(null);

  async function load() {
    setLoading(true);
    setError("");

    try {
      const result = await getBackups();
      const records = result.items ?? result.backups;

      if (!Array.isArray(records)) {
        throw new Error("Unexpected backup list response.");
      }

      setItems(records);
    } catch (err) {
      setError(
        err.response ? getErrorMessage(err) : err.message
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleCreate(event) {
    event.preventDefault();

    if (busy) return;

    setBusy(true);
    setError("");
    setMessage("");

    try {
      const result = await createBackup(password);

      setPassword("");
      setModal(false);

      await load();

      setMessage(
        `Backup created: ${result.filename}`
      );
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setPassword("");
      setBusy(false);
    }
  }

  async function handleVerify(filename) {
    setBusy(true);
    setError("");
    setMessage("");
    setVerification(null);

    try {
      const result = await verifyBackup(filename);
      setVerification(result);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function closeModal() {
    if (busy) return;
    setPassword("");
    setModal(false);
  }

  return (
    <div className="dg-dashboard">
      <div className="dg-page-heading">
        <div>
          <span className="dg-eyebrow">
            DATABASE PROTECTION
          </span>
          <h1>Database Backups</h1>
          <p>Create and verify secure database snapshots.</p>
        </div>

        <div className="dg-final-toolbar">
          <button
            className="dg-secondary-btn"
            disabled={busy || loading}
            onClick={load}
          >
            <RefreshCw size={17} />
            Refresh
          </button>

          <button
            className="dg-final-primary"
            disabled={busy}
            onClick={() => {
              setError("");
              setModal(true);
            }}
          >
            <Plus size={17} />
            Create Backup
          </button>
        </div>
      </div>

      {error && !modal && (
        <div className="dg-error">{error}</div>
      )}

      {message && (
        <div className="dg-final-success">
          {message}
        </div>
      )}

      <section className="dg-panel">
        <div className="dg-record-summary">
          <Database size={25} color="#65cbbb" />
          <small>Available database backups</small>
          <h2>{items.length}</h2>
        </div>

        {loading ? (
          <p>Loading backups...</p>
        ) : (
          <div className="dg-table-wrap">
            <table className="dg-table dg-record-table">
              <thead>
                <tr>
                  <th>Backup File</th>
                  <th>Size</th>
                  <th>Created At</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {items.map(item => (
                  <tr key={item.filename}>
                    <td>{item.filename}</td>
                    <td>
                      {(item.size_bytes / 1024).toFixed(2)} KB
                    </td>
                    <td>{formatDate(item.created_at)}</td>
                    <td>
                      <button
                        className="dg-secondary-btn"
                        disabled={busy}
                        onClick={() =>
                          handleVerify(item.filename)
                        }
                      >
                        <ShieldCheck size={17} />
                        Verify
                      </button>
                    </td>
                  </tr>
                ))}

                {!items.length && (
                  <tr>
                    <td colSpan={4}>
                      No backups available.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {verification && (
        <section className="dg-panel">
          <div className="dg-final-toolbar">
            <h2>Backup Verification</h2>

            <button
              className="dg-secondary-btn"
              onClick={() => setVerification(null)}
            >
              Close
            </button>
          </div>

          <div className="dg-record-detail">
            <span>File</span>
            <strong>{verification.filename}</strong>
          </div>

          <div className="dg-record-detail">
            <span>Database Integrity</span>
            <strong style={{
              color: verification.verification?.valid
                ? "#65cbbb"
                : "#f87171"
            }}>
              {verification.verification?.valid
                ? "VALID"
                : "FAILED"}
            </strong>
          </div>

          <div className="dg-record-detail">
            <span>Foreign Key Violations</span>
            <strong>
              {verification.verification
                ?.foreign_key_violations ?? "Unknown"}
            </strong>
          </div>

          <div className="dg-record-detail">
            <span>Missing Tables</span>
            <strong>
              {verification.verification
                ?.missing_tables?.join(", ") || "None reported"}
            </strong>
          </div>

          <div className="dg-record-detail">
            <span>Current SHA-256 Checksum</span>
            <strong>{verification.sha256}</strong>
          </div>
        </section>
      )}

      <div className="dg-record-notice">
        Backups are stored locally on the backend server.
        Database recovery is available through the local
        recovery utility, not through this browser.
        A valid database integrity check does not prove
        that a backup has never been modified.
      </div>

      {modal && (
        <div className="dg-modal-overlay">
          <section
            className="dg-modal dg-record-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="backup-title"
          >
            <div className="dg-modal-header">
              <h2 id="backup-title">
                Create Database Backup
              </h2>

              <button
                disabled={busy}
                aria-label="Close"
                onClick={closeModal}
              >
                <X size={22} />
              </button>
            </div>

            <p>
              Confirm your administrator password
              to create a database snapshot.
            </p>

            {error && (
              <div className="dg-error">{error}</div>
            )}

            <form
              className="dg-final-form"
              onSubmit={handleCreate}
            >
              <label htmlFor="backup-password">
                Administrator Password
              </label>

              <input
                id="backup-password"
                className="dg-final-input"
                type="password"
                autoComplete="current-password"
                value={password}
                maxLength={128}
                required
                disabled={busy}
                onChange={e => setPassword(e.target.value)}
              />

              <button
                className="dg-final-primary"
                type="submit"
                disabled={busy}
              >
                {busy ? "Creating Backup..." : "Confirm Backup"}
              </button>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}
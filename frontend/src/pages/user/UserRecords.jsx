import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import api, { refreshCsrfToken } from "../../services/api";
import { PortalShell } from "./UserPortal";

import {
  History,
  ScanFace,
  FileText,
  Download,
  RefreshCw
} from "lucide-react";

import "../../styles/UserRecords.css";

const CONFIG = {
  detection: {
    title: "Detection History",
    endpoint: "/history/detections",
    Icon: History
  },
  verification: {
    title: "Verification History",
    endpoint: "/history/verifications",
    Icon: ScanFace
  },
  reports: {
    title: "PDF Reports",
    endpoint: "/reports",
    Icon: FileText
  }
};

const TYPE_NAMES = {
  image_deepfake: "Image Deepfake",
  image_synthetic: "AI Face",
  image_both: "Combined Image Analysis",
  video: "Video Deepfake",
  detection: "Detection",
  verification: "Verification"
};

function formatDate(value) {
  if (!value) return "-";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? "-"
    : date.toLocaleString();
}

function score(value) {
  if (value === null || value === undefined) {
    return "-";
  }

  const number = Number(value);

  return Number.isFinite(number)
    ? `${number.toFixed(2)}%`
    : "-";
}

function Status({ value }) {
  const status = String(value || "UNKNOWN").toUpperCase();

  let color = "neutral";

  if (["REAL", "VERIFIED"].includes(status)) {
    color = "green";
  }

  if (["FAKE", "REJECTED"].includes(status)) {
    color = "red";
  }

  if (["UNCERTAIN", "NO_FACE", "PENDING"].includes(status)) {
    color = "yellow";
  }

  return (
    <span className={`dh-status dh-${color}`}>
      {status}
    </span>
  );
}

function Records({ user, kind }) {
  const config = CONFIG[kind];
  const Icon = config.Icon;

  const [items, setItems] = useState([]);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [revision, setRevision] = useState(0);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    let active = true;

    async function loadRecords() {
      setLoading(true);
      setError("");
      setItems([]);

      try {
        const response = await api.get(
          config.endpoint,
          {
            params: {
              page,
              per_page: 10
            },
            signal: controller.signal
          }
        );

        const result = response.data.result;

        if (!Array.isArray(result?.items)) {
          throw new Error("Invalid records response.");
        }

        if (active) {
          setItems(result.items);
          setTotal(result.total ?? 0);
          setPages(Math.max(1, result.pages ?? 1));
        }

      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.message ||
            err.message ||
            "Unable to load records."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadRecords();

    return () => {
      active = false;
      controller.abort();
    };

  }, [config.endpoint, page, revision, user.id]);

  async function generateReport(recordId) {
    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await refreshCsrfToken();

      await api.post("/reports/generate", {
        report_type: kind,
        source_id: recordId
      });

      setSuccess(
        "PDF report created successfully. Open PDF Reports to download it."
      );

    } catch (err) {
      setError(
        err.response?.data?.message ||
        "Unable to generate report."
      );
    } finally {
      setBusy(false);
    }
  }

  async function downloadReport(record) {
    setBusy(true);
    setError("");
    setSuccess("");

    try {
      const response = await api.get(
        `/reports/${record.id}/download`,
        {
          responseType: "blob"
        }
      );

      const type =
        response.headers["content-type"] ||
        response.data.type ||
        "";

      if (!type.toLowerCase().includes("application/pdf")) {
        throw new Error("Invalid PDF response.");
      }

      const url = URL.createObjectURL(response.data);

      const anchor = document.createElement("a");

      anchor.href = url;
      anchor.download = (
        record.file_name ||
        `DeepGuard_Report_${record.id}.pdf`
      ).replace(/[\\/:*?"<>|]/g, "_");

      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();

      setTimeout(() => URL.revokeObjectURL(url), 1000);

      setSuccess("PDF download started.");

    } catch (err) {
      setError(
        err.message || "Unable to download PDF report."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <PortalShell user={user}>
      <div className="dh-container">

        <header className="dh-header">
          <div>
            <h1>
              <Icon size={28} />
              {config.title}
            </h1>
          </div>

          <button
            className="dh-button dh-outline"
            disabled={loading || busy}
            onClick={() => setRevision(n => n + 1)}
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </header>

        {error && (
          <p role="alert" className="du-error">
            {error}
          </p>
        )}

        {success && (
          <div role="status" className="du-success">
            {success}

            {kind !== "reports" && (
              <p>
                <Link to="/user/reports">
                  Open PDF Reports
                </Link>
              </p>
            )}
          </div>
        )}

        <section className="dh-panel">

          <div className="dh-panel-heading">
            <h2>{config.title}</h2>
            <span>{total} records</span>
          </div>

          {loading ? (
            <div className="dh-empty">
              Loading records...
            </div>
          ) : error && items.length === 0 ? (
            <div className="dh-empty">
              Records unavailable. Click Refresh to retry.
            </div>
          ) : items.length === 0 ? (
            <div className="dh-empty">
              <Icon size={40} />
              <p>No records available.</p>
            </div>
          ) : (

            <div className="dh-table-wrapper">
              <table className="dh-table">
                <thead>

                  {kind === "detection" && (
                    <tr>
                      <th>ID</th>
                      <th>File</th>
                      <th>Detection type</th>
                      <th>Prediction</th>
                      <th>Model score</th>
                      <th>Date</th>
                      <th>Action</th>
                    </tr>
                  )}

                  {kind === "verification" && (
                    <tr>
                      <th>ID</th>
                      <th>Status</th>
                      <th>Gestures</th>
                      <th>Live score</th>
                      <th>Date</th>
                      <th>Action</th>
                    </tr>
                  )}

                  {kind === "reports" && (
                    <tr>
                      <th>Report number</th>
                      <th>Type</th>
                      <th>Source ID</th>
                      <th>Date</th>
                      <th>Action</th>
                    </tr>
                  )}

                </thead>

                <tbody>
                  {items.map(record => (
                    <tr key={record.id}>

                      {kind === "detection" && (
                        <>
                          <td>#{record.id}</td>
                          <td>{record.file_name || "-"}</td>

                          <td>
                            {TYPE_NAMES[record.detection_type] ||
                              record.detection_type}
                          </td>

                          <td>
                            <Status value={record.prediction} />
                          </td>

                          <td>{score(record.confidence)}</td>
                          <td>{formatDate(record.created_at)}</td>

                          <td>
                            <button
                              className="dh-button"
                              disabled={busy}
                              onClick={() =>
                                generateReport(record.id)
                              }
                            >
                              <FileText size={15} />
                              Generate PDF
                            </button>
                          </td>
                        </>
                      )}

                      {kind === "verification" && (
                        <>
                          <td>#{record.id}</td>

                          <td>
                            <Status value={record.status} />
                          </td>

                          <td>
                            {record.gestures_completed ?? 0}/
                            {record.total_gestures ?? "-"}
                          </td>

                          <td>{score(record.live_score)}</td>
                          <td>{formatDate(record.created_at)}</td>

                          <td>
                            <button
                              className="dh-button"
                              disabled={busy}
                              onClick={() =>
                                generateReport(record.id)
                              }
                            >
                              <FileText size={15} />
                              Generate PDF
                            </button>
                          </td>
                        </>
                      )}

                      {kind === "reports" && (
                        <>
                          <td>{record.report_number}</td>

                          <td>
                            {TYPE_NAMES[record.report_type] ||
                              record.report_type}
                          </td>

                          <td>
                            #{record.detection_id ??
                              record.verification_id ??
                              "-"}
                          </td>

                          <td>{formatDate(record.created_at)}</td>

                          <td>
                            <button
                              className="dh-button"
                              disabled={busy}
                              onClick={() =>
                                downloadReport(record)
                              }
                            >
                              <Download size={15} />
                              Download PDF
                            </button>
                          </td>
                        </>
                      )}

                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <footer className="dh-pagination">

            <button
              className="dh-button dh-outline"
              disabled={page <= 1 || loading || busy}
              onClick={() => setPage(n => n - 1)}
            >
              Previous
            </button>

            <span>Page {page} of {pages}</span>

            <button
              className="dh-button dh-outline"
              disabled={page >= pages || loading || busy}
              onClick={() => setPage(n => n + 1)}
            >
              Next
            </button>

          </footer>
        </section>

      </div>
    </PortalShell>
  );
}

export default function UserRecords({ kind = "detection" }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <main className="du-auth">
        Checking session...
      </main>
    );
  }

  if (user?.role !== "user" || user.status !== "active") {
    return <Navigate to="/login" replace />;
  }

  if (user.must_change_password) {
    return <Navigate to="/user/change-password" replace />;
  }

  return (
    <Records
      key={`${user.id}-${kind}`}
      user={user}
      kind={kind}
    />
  );
}
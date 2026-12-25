import { useEffect, useState } from "react";
import {
  RefreshCw,
  Search,
  Eye,
  Download,
  X
} from "lucide-react";

import { getErrorMessage } from "../services/api";

export function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? "Unavailable"
    : date.toLocaleString();
}

export function formatScore(value) {
  if (value === null || value === undefined) {
    return "—";
  }

  const number = Number(value);

  return Number.isFinite(number)
    ? `${number.toFixed(2)}%`
    : "—";
}

export function StatusBadge({ value }) {
  const status = String(value || "UNKNOWN");

  return (
    <span
      className={`dg-record-badge dg-record-${status.toLowerCase()}`}
    >
      {status.replaceAll("_", " ")}
    </span>
  );
}

function DetailValue({ value }) {
  if (value === null || value === undefined) {
    return <span>—</span>;
  }

  if (Array.isArray(value)) {
    return (
      <div className="dg-nested-details">
        {value.length === 0
          ? "No entries"
          : value.map((item, index) => (
              <DetailValue
                key={index}
                value={item}
              />
            ))}
      </div>
    );
  }

  if (typeof value === "object") {
    return (
      <div className="dg-nested-details">
        {Object.entries(value).map(([key, item]) => (
          <div className="dg-record-detail" key={key}>
            <span>{key.replaceAll("_", " ")}</span>
            <DetailValue value={item} />
          </div>
        ))}
      </div>
    );
  }

  return <strong>{String(value)}</strong>;
}

export default function AdminRecords({
  title,
  description,
  eyebrow,
  columns,
  loadRecords,
  loadDetail,
  downloadRecord,
  showUserFilter = true
}) {
  const [records, setRecords] = useState([]);
  const [userInput, setUserInput] = useState("");
  const [userId, setUserId] = useState("");
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [refresh, setRefresh] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;

    async function fetchRecords() {
      setLoading(true);
      setError("");

      try {
        const result = await loadRecords({
          page,
          per_page: 20,
          user_id: userId || undefined
        });

        const items =
          result.items ??
          result.records ??
          result.detections ??
          result.verifications ??
          result.reports;

        if (!Array.isArray(items)) {
          throw new Error(
            "Unexpected record list response."
          );
        }

        if (active) {
          setRecords(items);
          setTotal(result.total ?? items.length);
          setPages(Math.max(1, result.pages || 1));
        }
      } catch (err) {
        if (active) {
          setRecords([]);
          setError(
            err.response
              ? getErrorMessage(err)
              : err.message
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    fetchRecords();

    return () => {
      active = false;
    };
  }, [page, userId, refresh, loadRecords]);

  async function viewRecord(record) {
    setBusy(true);
    setError("");

    try {
      const detail = loadDetail
        ? await loadDetail(record.id)
        : record;

      setSelected(detail);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function download(id) {
    setBusy(true);
    setError("");

    try {
      await downloadRecord(id);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function filterRecords(event) {
    event.preventDefault();

    const value = userInput.trim();

    if (value && !/^[1-9]\d{0,8}$/.test(value)) {
      setError("Enter a valid positive user ID.");
      return;
    }

    setError("");
    setPage(1);
    setUserId(value);
  }

  return (
    <div className="dg-dashboard">
      <div className="dg-page-heading">
        <div>
          <span className="dg-eyebrow">
            {eyebrow}
          </span>

          <h1>{title}</h1>
          <p>{description}</p>
        </div>

        <button
          className="dg-secondary-btn"
          disabled={loading || busy}
          onClick={() => setRefresh(v => v + 1)}
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="dg-error" role="alert">
          {error}
        </div>
      )}

      <section className="dg-panel">
        <div className="dg-record-summary">
          <small>Total matching records</small>
          <h2>{total}</h2>
        </div>

        {showUserFilter && (
        <div className="dg-table-toolbar">
          <form
            className="dg-search-form"
            onSubmit={filterRecords}
          >
            <div className="dg-input">
              <Search size={17} />

              <input
                placeholder="Filter by User ID..."
                aria-label="User ID"
                inputMode="numeric"
                value={userInput}
                onChange={e =>
                  setUserInput(e.target.value)
                }
              />
            </div>

            <button
              type="submit"
              className="dg-secondary-btn"
            >
              Filter
            </button>

            <button
              type="button"
              className="dg-secondary-btn"
              onClick={() => {
                setUserInput("");
                setUserId("");
                setPage(1);
                setError("");
              }}
            >
              Clear
            </button>
          </form>
        </div>
        )}

        {loading ? (
          <div className="dg-loading">
            <div className="dg-spinner" />
            Loading records...
          </div>
        ) : (
          <div className="dg-table-wrap">
            <table className="dg-table dg-record-table">
              <thead>
                <tr>
                  {columns.map(column => (
                    <th key={column.label}>
                      {column.label}
                    </th>
                  ))}

                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {records.map(record => (
                  <tr key={record.id}>
                    {columns.map(column => (
                      <td key={column.label}>
                        {column.render(record)}
                      </td>
                    ))}

                    <td>
                      <div className="dg-actions">
                        <button
                          title="View details"
                          aria-label="View details"
                          disabled={busy}
                          onClick={() =>
                            viewRecord(record)
                          }
                        >
                          <Eye size={17} />
                        </button>

                        {downloadRecord && (
                          <button
                            title="Download PDF"
                            aria-label="Download PDF"
                            disabled={busy}
                            onClick={() =>
                              download(record.id)
                            }
                          >
                            <Download size={17} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}

                {!records.length && (
                  <tr>
                    <td colSpan={columns.length + 1}>
                      {error
                        ? "Unable to load records."
                        : "No matching records found."}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}

        <div className="dg-pagination">
          <button
            className="dg-secondary-btn"
            disabled={page <= 1 || loading}
            onClick={() => setPage(p => p - 1)}
          >
            Previous
          </button>

          <span>Page {page} of {pages}</span>

          <button
            className="dg-secondary-btn"
            disabled={page >= pages || loading}
            onClick={() => setPage(p => p + 1)}
          >
            Next
          </button>
        </div>
      </section>

      {selected && (
        <div className="dg-modal-overlay">
          <section
            className="dg-modal dg-record-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="record-title"
          >
            <div className="dg-modal-header">
              <h2 id="record-title">
                Record Details
              </h2>

              <button
                aria-label="Close details"
                onClick={() => setSelected(null)}
              >
                <X size={23} />
              </button>
            </div>

            <DetailValue value={selected} />

            <button
              className="dg-secondary-btn"
              onClick={() => setSelected(null)}
            >
              Close
            </button>
          </section>
        </div>
      )}
    </div>
  );
}
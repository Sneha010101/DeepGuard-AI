import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  LineChart,
  Line,
  Legend
} from "recharts";

import { getAnalytics } from "../../services/adminService";
import { getErrorMessage } from "../../services/api";

function ChartPanel({ title, values }) {
  const data = Object.entries(values || {}).map(
    ([name, count]) => ({ name, count })
  );

  return (
    <section className="dg-panel">
      <h2>{title}</h2>

      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={data}>
          <CartesianGrid
            stroke="#263a46"
            strokeDasharray="3 3"
          />
          <XAxis
            dataKey="name"
            stroke="#94a9ba"
            fontSize={11}
          />
          <YAxis
            stroke="#94a9ba"
            allowDecimals={false}
          />
          <Tooltip
            contentStyle={{
              background: "#15232e",
              border: "1px solid #304653"
            }}
          />
          <Bar
            dataKey="count"
            fill="#65cbbb"
            radius={[5, 5, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </section>
  );
}

export default function AdminAnalytics() {
  const [data, setData] = useState(null);
  const [days, setDays] = useState(7);
  const [refresh, setRefresh] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function load() {
      setError("");
      setData(null);

      try {
        const [
          overview,
          detections,
          verifications,
          reports,
          security,
          trends
        ] = await Promise.all([
          getAnalytics("overview"),
          getAnalytics("detections"),
          getAnalytics("verifications"),
          getAnalytics("reports"),
          getAnalytics("security"),
          getAnalytics("trends", { days })
        ]);

        if (active) {
          setData({
            overview,
            detections,
            verifications,
            reports,
            security,
            trends
          });
        }
      } catch (err) {
        if (active) setError(getErrorMessage(err));
      }
    }

    load();

    return () => {
      active = false;
    };
  }, [days, refresh]);

  return (
    <div className="dg-dashboard">
      <div className="dg-page-heading">
        <div>
          <span className="dg-eyebrow">
            PLATFORM INTELLIGENCE
          </span>
          <h1>Advanced Analytics</h1>
          <p>Monitor platform usage and security trends.</p>
        </div>

        <button
          className="dg-secondary-btn"
          onClick={() => setRefresh(v => v + 1)}
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="dg-error">{error}</div>
      )}

      {!data && !error && (
        <div className="dg-panel">
          Loading analytics...
        </div>
      )}

      {data && (
        <>
          <div className="dg-final-grid">
            {[
              ["Total Detections", data.detections.total],
              ["Total Verifications", data.verifications.total],
              ["Total Reports", data.reports.total],
              ["Security Events", data.security.total_login_events]
            ].map(([label, value]) => (
              <section className="dg-panel" key={label}>
                <div className="dg-record-summary">
                  <small>{label}</small>
                  <h2>{value ?? "—"}</h2>
                </div>
              </section>
            ))}
          </div>

          <div className="dg-final-charts">
            <ChartPanel
              title="Detection Categories"
              values={data.detections.by_type}
            />

            <ChartPanel
              title="Detection Predictions"
              values={data.detections.by_prediction}
            />

            <ChartPanel
              title="Deepfake Model Results"
              values={
                data.detections
                  .individual_model_predictions?.deepfake
              }
            />

            <ChartPanel
              title="Synthetic Face Model Results"
              values={
                data.detections
                  .individual_model_predictions?.synthetic
              }
            />

            <ChartPanel
              title="Verification Results"
              values={data.verifications.by_status}
            />

            <ChartPanel
              title="Report Categories"
              values={data.reports.by_type}
            />

            <ChartPanel
              title="Login Event Status"
              values={data.security.login_event_status}
            />

            <ChartPanel
              title="Administrator Audit Actions"
              values={data.security.audit_actions}
            />
          </div>

          <section className="dg-panel">
            <div className="dg-final-toolbar">
              <h2>Platform Activity Trends</h2>

              <select
                className="dg-final-input"
                value={days}
                onChange={e =>
                  setDays(Number(e.target.value))
                }
              >
                <option value={7}>Last 7 days</option>
                <option value={30}>Last 30 days</option>
                <option value={90}>Last 90 days</option>
              </select>
            </div>

            <ResponsiveContainer width="100%" height={320}>
              <LineChart data={data.trends.items || []}>
                <CartesianGrid
                  stroke="#263a46"
                  strokeDasharray="3 3"
                />
                <XAxis
                  dataKey="date"
                  stroke="#94a9ba"
                  fontSize={11}
                />
                <YAxis
                  stroke="#94a9ba"
                  allowDecimals={false}
                />
                <Tooltip
                  contentStyle={{
                    background: "#15232e",
                    border: "1px solid #304653"
                  }}
                />
                <Legend />

                <Line
                  dataKey="users"
                  stroke="#65cbbb"
                  strokeWidth={2}
                />
                <Line
                  dataKey="detections"
                  stroke="#60a5fa"
                  strokeWidth={2}
                />
                <Line
                  dataKey="verifications"
                  stroke="#a78bfa"
                  strokeWidth={2}
                />
                <Line
                  dataKey="reports"
                  stroke="#fbbf24"
                  strokeWidth={2}
                />
              </LineChart>
            </ResponsiveContainer>
          </section>

          <div className="dg-record-notice">
            These charts represent recorded platform activity,
            not measured AI model accuracy.
          </div>
        </>
      )}
    </div>
  );
}
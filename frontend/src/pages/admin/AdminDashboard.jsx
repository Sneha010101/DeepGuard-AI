import {
  useEffect,
  useState
} from "react";

import {
  Users,
  ScanFace,
  Camera,
  FileText,
  RefreshCw,
  UserCheck,
  UserX,
  ShieldCheck
} from "lucide-react";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from "recharts";

import {
  getDashboard,
  getAnalytics
} from "../../services/adminService";

import {
  getErrorMessage
} from "../../services/api";

import {
  useAuth
} from "../../context/AuthContext";

function StatCard({
  title,
  value,
  icon: Icon,
  color
}) {

  return (

    <div className="dg-stat-card">

      <div className="dg-stat-top">

        <span>{title}</span>

        <div
          className="dg-stat-icon"
          style={{ color }}
        >

          <Icon size={23} />

        </div>

      </div>

      <strong>{value ?? "—"}</strong>

      <small>Database records</small>

    </div>
  );
}

export default function AdminDashboard() {

  const { user } = useAuth();

  const [data, setData] = useState(null);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] = useState("");

  const [refresh, setRefresh] = useState(0);

  useEffect(() => {

    let active = true;

    async function loadDashboard() {

      setLoading(true);

      setError("");

      try {

        const [
          overview,
          detections,
          trends
        ] = await Promise.all([

          getDashboard(),

          getAnalytics("detections"),

          getAnalytics(
            "trends",
            { days: 7 }
          )

        ]);

        if (active) {

          setData({
            overview,
            detections,
            trends
          });
        }

      } catch (err) {

        if (active) {

          setError(
            getErrorMessage(err)
          );
        }

      } finally {

        if (active) {
          setLoading(false);
        }
      }
    }

    loadDashboard();

    return () => {
      active = false;
    };

  }, [refresh]);

  if (loading) {

    return (

      <div className="dg-loading">

        <div className="dg-spinner" />

        Loading dashboard...

      </div>
    );
  }

  if (error) {

    return (

      <div className="dg-panel">

        <div className="dg-error">
          {error}
        </div>

        <button
          className="dg-secondary-btn"
          onClick={() =>
            setRefresh(n => n + 1)
          }
        >
          Retry
        </button>

      </div>
    );
  }

  if (!data) {
    return null;
  }

  const {
    overview,
    detections,
    trends
  } = data;

  const users = overview.users || {};

  const labels = {

    image_deepfake: "Deepfake",

    image_synthetic: "Synthetic",

    image_both: "Dual Model",

    video: "Video"

  };

  const chartData = Object.entries(
    detections.by_type || {}
  ).map(([key, value]) => ({

    name: labels[key] || key,

    count: value

  }));

  const trendData = (
    trends.items || []
  ).map(item => ({

    ...item,

    date: item.date?.slice(5)

  }));

  return (

    <div className="dg-dashboard">

      <div className="dg-page-heading">

        <div>

          <span className="dg-eyebrow">
            SYSTEM OVERVIEW
          </span>

          <h1>
            Welcome, {user?.name?.split(" ")[0]}
          </h1>

          <p>
            Monitor and manage your
            DeepGuard AI platform.
          </p>

        </div>

        <button
          className="dg-secondary-btn"
          onClick={() =>
            setRefresh(n => n + 1)
          }
        >

          <RefreshCw size={17} />

          Refresh

        </button>

      </div>

      <div className="dg-stat-grid">

        <StatCard
          title="Total Users"
          value={users.total}
          icon={Users}
          color="#65cbbb"
        />

        <StatCard
          title="AI Detections"
          value={overview.total_detections}
          icon={ScanFace}
          color="#60a5fa"
        />

        <StatCard
          title="Live Verifications"
          value={overview.total_verifications}
          icon={Camera}
          color="#a78bfa"
        />

        <StatCard
          title="PDF Reports"
          value={overview.total_reports}
          icon={FileText}
          color="#fbbf24"
        />

      </div>

      <div className="dg-chart-grid">

        <section className="dg-panel">

          <h2>Detection Analytics</h2>

          <p>Analysis records by detection type</p>

          <div className="dg-chart">

            <ResponsiveContainer
              width="100%"
              height="100%"
            >

              <BarChart data={chartData}>

                <CartesianGrid
                  stroke="#243644"
                  strokeDasharray="3 3"
                  vertical={false}
                />

                <XAxis
                  dataKey="name"
                  stroke="#94a3b8"
                  fontSize={11}
                />

                <YAxis
                  allowDecimals={false}
                  stroke="#94a3b8"
                />

                <Tooltip
                  contentStyle={{
                    background: "#102330",
                    border: "1px solid #304653",
                    color: "#ffffff"
                  }}
                  cursor={{
                    fill: "#ffffff08"
                  }}
                />

                <Bar
                  dataKey="count"
                  name="Detections"
                  fill="#65cbbb"
                  radius={[6, 6, 0, 0]}
                />

              </BarChart>

            </ResponsiveContainer>

          </div>

        </section>

        <section className="dg-panel">

          <h2>User Account Status</h2>

          <p>Current registered user accounts</p>

          <div className="dg-status-list">

            <div>

              <UserCheck color="#65cbbb" />

              <span>Active Users</span>

              <strong>{users.active ?? "—"}</strong>

            </div>

            <div>

              <UserX color="#f87171" />

              <span>Blocked Users</span>

              <strong>{users.blocked ?? "—"}</strong>

            </div>

            <div>

              <Users color="#fbbf24" />

              <span>Deactivated Users</span>

              <strong>
                {users.deactivated ?? "—"}
              </strong>

            </div>

            <div>

              <ShieldCheck color="#60a5fa" />

              <span>Administrators</span>

              <strong>
                {overview.administrators ?? "—"}
              </strong>

            </div>

          </div>

        </section>

      </div>

      <section className="dg-panel">

        <h2>Activity Trends</h2>

        <p>Detection and verification records — last 7 days</p>

        <div className="dg-chart">

          <ResponsiveContainer
            width="100%"
            height="100%"
          >

            <BarChart data={trendData}>

              <CartesianGrid
                stroke="#243644"
                strokeDasharray="3 3"
                vertical={false}
              />

              <XAxis
                dataKey="date"
                stroke="#94a3b8"
              />

              <YAxis
                allowDecimals={false}
                stroke="#94a3b8"
              />

              <Tooltip
                contentStyle={{
                  background: "#102330",
                  border: "1px solid #304653",
                  color: "#ffffff"
                }}
              />

              <Bar
                dataKey="detections"
                name="Detections"
                fill="#65cbbb"
                radius={[4, 4, 0, 0]}
              />

              <Bar
                dataKey="verifications"
                name="Verifications"
                fill="#60a5fa"
                radius={[4, 4, 0, 0]}
              />

            </BarChart>

          </ResponsiveContainer>

        </div>

      </section>

      <div className="dg-dashboard-footer">

        <ShieldCheck size={17} />

        Data retrieved from DeepGuard AI backend.

      </div>

    </div>
  );
}
import AdminRecords, {
  formatDate,
  formatScore,
  StatusBadge
} from "../../components/AdminRecords";

import {
  getVerifications,
  getVerification
} from "../../services/adminService";

const columns = [
  {
    label: "ID",
    render: r => `#${r.id}`
  },
  {
    label: "User ID",
    render: r => `#${r.user_id}`
  },
  {
    label: "Status",
    render: r => (
      <StatusBadge value={r.status} />
    )
  },
  {
    label: "Gestures",
    render: r =>
      `${r.gestures_completed ?? 0}/${r.total_gestures ?? 7}`
  },
  {
    label: "Photo Check",
    render: r => (
      <StatusBadge value={r.photo_status} />
    )
  },
  {
    label: "Video Check",
    render: r => (
      <StatusBadge value={r.video_status} />
    )
  },
  {
    label: "Live Score",
    render: r => formatScore(r.live_score)
  },
  {
    label: "Spoof Score",
    render: r => formatScore(r.spoof_score)
  },
  {
    label: "Date",
    render: r => formatDate(r.created_at)
  }
];

export default function AdminVerifications() {
  return (
    <>
      <AdminRecords
        title="Live Verifications"
        eyebrow="LIVENESS SECURITY"
        description="Monitor gesture challenges and anti-spoofing verification results."
        columns={columns}
        loadRecords={getVerifications}
        loadDetail={getVerification}
      />

      <div className="dg-record-notice">
        Successful liveness verification does not
        guarantee identity or physical presence.
      </div>
    </>
  );
}
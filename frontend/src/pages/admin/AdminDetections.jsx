import AdminRecords, {
  formatDate,
  formatScore,
  StatusBadge
} from "../../components/AdminRecords";

import {
  getDetections,
  getDetection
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
    label: "Detection Type",
    render: r =>
      String(r.detection_type || "")
        .replaceAll("_", " ")
        .toUpperCase()
  },
  {
    label: "File Name",
    render: r => r.file_name || "—"
  },
  {
    label: "Prediction",
    render: r => (
      <StatusBadge value={r.prediction} />
    )
  },
  {
    label: "Confidence",
    render: r =>
      r.prediction === "MULTI_MODEL"
        ? "Individual scores"
        : formatScore(r.confidence)
  },
  {
    label: "Analysis Date",
    render: r => formatDate(r.created_at)
  }
];

export default function AdminDetections() {
  return (
    <>
      <AdminRecords
        title="AI Detections"
        eyebrow="AI ANALYSIS MANAGEMENT"
        description="Monitor image, video and synthetic face analysis records."
        columns={columns}
        loadRecords={getDetections}
        loadDetail={getDetection}
      />

      <div className="dg-record-notice">
        AI predictions and confidence scores are
        experimental estimates, not definitive proof
        of media authenticity.
      </div>
    </>
  );
}
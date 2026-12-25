import AdminRecords, {
  formatDate,
  StatusBadge
} from "../../components/AdminRecords";

import {
  getReports,
  downloadReport
} from "../../services/adminService";

const columns = [
  {
    label: "ID",
    render: r => `#${r.id}`
  },
  {
    label: "Report Number",
    render: r => r.report_number
  },
  {
    label: "User ID",
    render: r => `#${r.user_id}`
  },
  {
    label: "Report Type",
    render: r => (
      <StatusBadge value={r.report_type} />
    )
  },
  {
    label: "Source Record",
    render: r =>
      r.detection_id
        ? `Detection #${r.detection_id}`
        : `Verification #${r.verification_id}`
  },
  {
    label: "Created At",
    render: r => formatDate(r.created_at)
  }
];

export default function AdminReports() {
  return (
    <AdminRecords
      title="PDF Reports"
      eyebrow="REPORT MANAGEMENT"
      description="View and download generated digital authenticity reports."
      columns={columns}
      loadRecords={getReports}
      downloadRecord={downloadReport}
    />
  );
}
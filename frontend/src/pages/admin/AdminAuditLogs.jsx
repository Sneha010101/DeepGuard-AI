import AdminRecords, {
  formatDate
} from "../../components/AdminRecords";

import {
  getAuditLogs
} from "../../services/adminService";

async function loadAuditLogs(params) {
  const result = await getAuditLogs({
    page: params.page,
    per_page: params.per_page
  });

  const items =
    result.items ??
    result.logs ??
    result.audit_logs;

  if (!Array.isArray(items)) {
    throw new Error("Unexpected audit log response.");
  }

  return { ...result, items };
}

const columns = [
  {
    label: "ID",
    render: r => `#${r.id}`
  },
  {
    label: "Administrator",
    render: r => r.actor_id ?? "System"
  },
  {
    label: "Action",
    render: r => (
      <span className="dg-record-badge">
        {r.action}
      </span>
    )
  },
  {
    label: "Target User",
    render: r => r.target_user_id ?? "—"
  },
  {
    label: "Entity",
    render: r => r.entity_type || "—"
  },
  {
    label: "IP Address",
    render: r => r.ip_address || "—"
  },
  {
    label: "Date",
    render: r => formatDate(r.created_at)
  }
];

export default function AdminAuditLogs() {
  return (
    <AdminRecords
      title="Audit Logs"
      eyebrow="ADMINISTRATOR ACCOUNTABILITY"
      description="Review recorded administrative actions and database changes."
      columns={columns}
      loadRecords={loadAuditLogs}
      showUserFilter={false}
    />
  );
}
import AdminRecords, {
  formatDate,
  StatusBadge
} from "../../components/AdminRecords";

import {
  getLoginActivity
} from "../../services/adminService";

async function loadActivity(params) {
  const result = await getLoginActivity({
    page: params.page,
    per_page: params.per_page
  });

  const items =
    result.items ??
    result.activities ??
    result.login_activity ??
    result.logs;

  if (!Array.isArray(items)) {
    throw new Error("Unexpected login activity response.");
  }

  return { ...result, items };
}

const columns = [
  {
    label: "ID",
    render: r => `#${r.id}`
  },
  {
    label: "User ID",
    render: r => r.user_id ?? "Unknown"
  },
  {
    label: "Event",
    render: r => r.event_type
  },
  {
    label: "Status",
    render: r => <StatusBadge value={r.status} />
  },
  {
    label: "IP Address",
    render: r => r.ip_address || "—"
  },
  {
    label: "Date & Time",
    render: r => formatDate(r.created_at)
  }
];

export default function AdminLoginActivity() {
  return (
    <AdminRecords
      title="Login Activity"
      eyebrow="SECURITY MONITORING"
      description="Monitor authentication events and account activity."
      columns={columns}
      loadRecords={loadActivity}
      showUserFilter={false}
    />
  );
}
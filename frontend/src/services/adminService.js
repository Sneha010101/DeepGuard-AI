import api from "./api";


// =====================================
// DASHBOARD
// =====================================

export async function getDashboard() {

  const response = await api.get(
    "/admin/analytics/overview"
  );

  return response.data.result;
}


// =====================================
// ANALYTICS
// =====================================

export async function getAnalytics(
  category,
  params = {}
) {

  const response = await api.get(
    `/admin/analytics/${category}`,
    { params }
  );

  return response.data.result;
}


// =====================================
// USER MANAGEMENT
// =====================================

export async function getUsers(params = {}) {

  const response = await api.get(
    "/admin/users",
    { params }
  );

  return response.data.result;
}


export async function getUser(userId) {

  const response = await api.get(
    `/admin/users/${userId}`
  );

  return response.data.result;
}


export async function updateUser(
  userId,
  data
) {

  const response = await api.patch(
    `/admin/users/${userId}`,
    data
  );

  return response.data.result;
}


export async function updateUserStatus(
  userId,
  status
) {

  const response = await api.patch(
    `/admin/users/${userId}/status`,
    { status }
  );

  return response.data.result;
}


export async function resetUserPassword(
  userId,
  adminPassword
) {

  const response = await api.post(
    `/admin/users/${userId}/reset-password`,
    {
      admin_password: adminPassword
    }
  );

  return response.data.result;
}


// =====================================
// DETECTION HISTORY
// =====================================

export async function getDetections(
  params = {}
) {

  const response = await api.get(
    "/admin/history/detections",
    { params }
  );

  return response.data.result;
}


export async function getDetection(id) {

  const response = await api.get(
    `/admin/history/detections/${id}`
  );

  return response.data.result;
}


// =====================================
// VERIFICATION HISTORY
// =====================================

export async function getVerifications(
  params = {}
) {

  const response = await api.get(
    "/admin/history/verifications",
    { params }
  );

  return response.data.result;
}


export async function getVerification(id) {

  const response = await api.get(
    `/admin/history/verifications/${id}`
  );

  return response.data.result;
}


// =====================================
// REPORT MANAGEMENT
// =====================================

export async function getReports(
  params = {}
) {

  const response = await api.get(
    "/admin/reports",
    { params }
  );

  return response.data.result;
}


export async function downloadReport(id) {

  const response = await api.get(
    `/admin/reports/${id}/download`,
    {
      responseType: "blob"
    }
  );

  const url = URL.createObjectURL(
    response.data
  );

  const link = document.createElement("a");

  link.href = url;

  link.download = `DeepGuard_Report_${id}.pdf`;

  document.body.appendChild(link);

  link.click();

  link.remove();

  setTimeout(() => {
    URL.revokeObjectURL(url);
  }, 1000);
}


// =====================================
// SECURITY ACTIVITY
// =====================================

export async function getLoginActivity(
  params = {}
) {

  const response = await api.get(
    "/admin/login-activity",
    { params }
  );

  return response.data.result;
}


export async function getAuditLogs(
  params = {}
) {

  const response = await api.get(
    "/admin/audit-logs",
    { params }
  );

  return response.data.result;
}


// =====================================
// DATABASE BACKUPS
// =====================================

export async function getBackups() {

  const response = await api.get(
    "/admin/backups"
  );

  return response.data.result;
}


export async function createBackup(
  adminPassword
) {

  const response = await api.post(
    "/admin/backups/create",
    {
      admin_password: adminPassword
    },
    {
      timeout: 60000
    }
  );

  return response.data.result;
}


export async function verifyBackup(filename) {

  const response = await api.get(
    `/admin/backups/${encodeURIComponent(filename)}/verify`
  );

  return response.data.result;
}
import api, {
  refreshCsrfToken,
  clearCsrfToken
} from "./api";


export async function loginAccount(email, password) {

  await refreshCsrfToken();

  const response = await api.post(
    "/auth/login",
    { email, password }
  );

  clearCsrfToken();

  await refreshCsrfToken();

  return response.data;
}


export async function getCurrentUser() {

  const response = await api.get("/auth/me");

  return response.data;
}


export async function logoutAccount() {

  const response = await api.post("/auth/logout");

  clearCsrfToken();

  return response.data;
}


export async function changePassword(
  oldPassword,
  newPassword,
  confirmPassword
) {

  const response = await api.post(
    "/auth/change-password",
    {
      old_password: oldPassword,
      new_password: newPassword,
      confirm_password: confirmPassword
    }
  );

  clearCsrfToken();

  return response.data;
}


export async function recoverAdminPassword(
  email,
  recoveryKey,
  newPassword,
  confirmPassword
) {

  await refreshCsrfToken();

  const response = await api.post(
    "/auth/admin-recovery",
    {
      email,
      recovery_key: recoveryKey,
      new_password: newPassword,
      confirm_password: confirmPassword
    }
  );

  clearCsrfToken();

  return response.data;
}
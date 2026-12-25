import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  withCredentials: true,
  timeout: 30000
});

let csrfToken = null;

export async function refreshCsrfToken() {

  const response = await api.get("/auth/csrf");

  csrfToken = response.data.csrf_token;

  if (!csrfToken) {
    throw new Error("CSRF token unavailable");
  }

  return csrfToken;
}

export function clearCsrfToken() {
  csrfToken = null;
}

api.interceptors.request.use(

  async config => {

    const method = (
      config.method || "get"
    ).toUpperCase();

    const protectedMethods = [
      "POST",
      "PUT",
      "PATCH",
      "DELETE"
    ];

    if (protectedMethods.includes(method)) {

      if (!csrfToken) {
        await refreshCsrfToken();
      }

      config.headers["X-CSRFToken"] = csrfToken;
    }

    return config;
  },

  error => Promise.reject(error)
);

export function getErrorMessage(error) {

  if (error.response) {

    return (
      error.response.data?.message ||
      `Request failed (${error.response.status})`
    );
  }

  if (error.code === "ECONNABORTED") {

    return "Request timed out. Please try again.";
  }

  return "Unable to connect to DeepGuard AI server.";
}

export default api;
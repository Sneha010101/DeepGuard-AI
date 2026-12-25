import {
  createContext,
  useContext,
  useEffect,
  useState
} from "react";

import {
  loginAccount,
  logoutAccount,
  getCurrentUser
} from "../services/authService";

import api, {
  clearCsrfToken
} from "../services/api";

const AuthContext = createContext(null);

function extractUser(data) {
  return (
    data?.user ||
    data?.result?.user ||
    data?.result ||
    data
  );
}

export function AuthProvider({ children }) {

  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {

    let active = true;

    const interceptor =
      api.interceptors.response.use(

        response => response,

        error => {

          if (
            error.response?.status === 401
          ) {
            clearCsrfToken();
            setUser(null);
          }

          return Promise.reject(error);
        }
      );

    async function restoreSession() {

      try {

        const data = await getCurrentUser();

        const account = extractUser(data);

        if (active) {

          setUser(
            account?.id ? account : null
          );
        }

      } catch {

        if (active) {
          setUser(null);
        }

      } finally {

        if (active) {
          setLoading(false);
        }
      }
    }

    restoreSession();

    return () => {

      active = false;

      api.interceptors.response.eject(
        interceptor
      );
    };

  }, []);

  async function login(email, password, expectedRole = "admin") {

    await loginAccount(email, password);

    const data = await getCurrentUser();

    const account = extractUser(data);

    if (!account?.id) {
      throw new Error(
        "Account information unavailable"
      );
    }

    if (
      account.role !== expectedRole ||
      account.status !== "active"
    ) {

      await logoutAccount();

      setUser(null);

      throw new Error(
        expectedRole === "admin" ? "Administrator access required." : "Normal user access required."
      );
    }

    setUser(account);

    return account;
  }

  async function logout() {

    await logoutAccount();

    setUser(null);
  }

  return (

    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        logout
      }}
    >

      {children}

    </AuthContext.Provider>
  );
}

export function useAuth() {

  const context = useContext(AuthContext);

  if (!context) {

    throw new Error(
      "AuthProvider is required"
    );
  }

  return context;
}
import { UserVerificationPage, UserVerificationGate } from "./pages/user/UserVerification";
import { UserForgotPasswordPage } from "./pages/user/UserRecovery";
import { UserAuthPage, UserDashboardPage, UserChangePasswordPage } from "./pages/user/UserPortal";
import { lazy, Suspense } from "react";
import UserDetection from "./pages/user/UserDetection";
import UserRecords from "./pages/user/UserRecords";

import {
  BrowserRouter,
  Routes,
  Route,
  Navigate
} from "react-router-dom";

import Home from "./pages/Home";
import { AuthProvider } from "./context/AuthContext";

import ProtectedRoute from "./components/ProtectedRoute";
import AdminLayout from "./layouts/AdminLayout";

import AdminLogin from "./pages/admin/AdminLogin";

import AdminForgotPassword
  from "./pages/admin/AdminForgotPassword";

import "./styles/Admin.css";

const AdminDashboard = lazy(
  () => import("./pages/admin/AdminDashboard")
);

const AdminUsers = lazy(
  () => import("./pages/admin/AdminUsers")
);

const AdminDetections = lazy(
  () => import("./pages/admin/AdminDetections")
);

const AdminVerifications = lazy(
  () => import("./pages/admin/AdminVerifications")
);

const AdminReports = lazy(
  () => import("./pages/admin/AdminReports")
);

const AdminAnalytics = lazy(
  () => import("./pages/admin/AdminAnalytics")
);

const AdminLoginActivity = lazy(
  () => import("./pages/admin/AdminLoginActivity")
);

const AdminAuditLogs = lazy(
  () => import("./pages/admin/AdminAuditLogs")
);

const AdminBackups = lazy(
  () => import("./pages/admin/AdminBackups")
);

const AdminSettings = lazy(
  () => import("./pages/admin/AdminSettings")
);


export default function App() {

  return (

    <BrowserRouter>

      <AuthProvider>

        <Suspense
          fallback={
            <div style={{
              padding: "40px",
              color: "#65cbbb"
            }}>
              Loading DeepGuard AI...
            </div>
          }
        >

          <Routes>
            <Route path="/login" element={<UserAuthPage key="login" />} />
            <Route path="/forgot-password" element={<UserForgotPasswordPage />} />
            <Route path="/signup" element={<UserAuthPage key="signup" signup />} />
            <Route path="/user/verify" element={<UserVerificationPage />} />
            <Route path="/user/dashboard" element={<UserVerificationGate><UserDashboardPage /></UserVerificationGate>} />
            <Route
  path="/user/image-detection"
  element={
    <UserVerificationGate>
      <UserDetection key="deepfake" mode="deepfake" />
    </UserVerificationGate>
  }
/>

<Route
  path="/user/ai-face-detection"
  element={
    <UserVerificationGate>
      <UserDetection key="synthetic" mode="synthetic" />
    </UserVerificationGate>
  }
/>

<Route
  path="/user/video-detection"
  element={
    <UserVerificationGate>
      <UserDetection key="video" mode="video" />
    </UserVerificationGate>
  }
/>

<Route
  path="/user/detection-history"
  element={
    <UserVerificationGate>
      <UserRecords kind="detection" />
    </UserVerificationGate>
  }
/>

<Route
  path="/user/verification-history"
  element={
    <UserVerificationGate>
      <UserRecords kind="verification" />
    </UserVerificationGate>
  }
/>

<Route
  path="/user/reports"
  element={
    <UserVerificationGate>
      <UserRecords kind="reports" />
    </UserVerificationGate>
  }
/>

            <Route path="/user/change-password" element={<UserChangePasswordPage />} />

            <Route
              path="/"
              element={<Home />}
            />

            <Route
              path="/admin/login"
              element={<AdminLogin />}
            />

            <Route
              path="/admin/forgot-password"
              element={<AdminForgotPassword />}
            />

            <Route element={<ProtectedRoute />}>

              <Route
                path="/admin"
                element={<AdminLayout />}
              >

                <Route
                  index
                  element={
                    <Navigate to="dashboard" replace />
                  }
                />

                <Route
                  path="dashboard"
                  element={<AdminDashboard />}
                />

                <Route
                  path="users"
                  element={<AdminUsers />}
                />

                <Route
                  path="detections"
                  element={<AdminDetections />}
                />

                <Route
                  path="verifications"
                  element={<AdminVerifications />}
                />

                <Route
                  path="reports"
                  element={<AdminReports />}
                />

                <Route
                  path="analytics"
                  element={<AdminAnalytics />}
                />

                <Route
                  path="login-activity"
                  element={<AdminLoginActivity />}
                />

                <Route
                  path="audit-logs"
                  element={<AdminAuditLogs />}
                />

                <Route
                  path="backups"
                  element={<AdminBackups />}
                />

                <Route
                  path="settings"
                  element={<AdminSettings />}
                />

              </Route>

            </Route>

            <Route
              path="*"
              element={<Navigate to="/" replace />}
            />

          </Routes>

        </Suspense>

      </AuthProvider>

    </BrowserRouter>
  );
}
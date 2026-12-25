import { useEffect, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import api, { refreshCsrfToken } from "../../services/api";
import { changePassword } from "../../services/authService";
import {
  ShieldCheck,
  LogOut,
  Activity,
  ScanFace,
  FileText,
  LockKeyhole,
  Image,
  Video,
  History
} from "lucide-react";
import "../../styles/UserPortal.css";

function errorMessage(error) {
  const message = error?.response?.data?.message || error?.message;
  return typeof message === "string" ? message : "Request failed. Try again.";
}
const destination = (user) => user.must_change_password
  ? "/user/change-password" : "/user/dashboard";

function Frame({ title, subtitle, children }) {
  return <main className="du-auth"><section className="du-card">
    <Link className="du-brand" to="/"><ShieldCheck size={26}/> DeepGuard AI</Link>
    <h1>{title}</h1><p className="du-muted">{subtitle}</p>
    {children}
  </section></main>;
}
function Notice({ error, success }) {
  return <>{error && <p role="alert" className="du-error">{error}</p>}
    {success && <p role="status" className="du-success">{success}</p>}</>;
}

export function UserAuthPage({ signup = false }) {
  const { user, loading, login, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ name: "", email: "", mobile: "", password: "", confirm: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  function field(key) {
    return { value: form[key], onChange: e => setForm(old => ({ ...old, [key]: e.target.value })) };
  }
  async function submit(e) {
    e.preventDefault();
    setError("");
    if (signup && form.password !== form.confirm) {
      setError("Passwords do not match."); return;
    }
    setBusy(true);
    try {
      if (signup) {
        await refreshCsrfToken();
        await api.post("/auth/signup", {
          name: form.name.trim(), email: form.email.trim(), password: form.password,
          ...(form.mobile.trim() ? { mobile: form.mobile.trim() } : {})
        });
        navigate("/login", { replace: true, state: { registered: true } });
      } else {
        const account = await login(form.email.trim(), form.password, "user");
        navigate(destination(account), { replace: true });
      }
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }
  if (loading) return <main className="du-auth">Checking session...</main>;
  if (user?.role === "user" && user.status === "active")
    return <Navigate to={destination(user)} replace />;
  if (user?.role === "admin")
    return <Frame title="Administrator signed in" subtitle="Sign out before switching accounts.">
      <Notice error={error}/>
      <Link className="du-button" to="/admin/dashboard">Admin dashboard</Link>
      <button type="button" disabled={busy} className="du-secondary" onClick={async () => {
        setBusy(true); setError(""); try { await logout(); }
        catch (err) { setError(errorMessage(err)); } finally { setBusy(false); }
      }}>Sign out</button>
    </Frame>;
  return <Frame title={signup ? "Create your account" : "Welcome back"}
    subtitle={signup ? "Register to access your personal analysis history." : "Sign in to your personal detection workspace."}>
    <form className="du-form" onSubmit={submit}>
      <Notice error={error} success={!signup && location.state?.registered ? "Account created. Sign in to continue." : ""}/>
      {signup && <label>Full name<input {...field("name")} required minLength={2} maxLength={100} autoComplete="name"/></label>}
      <label>Email address<input {...field("email")} type="email" required maxLength={254} autoComplete="email"/></label>
      {signup && <label>Mobile number (optional)<input {...field("mobile")} type="tel" pattern="[+]?[0-9]{7,15}" autoComplete="tel"/></label>}
      <label>Password<input {...field("password")} type="password" required minLength={signup ? 12 : 1}
        maxLength={128} autoComplete={signup ? "new-password" : "current-password"}/></label>
      {signup && <><small>Use 12–128 characters.</small><label>Confirm password<input {...field("confirm")} type="password" required minLength={12} maxLength={128} autoComplete="new-password"/></label></>}
      <button className="du-button" disabled={busy}>{busy ? "Please wait..." : signup ? "Create account" : "Sign in"}</button>
    </form>
    <p className="du-muted">{signup ? "Already registered?" : "New to DeepGuard?"}{" "}
      <Link to={signup ? "/login" : "/signup"}>{signup ? "Sign in" : "Create account"}</Link></p>
    {!signup && <p className="du-muted"><Link to="/forgot-password">Forgot your password?</Link></p>}
    <Link to="/">Back to home</Link>
  </Frame>;
}

export function PortalShell({ user, children }) {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  return <div className="du-shell">
    <aside className="du-sidebar">
      <Link className="du-brand" to="/"><ShieldCheck size={24}/> DeepGuard AI</Link>
      <nav><Link to="/user/dashboard"><Activity size={18}/> Dashboard</Link>
      <Link to="/user/image-detection">
  <Image size={18}/> Image Detection
</Link>

<Link to="/user/ai-face-detection">
  <ScanFace size={18}/> AI Face Detection
</Link>

<Link to="/user/video-detection">
  <Video size={18}/> Video Detection
</Link>

<Link to="/user/detection-history">
  <History size={18}/> Detection History
</Link>

<Link to="/user/verification-history">
  <ScanFace size={18}/> Verification History
</Link>

<Link to="/user/reports">
  <FileText size={18}/> PDF Reports
</Link>
        <Link to="/user/change-password"><LockKeyhole size={18}/> Change password</Link></nav>
      <div className="du-sidebar-bottom"><p>{user.name}</p><small>{user.email}</small>
        <button className="du-secondary" type="button" disabled={busy} onClick={async () => {
          setBusy(true); try { await logout(); navigate("/login", { replace: true }); }
          catch (err) { setError(errorMessage(err)); } finally { setBusy(false); }
        }}><LogOut size={17}/> Sign out</button><Notice error={error}/></div>
    </aside><main className="du-main">{children}</main>
  </div>;
}

const metrics = [
  { label: "Detections", path: "/history/detections", Icon: Activity },
  { label: "Verifications", path: "/history/verifications", Icon: ScanFace },
  { label: "PDF reports", path: "/reports", Icon: FileText }
];
function totalFrom(data) {
  const candidates = [
    data?.total, data?.pagination?.total, data?.result?.total,
    data?.result?.pagination?.total, data?.data?.total, data?.data?.pagination?.total
  ];
  return candidates.find(n => Number.isInteger(n) && n >= 0) ?? null;
}
function Dashboard({ user }) {
  const [counts, setCounts] = useState(null);
  useEffect(() => {
    let active = true;
    Promise.allSettled(metrics.map(m => api.get(m.path))).then(results => {
      if (active) setCounts(results.map(r => r.status === "fulfilled" ? totalFrom(r.value.data) : null));
    });
    return () => { active = false; };
  }, [user.id]);
  return <PortalShell user={user}>
    <header className="du-header"><p className="du-muted">Personal workspace</p><h1>Welcome, {user.name}</h1></header>
    <div className="du-grid">{metrics.map(({label, Icon}, i) => <article className="du-stat" key={label}>
      <Icon size={24}/><p>{label}</p><strong>{counts === null ? "…" : counts[i] ?? "—"}</strong>
      {counts !== null && counts[i] === null && <small>Count unavailable</small>}
    </article>)}</div>
    <section className="du-panel"><h2>Account details</h2><dl className="du-details">
      <dt>Name</dt><dd>{user.name}</dd><dt>Email</dt><dd>{user.email}</dd>
      <dt>Mobile</dt><dd>{user.mobile || "Not provided"}</dd><dt>Status</dt><dd>{user.status}</dd>
    </dl></section>
  </PortalShell>;
}
export function UserDashboardPage() {
  const { user, loading } = useAuth();
  if (loading) return <main className="du-auth">Checking session...</main>;
  if (user?.role !== "user" || user.status !== "active") return <Navigate to="/login" replace/>;
  if (user.must_change_password) return <Navigate to="/user/change-password" replace/>;
  return <Dashboard key={user.id} user={user}/>;
}

export function UserChangePasswordPage() {
  const { user, loading } = useAuth();
  const [old, setOld] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  if (done) return <Frame title="Password changed" subtitle="Sign in again with your new password.">
    <a className="du-button" href="/login">Sign in again</a>
  </Frame>;
  if (loading) return <main className="du-auth">Checking session...</main>;
  if (user?.role !== "user" || user.status !== "active") return <Navigate to="/login" replace/>;
  return <Frame title="Change password" subtitle={user.must_change_password
    ? "Your temporary password must be replaced before continuing." : "Choose a new password to protect your account."}>
    <form className="du-form" onSubmit={async e => {
      e.preventDefault(); setError("");
      if (password !== confirm) { setError("Passwords do not match."); return; }
      setBusy(true);
      try { await changePassword(old, password, confirm); setOld(""); setPassword(""); setConfirm(""); setDone(true); }
      catch (err) { setError(errorMessage(err)); } finally { setBusy(false); }
    }}>
      <Notice error={error}/>
      <label>Current password<input type="password" value={old} onChange={e => setOld(e.target.value)} required maxLength={128} autoComplete="current-password"/></label>
      <label>New password<input type="password" value={password} onChange={e => setPassword(e.target.value)} required minLength={12} maxLength={128} autoComplete="new-password"/></label>
      <label>Confirm new password<input type="password" value={confirm} onChange={e => setConfirm(e.target.value)} required minLength={12} maxLength={128} autoComplete="new-password"/></label>
      <button className="du-button" disabled={busy}>{busy ? "Saving..." : "Change password"}</button>
    </form>{!user.must_change_password && <Link to="/user/dashboard">Back to dashboard</Link>}
  </Frame>;
}

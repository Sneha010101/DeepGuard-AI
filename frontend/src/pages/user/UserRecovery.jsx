import { useState, useEffect } from "react";
import { Link, Navigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import api, { refreshCsrfToken, clearCsrfToken } from "../../services/api";
import "../../styles/UserPortal.css";

function Frame({ title, subtitle, children }) {
  return <main className="du-auth"><section className="du-card">
    <Link className="du-brand" to="/"><ShieldCheck size={26}/> DeepGuard AI</Link>
    <h1>{title}</h1><p className="du-muted">{subtitle}</p>{children}
  </section></main>;
}
function message(error) {
  const text = error?.response?.data?.message;
  return typeof text === "string" ? text : "Request failed. Please try again.";
}

export function UserRecoveryKeyPage() {
  const { user, loading } = useAuth();
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [key, setKey] = useState(null);
  if (loading) return <main className="du-auth">Checking session...</main>;
  if (user?.role !== "user" || user.status !== "active") return <Navigate to="/login" replace/>;
  if (user.must_change_password) return <Navigate to="/user/change-password" replace/>;
  return <Frame title="Recovery key" subtitle="Set up password recovery before you lose account access.">
    <p className="du-muted">A new key replaces your previous key. It expires after 90 days and can be used once. Changing your password invalidates the key.</p>
    {error && <p className="du-error" role="alert">{error}</p>}
    {key ? <section className="du-form">
      <p className="du-success" role="status">Key generated. Save it securely before leaving this page.</p>
      <label>Personal recovery key<input readOnly value={key.recovery_key} onFocus={e=>e.target.select()} autoComplete="off" spellCheck={false}/></label>
      <p className="du-muted">Expires: {new Date(key.expires_at).toLocaleString()}</p>
      <button type="button" className="du-secondary" onClick={()=>setKey(null)}>Hide key</button>
    </section> : <form className="du-form" onSubmit={async e=>{
      e.preventDefault(); setError(""); setBusy(true);
      try {
        await refreshCsrfToken();
        const result=await api.post("/auth/user-recovery-key",{current_password:password});
        setKey(result.data); setPassword(""); setShow(false);
      } catch(err){setError(message(err));} finally{setBusy(false);}
    }}>
      <label>Current password<input type={show?"text":"password"} value={password} onChange={e=>setPassword(e.target.value)} required maxLength={128} autoComplete="current-password"/></label>
      <button type="button" className="du-secondary" onClick={()=>setShow(v=>!v)}>{show?"Hide password":"Show password"}</button>
      <button className="du-button" disabled={busy}>{busy?"Generating...":"Generate recovery key"}</button>
    </form>}
    <Link to="/user/dashboard">Back to dashboard</Link>
  </Frame>;
}

function UserRecoveryFallbackPage({ onBack }) {
  const { user, loading } = useAuth();
  const [form,setForm]=useState({email:"",recovery_key:"",new_password:"",confirm_password:""});
  const [show,setShow]=useState(false);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [done,setDone]=useState(false);
  const field = key => ({value:form[key],onChange:e=>setForm(old=>({...old,[key]:e.target.value}))});
  if (loading) return <main className="du-auth">Checking session...</main>;
  if(user) return <Frame title="Already signed in" subtitle="Sign out before using password recovery.">
    <Link to={user.role==="admin"?"/admin/dashboard":"/user/dashboard"}>Go to dashboard</Link>
  </Frame>;
  if(done) return <Frame title="Password reset successful" subtitle="Your previous sessions have been revoked. Sign in with your new password.">
    <a className="du-button" href="/login">Back to sign in</a>
  </Frame>;
  return <Frame title="Reset your password" subtitle="Use the recovery key you previously saved.">
    <form className="du-form" onSubmit={async e=>{
      e.preventDefault(); setError("");
      if(form.new_password!==form.confirm_password){setError("Passwords do not match.");return;}
      setBusy(true);
      try{
        await refreshCsrfToken();
        await api.post("/auth/user-forgot-password",form);
        clearCsrfToken();
        setForm({email:"",recovery_key:"",new_password:"",confirm_password:""});
        setDone(true);
      }catch(err){setError(message(err));}finally{setBusy(false);}
    }}>
      {error&&<p role="alert" className="du-error">{error}</p>}
      <label>Email address<input {...field("email")} type="email" required maxLength={254} autoComplete="email"/></label>
      <label>Recovery key<input {...field("recovery_key")} type={show?"text":"password"} required maxLength={128} autoComplete="off" spellCheck={false}/></label>
      <label>New password<input {...field("new_password")} type={show?"text":"password"} required minLength={12} maxLength={128} autoComplete="new-password"/></label>
      <label>Confirm password<input {...field("confirm_password")} type={show?"text":"password"} required minLength={12} maxLength={128} autoComplete="new-password"/></label>
      <button type="button" className="du-secondary" onClick={()=>setShow(v=>!v)}>{show?"Hide secrets":"Show secrets"}</button>
      <button className="du-button" disabled={busy}>{busy?"Resetting...":"Reset password"}</button>
    </form>
    <p className="du-muted">
      No recovery key? Contact your DeepGuard administrator for a verified reset.
    </p>

    <button
      type="button"
      className="du-secondary"
      onClick={onBack}
    >
      Use email OTP instead
    </button>

    <Link to="/login">Back to sign in</Link>
  </Frame>;
}

export function UserForgotPasswordPage() {
  const { user, loading } = useAuth();

  const [stage, setStage] = useState("email");
  const [fallback, setFallback] = useState(false);

  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");

  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [cooldown, setCooldown] = useState(0);

  useEffect(() => {
    if (cooldown <= 0) return;

    const timer = setTimeout(() => {
      setCooldown(value => Math.max(0, value - 1));
    }, 1000);

    return () => clearTimeout(timer);
  }, [cooldown]);

  async function sendOtp(e) {
    e.preventDefault();

    if (busy || cooldown > 0) return;

    setBusy(true);
    setError("");
    setNotice("");

    try {
      await refreshCsrfToken();

      await api.post("/auth/send-reset-otp", {
        email: email.trim().toLowerCase()
      });

      setOtp("");
      setStage("otp");
      setCooldown(60);

      setNotice(
        "If your account is eligible, a verification code will be sent to your email."
      );

    } catch (err) {
      setError(message(err));
    } finally {
      setBusy(false);
    }
  }

  async function resetPassword(e) {
    e.preventDefault();
    setError("");

    if (!/^\d{6}$/.test(otp)) {
      setError("Enter a valid 6-digit OTP.");
      return;
    }

    if (password !== confirm) {
      setError("Passwords do not match.");
      return;
    }

    setBusy(true);

    try {
      await refreshCsrfToken();

      await api.post("/auth/reset-password-otp", {
        email: email.trim().toLowerCase(),
        otp: otp,
        new_password: password,
        confirm_password: confirm
      });

      clearCsrfToken();

      setOtp("");
      setPassword("");
      setConfirm("");
      setShow(false);
      setStage("done");

    } catch (err) {
      setError(message(err));
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return <main className="du-auth">
      Checking session...
    </main>;
  }

  if (user) {
    return (
      <Frame
        title="Already signed in"
        subtitle="Please sign out before resetting your password."
      >
        <Link to={
          user.role === "admin"
            ? "/admin/dashboard"
            : "/user/dashboard"
        }>
          Go to dashboard
        </Link>
      </Frame>
    );
  }

  if (fallback) {
    return (
      <UserRecoveryFallbackPage
        onBack={() => setFallback(false)}
      />
    );
  }

  if (stage === "done") {
    return (
      <Frame
        title="Password reset successful"
        subtitle="You can now sign in with your new password."
      >
        <a className="du-button" href="/login">
          Back to sign in
        </a>
      </Frame>
    );
  }

  return (
    <Frame
      title="Forgot password?"
      subtitle={
        stage === "email"
          ? "Enter your registered email address."
          : "Enter the OTP received in your email."
      }
    >

      {error && (
        <p className="du-error" role="alert">
          {error}
        </p>
      )}

      {notice && (
        <p className="du-success" role="status">
          {notice}
        </p>
      )}

      {stage === "email" ? (
        <form className="du-form" onSubmit={sendOtp}>

          <label>
            Email address
            <input
              type="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              autoComplete="email"
              maxLength={254}
              required
            />
          </label>

          <button
            className="du-button"
            disabled={busy || cooldown > 0}
          >
            {busy
              ? "Sending..."
              : cooldown > 0
                ? `Wait ${cooldown}s`
                : "Send OTP"}
          </button>

        </form>
      ) : (
        <form
          className="du-form"
          onSubmit={resetPassword}
        >

          <label>
            Email address
            <input type="email" value={email} readOnly />
          </label>

          <label>
            Verification code
            <input
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              placeholder="Enter 6-digit OTP"
              maxLength={6}
              pattern="[0-9]{6}"
              value={otp}
              onChange={e =>
                setOtp(e.target.value.replace(/\D/g, ""))
              }
              required
            />
          </label>

          <label>
            New password
            <input
              type={show ? "text" : "password"}
              value={password}
              onChange={e => setPassword(e.target.value)}
              minLength={12}
              maxLength={128}
              autoComplete="new-password"
              required
            />
          </label>

          <label>
            Confirm password
            <input
              type={show ? "text" : "password"}
              value={confirm}
              onChange={e => setConfirm(e.target.value)}
              minLength={12}
              maxLength={128}
              autoComplete="new-password"
              required
            />
          </label>

          <button
            type="button"
            className="du-secondary"
            onClick={() => setShow(!show)}
          >
            {show ? "Hide passwords" : "Show passwords"}
          </button>

          <button
            className="du-button"
            disabled={busy}
          >
            {busy ? "Processing..." : "Reset password"}
          </button>

          <button
            type="button"
            className="du-secondary"
            disabled={busy || cooldown > 0}
            onClick={sendOtp}
          >
            {cooldown > 0
              ? `Resend OTP in ${cooldown}s`
              : "Resend OTP"}
          </button>

          <button
            type="button"
            className="du-secondary"
            disabled={busy}
            onClick={() => {
              setStage("email");
              setOtp("");
              setPassword("");
              setConfirm("");
              setShow(false);
              setNotice("");
              setError("");
            }}
          >
            Change email
          </button>

        </form>
      )}

      <Link to="/login">Back to sign in</Link>

    </Frame>
  );
}


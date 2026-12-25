import { useEffect, useRef, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ShieldCheck, Camera, CheckCircle2, AlertTriangle } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import api from "../../services/api";
import "../../styles/UserPortal.css";
import "../../styles/UserVerification.css";

const errorText = e => e?.response?.data?.message || e?.message || "Verification failed. Try again.";
const getAccess = async () => (await api.get("/liveness/access")).data.result;
const canUsePortal = user => user?.role === "user" && user.status === "active";

function Screen({ children }) {
  return <div className="du-auth-page">
    <header className="du-auth-nav"><Link className="du-brand" to="/"><ShieldCheck size={24}/> DeepGuard AI</Link><span>Identity &amp; access</span></header>
    <main className="du-auth"><section className="du-card dv-card">{children}</section></main>
  </div>;
}

export function UserVerificationGate({ children }) {
  const { user, loading } = useAuth();
  const [access, setAccess] = useState(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    if (!loading && canUsePortal(user) && !user.must_change_password) {
      getAccess().then(result => {
        if (active) setAccess({ user, verified: result?.verified === true });
      }).catch(e => { if (active) setError(errorText(e)); });
    }
    return () => { active = false; };
  }, [user, loading, retry]);
  if (loading) return <Screen>Checking session…</Screen>;
  if (!canUsePortal(user)) return <Navigate to="/login" replace/>;
  if (user.must_change_password) return <Navigate to="/user/change-password" replace/>;
  if (error) return <Screen><h1>Unable to check verification</h1><p role="alert" className="du-error">{error}</p><button className="du-button" onClick={() => {setError(""); setAccess(null); setRetry(v => v+1);}}>Retry</button></Screen>;
  if (access?.user !== user) return <Screen>Checking face verification…</Screen>;
  if (!access.verified) return <Navigate to="/user/verify" replace/>;
  return children;
}

function stopCamera(run, video) {
  if (!run) return;
  clearTimeout(run.timer);
  if (run.stream) {
    run.stream.getTracks().forEach(track => track.stop());
    if (video?.srcObject === run.stream) video.srcObject = null;
  }
}

function abandon(run, video) {
  if (!run || run.cancelled) return;
  run.cancelled = true;
  stopCamera(run, video);
  if (run.sessionId && !run.completed) {
    api.post("/liveness/cancel", { session_id: run.sessionId }).catch(() => {});
  }
}

function capture(video) {
  const canvas = document.createElement("canvas");
  const scale = Math.min(640 / video.videoWidth, 480 / video.videoHeight, 1);
  canvas.width = Math.round(video.videoWidth * scale);
  canvas.height = Math.round(video.videoHeight * scale);
  if (canvas.width < 160 || canvas.height < 120) throw new Error("Camera resolution is too low.");
  canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error("Could not capture camera frame.")), "image/jpeg", 0.8));
}

export function UserVerificationPage() {
  const { user, loading, logout } = useAuth();
  const navigate = useNavigate();
  const video = useRef(null);
  const activeRun = useRef(null);
  const [phase, setPhase] = useState("checking");
  const [message, setMessage] = useState("");
  const [snapshot, setSnapshot] = useState(null);
  const [logoutBusy, setLogoutBusy] = useState(false);
  useEffect(() => {
    let active = true;
    if (!loading && canUsePortal(user) && !user.must_change_password) {
      getAccess().then(r => {
        if (active) setPhase(r?.verified === true ? "verified" : "ready");
      }).catch(e => {if (active) {setMessage(errorText(e)); setPhase("error");}});
    }
    return () => {
      active = false;
      abandon(activeRun.current, video.current);
      activeRun.current = null;
    };
  }, [user, loading]);

  function fail(run, e) {
    if (run.cancelled || activeRun.current !== run) return;
    abandon(run, video.current);
    setMessage(errorText(e));
    setPhase("error");
  }

  async function processResult(run, result) {
    if (run.cancelled || activeRun.current !== run) return;
    if (!result || typeof result.status !== "string") throw new Error("Invalid verification response.");
    setSnapshot(result);
    if (result.status === "VERIFIED") {
      stopCamera(run, video.current);
      setPhase("finishing");
      await api.post("/liveness/complete", {session_id: run.sessionId});
      run.completed = true;
      const access = await getAccess();
      if (run.cancelled || activeRun.current !== run) return;
      if (access?.verified !== true) throw new Error("Server did not unlock this session.");
      setPhase("verified");
      return;
    }
    if (result.status !== "RUNNING") {
      stopCamera(run, video.current);
      const reason = result.reason || result.message || result.failure_reason || "";
      const detail = typeof reason === "string" ? reason : "";
      setMessage(detail || "The live face check did not pass.");
      setPhase(result.status === "REJECTED" ? (/spoof|fake|synthetic|replay/i.test(detail) ? "spoof" : "rejected") : "error");
      abandon(run, video.current);
      return;
    }
    run.timer = setTimeout(() => sendFrame(run, result).catch(e => fail(run,e)), 70);
  }

  async function sendFrame(run, previous) {
    if (run.cancelled || activeRun.current !== run) return;
    if (run.frameWaitStarted != null && performance.now() - run.frameWaitStarted >= 900) {
      throw new Error("Camera frames stopped updating. Please try again.");
    }

    run.frameWaitStarted ??= performance.now();

    if (!video.current || video.current.readyState < 2 || (typeof video.current.requestVideoFrameCallback !== "function" && video.current.currentTime === run.lastTime)) {
      run.timer = setTimeout(() => sendFrame(run, previous).catch(e => fail(run,e)), 50);
      return;
    }
    if (!previous.frame_token || !Number.isInteger(previous.next_sequence)) throw new Error("Missing frame token or sequence.");
    const preview = video.current;
    run.frameWaitStarted ??= performance.now();

    const remaining = 900 - (performance.now() - run.frameWaitStarted);

    if (remaining <= 0) {
      throw new Error("Camera frames stopped updating. Please try again.");
    }

    if (typeof preview.requestVideoFrameCallback === "function") {
      await new Promise((resolve, reject) => {
        const timeout = setTimeout(() => {
          preview.cancelVideoFrameCallback(callback);
          reject(new Error("Camera frames stopped updating. Please try again."));
        }, remaining);

        const callback = preview.requestVideoFrameCallback(() => {
          clearTimeout(timeout);
          resolve();
        });
      });
    }

    if (run.cancelled || activeRun.current !== run) return;

    run.lastTime = preview.currentTime;
    const blob = await capture(preview);

    if (run.cancelled || activeRun.current !== run) return;

    const hash = Array.from(
      new Uint8Array(
        await crypto.subtle.digest("SHA-256", await blob.arrayBuffer())
      )
    ).map(n => n.toString(16).padStart(2, "0")).join("");

    if (run.cancelled || activeRun.current !== run) return;

    run.sentFrameHashes ??= new Set();

    if (run.sentFrameHashes.has(hash)) {
      run.timer = setTimeout(
        () => sendFrame(run, previous).catch(e => fail(run,e)), 50
      );
      return;
    }

    run.sentFrameHashes.add(hash);
    run.frameWaitStarted = null;

    const body = new FormData();
    body.append("session_id", run.sessionId);
    body.append("frame_token", previous.frame_token);
    body.append("sequence", String(previous.next_sequence));
    body.append("frame", blob, "frame.jpg");
    const response = await api.post("/liveness/frame", body);
    await processResult(run, response.data.result);
  }

  async function start() {
    abandon(activeRun.current, video.current);
    const run = { cancelled: false, completed: false, lastTime: -1 };
    activeRun.current = run;
    setMessage(""); setSnapshot(null); setPhase("starting");
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error("Camera access needs localhost or HTTPS.");
      run.stream = await navigator.mediaDevices.getUserMedia({audio:false, video:{width:{ideal:640}, height:{ideal:480}, facingMode:"user"}});
      if (run.cancelled) {stopCamera(run, video.current); return;}
      const preview = video.current;
      if (!preview) throw new Error("Camera preview unavailable.");
      preview.srcObject = run.stream;
      await preview.play();
      if (run.cancelled) return;
      const response = await api.post("/liveness/start");
      const result = response.data.result;
      run.sessionId = result?.session_id;
      if (run.cancelled) {
        if (run.sessionId) api.post("/liveness/cancel", {session_id:run.sessionId}).catch(()=>{});
        return;
      }
      if (!run.sessionId) throw new Error("Server did not create a verification session.");
      setPhase("running");
      await processResult(run, result);
    } catch(e) { fail(run,e); }
  }

  async function signOut() {
    abandon(activeRun.current, video.current);
    setLogoutBusy(true);
    try {await logout(); navigate("/login",{replace:true});}
    catch(e) {setMessage(errorText(e)); setPhase("error"); setLogoutBusy(false);}
  }
  if (loading) return <Screen>Checking session…</Screen>;
  if (!canUsePortal(user)) return <Navigate to="/login" replace/>;
  if (user.must_change_password) return <Navigate to="/user/change-password" replace/>;
  const busy = ["starting","running","finishing"].includes(phase);
  const verified = phase === "verified";
  const rejected = ["rejected","spoof","error"].includes(phase);
  return <Screen>
    <div className="du-auth-title"><h1>Live face verification</h1><p className="du-muted">First check your face, then complete seven gestures to access your workspace.</p></div>
    {busy && <div className="dv-instruction" role="status">
      <strong>{phase === "starting" ? "Starting camera…" : phase === "finishing" ? "Confirming result…" : snapshot?.stage === "PHOTO" ? "Checking real or fake face…" : snapshot?.stage === "GESTURES" ? snapshot?.message || snapshot?.current_challenge?.instruction || "Look directly at the camera" : "Final live-face check"}</strong>
      {phase === "running" && snapshot?.photo_status === "PASSED" && <div className="du-success"><strong>REAL / Live face detected</strong><small> · Initial check passed. Complete the remaining verification.</small></div>}
      {phase === "running" && snapshot?.stage === "GESTURES" && <small>Gestures completed: {snapshot.gestures_completed ?? 0}/{snapshot.total_gestures ?? 7}</small>}
      {phase === "running" && snapshot?.current_challenge?.remaining_time > 0 && <small>Challenge {snapshot.current_challenge.number} · {Math.ceil(snapshot.current_challenge.remaining_time)}s remaining</small>}
      {phase === "running" && snapshot?.stage !== "GESTURES" && snapshot?.message && <small>{snapshot.message}</small>}
    </div>}
    <div className="dv-preview" hidden={verified}>
      <video ref={video} autoPlay muted playsInline className={["starting","running"].includes(phase) ? "" : "dv-hidden"}/>
      {!["starting","running"].includes(phase) && <div className="dv-placeholder"><Camera size={34}/><span>Camera is off</span></div>}
    </div>
    {phase === "checking" && <p role="status">Checking verification status…</p>}
    {phase === "ready" && <p className="du-muted">Use good lighting, face the camera and follow the instructions. Camera frames are sent to your DeepGuard backend for analysis.</p>}
    {verified && <div className="du-success dv-result" role="status"><CheckCircle2 size={25}/><div><strong>REAL / Live face verified</strong><p>Your workspace is unlocked for this login.</p></div></div>}
    {rejected && <div className="du-error dv-result" role="alert"><AlertTriangle size={24}/><div><strong>{phase === "spoof" ? "FAKE / Suspected spoof — use a real live face" : phase === "rejected" ? "Face not verified" : "Verification could not complete"}</strong><p>{message}</p><small>Access remains locked.</small></div></div>}
    <div className="dv-actions">
      {verified ? <Link to="/user/dashboard" replace className="du-button">Continue to dashboard</Link> : !busy && phase !== "checking" ? <button className="du-button" onClick={start}>{rejected ? "Verify face again" : "Start face verification"}</button> : null}
      {busy && phase !== "finishing" && <button className="du-secondary" onClick={() => {abandon(activeRun.current,video.current);setPhase("ready");setSnapshot(null);}}>Cancel</button>}
      <button className="du-secondary" disabled={logoutBusy || phase === "finishing"} onClick={signOut}>Sign out</button>
    </div>
    <p className="du-muted dv-note">Experimental liveness detection. A passing result does not establish personal identity or guarantee authenticity.</p>
  </Screen>;
}

import { useState } from "react";
import { UploadCloud } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import api from "../../services/api";
import { PortalShell } from "./UserPortal";
import "../../styles/UserDetection.css";

export default function UserDetection({ mode }) {

  const { user } = useAuth();

  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const isVideo = mode === "video";

  const titles = {
    deepfake: "Image Deepfake Detection",
    synthetic: "AI-Generated Face Detection",
    video: "Video Deepfake Detection"
  };

  const models = {
    deepfake: "Xception",
    synthetic: "EfficientNet-B0",
    video: "Xception"
  };

  function selectFile(event) {

    const selected = event.target.files[0];

    setFile(null);
    setResult(null);
    setError("");

    if (!selected) return;

    const limit = isVideo ? 99 : 10;

    if (
      selected.size === 0 ||
      selected.size > limit * 1024 * 1024
    ) {
      setError(`Select a valid file up to ${limit} MB.`);
      event.target.value = "";
      return;
    }

    setFile(selected);
  }

  async function analyze(event) {

    event.preventDefault();

    if (!file || loading) return;

    setLoading(true);
    setResult(null);
    setError("");

    try {

      const formData = new FormData();

      formData.append(
        isVideo ? "video" : "image",
        file
      );

      if (!isVideo) {
        formData.append("mode", mode);
      }

      const response = await api.post(
        isVideo ? "/detect/video" : "/detect/image",
        formData,
        { timeout: 300000 }
      );

      const data = response.data.result;

      const prediction = isVideo
        ? data
        : mode === "synthetic"
          ? data.synthetic_detection
          : data.deepfake_detection;

      if (!prediction || prediction.error) {
        throw new Error(
          prediction?.error || "Invalid analysis response"
        );
      }

      setResult(prediction);

    } catch (err) {

      setError(
        err.response?.data?.message ||
        err.message ||
        "Detection failed"
      );

    } finally {

      setLoading(false);

    }
  }

  function formatScore(value) {

    return typeof value === "number"
      ? `${value.toFixed(2)}%`
      : "Not available";
  }

  return (

    <PortalShell user={user}>

      <header className="du-header">

        <h1>{titles[mode]}</h1>

        <p className="du-muted">
          Detection model: {models[mode]}
        </p>

      </header>

      <div className="detection-layout">

        <section className="du-panel">

          <h2>Upload File</h2>

          <form className="du-form" onSubmit={analyze}>

            <label className="detection-upload">

              <UploadCloud size={42}/>

              <strong>
                Select {isVideo ? "Video" : "Image"}
              </strong>

              <input
                type="file"
                accept={
                  isVideo
                    ? ".mp4,.avi,.mov,.mkv"
                    : ".jpg,.jpeg,.png,.webp"
                }
                onChange={selectFile}
                disabled={loading}
              />

              <small>
                Maximum {isVideo ? "99 MB" : "10 MB"}
              </small>

            </label>

            {file && <p>{file.name}</p>}

            {error && (
              <p className="du-error" role="alert">
                {error}
              </p>
            )}

            <button
              className="du-button"
              disabled={!file || loading}
            >

              {loading
                ? "Analyzing... Please wait"
                : "Run Detection"}

            </button>

          </form>

        </section>

        <section className="du-panel">

          <h2>Analysis Result</h2>

          {!result && (
            <p className="du-muted">
              {loading
                ? "Analyzing uploaded file..."
                : "Upload a file to start analysis."}
            </p>
          )}

          {result && (

            <>

              <div className={
                "detection-prediction " +
                result.prediction?.toLowerCase()
              }>

                {result.prediction || "UNKNOWN"}

              </div>

              <dl className="du-details">

                <dt>Model</dt>
                <dd>{result.model || models[mode]}</dd>

                <dt>Confidence</dt>
                <dd>{formatScore(result.confidence)}</dd>

                <dt>Real Score</dt>
                <dd>{formatScore(result.real_score)}</dd>

                <dt>Fake Score</dt>
                <dd>{formatScore(result.fake_score)}</dd>

                {isVideo && (
                  <>
                    <dt>Analyzed Frames</dt>
                    <dd>{result.analyzed_frames ?? "—"}</dd>

                    <dt>Fake Frames</dt>
                    <dd>{result.fake_frames ?? "—"}</dd>

                    <dt>Real Frames</dt>
                    <dd>{result.real_frames ?? "—"}</dd>
                  </>
                )}

              </dl>

              <p className="du-muted">
                Model predictions are not guaranteed
                proof of authenticity.
              </p>

            </>

          )}

        </section>

      </div>

    </PortalShell>

  );

}
import {
  ShieldCheck,
  ScanFace,
  Video,
  Camera,
  ArrowRight,
  Fingerprint,
  LockKeyhole,
  BrainCircuit,
  Activity
} from "lucide-react";

import "../styles/Home.css";

const features = [
  {
    icon: ScanFace,
    title: "Image Detection",
    description:
      "Analyze facial images for deepfake manipulation and AI-generated content."
  },
  {
    icon: Video,
    title: "Video Detection",
    description:
      "Analyze sampled video frames for signs of facial manipulation."
  },
  {
    icon: Camera,
    title: "Live Face Detection",
    description:
      "Analyze webcam frames using AI-powered detection models."
  }
];

export default function Home() {
  return (
    <div className="dg-home">

      <header className="dg-navbar">
        <a href="#home" className="dg-brand">
          <ShieldCheck size={34} />
          <span>DeepGuard <b>AI</b></span>
        </a>

        <nav className="dg-nav-links">
          <a href="#home">Home</a>
          <a href="#features">Features</a>
          <a href="#how-it-works">How It Works</a>
          <a href="#about">About</a>
        </nav>

        <a className="dg-outline" href="/login">Sign In</a>
      </header>

      <main>
        <section className="dg-hero" id="home">

          <div className="dg-hero-content">
            <div className="dg-tag">
              <Activity size={16} />
              AI-POWERED MEDIA ANALYSIS
            </div>

            <h1>
              Detect Deepfakes.
              <span>Analyze Digital Reality.</span>
            </h1>

            <p>
              An AI-based cybersecurity platform designed
              to identify facial manipulation and synthetic
              faces using dual deep learning models.
            </p>

            <div className="dg-actions">
              <a href="#features" className="dg-primary">
                Explore Detection <ArrowRight size={20} />
              </a>

              <a href="#how-it-works" className="dg-outline">
                How It Works
              </a>
            </div>

            <div className="dg-stats">
              <div>
                <strong>2</strong>
                <span>AI Models</span>
              </div>
              <div>
                <strong>3</strong>
                <span>Analysis Types</span>
              </div>
              <div>
                <strong>Live</strong>
                <span>Webcam Analysis</span>
              </div>
            </div>
          </div>

          <div className="dg-visual">
            <div className="dg-orbit dg-orbit-one"></div>
            <div className="dg-orbit dg-orbit-two"></div>
            <div className="dg-orbit dg-orbit-three"></div>

            <div className="dg-scanner">
              <ScanFace size={135} strokeWidth={1} />
              <div className="dg-scan-line"></div>
            </div>

            <div className="dg-float dg-float-one">
              <BrainCircuit size={22} />
              Xception
            </div>

            <div className="dg-float dg-float-two">
              <Fingerprint size={22} />
              EfficientNet-B0
            </div>

            <div className="dg-float dg-float-three">
              <ShieldCheck size={22} />
              AI Analysis
            </div>
          </div>

        </section>

        <section className="dg-section" id="features">

          <div className="dg-section-heading">
            <span>DETECTION CAPABILITIES</span>
            <h2>Intelligent Media Analysis</h2>
            <p>
              Three ways to analyze digital media.
            </p>
          </div>

          <div className="dg-feature-grid">
            {features.map((feature) => {
              const Icon = feature.icon;

              return (
                <article
                  className="dg-feature-card"
                  key={feature.title}
                >
                  <div className="dg-feature-icon">
                    <Icon size={30} />
                  </div>

                  <h3>{feature.title}</h3>
                  <p>{feature.description}</p>

                  <span className="dg-feature-link">
                    Dashboard integration pending
                  </span>
                </article>
              );
            })}
          </div>

        </section>

        <section className="dg-section" id="how-it-works">

          <div className="dg-section-heading">
            <span>ANALYSIS PROCESS</span>
            <h2>How It Works</h2>
          </div>

          <div className="dg-feature-grid">
            <article className="dg-feature-card">
              <strong className="dg-step">01</strong>
              <h3>Upload Media</h3>
              <p>Select an image or video for analysis.</p>
            </article>

            <article className="dg-feature-card">
              <strong className="dg-step">02</strong>
              <h3>AI Processing</h3>
              <p>Detection models analyze the input media.</p>
            </article>

            <article className="dg-feature-card">
              <strong className="dg-step">03</strong>
              <h3>View Results</h3>
              <p>
                Review predictions and individual model scores.
              </p>
            </article>
          </div>

        </section>

        <section className="dg-about" id="about">
          <LockKeyhole size={40} />

          <h2>Privacy and Responsible AI</h2>

          <p>
            DeepGuard AI is an academic cybersecurity project
            focused on AI-assisted media analysis.
            Model predictions are experimental and are not
            proof of authenticity.
          </p>
        </section>

      </main>

      <footer className="dg-footer">
        <span>DeepGuard AI © 2026</span>
        <span>AI-Based Deepfake Detection System</span>
      </footer>

    </div>
  );
}

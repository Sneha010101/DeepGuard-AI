# DeepGuard AI — Deepfake Detection System

DeepGuard AI is a full-stack, AI-powered application for analyzing digital media and assessing potential signs of manipulated imagery, synthetic faces, and presentation attacks. It combines machine learning, computer vision, and a web interface to support digital media verification and cybersecurity research.

**Live application:** [deepguard-security.up.railway.app](https://deepguard-security.up.railway.app/)

**API health check:** [Check backend availability](https://deepguard-security.up.railway.app/api/health)

> DeepGuard AI provides probabilistic assessments, not definitive proof of authenticity or identity. Results should be interpreted alongside other evidence, particularly in high-stakes situations.

## Table of Contents

- [Problem Statement](#problem-statement)
- [Features](#features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [AI Models and Datasets](#ai-models-and-datasets)
- [Model Performance and Accuracy](#model-performance-and-accuracy)
- [Installation Guide](#installation-guide)
- [API Overview](#api-overview)
- [Deployment](#deployment)
- [Application Screenshots](#application-screenshots)
- [Security and Privacy](#security-and-privacy)
- [Future Scope](#future-scope)

## Problem Statement

The increasing accessibility of generative AI and face-manipulation tools has made it easier to create convincing synthetic or altered images and videos. These technologies can be misused for impersonation, misinformation, fraud, and identity-related attacks.

Manual inspection alone is often insufficient to identify sophisticated manipulations. DeepGuard AI aims to provide an accessible application that combines multiple detection approaches, supports structured analysis, and presents understandable results to users.

## Features

| Module | Description |
| --- | --- |
| Image deepfake detection | Analyzes uploaded images for potential manipulation. |
| Video deepfake detection | Analyzes video content for potential face manipulation. |
| Synthetic face detection | Evaluates facial imagery for signs associated with AI-generated faces. |
| Live face analysis | Supports camera-based facial analysis through the web interface. |
| Liveness detection | Uses facial landmarks and liveness-related cues to support live-face assessment. |
| Anti-spoofing | Supports presentation-attack detection, such as attempts using a photograph or replay. |
| User authentication | Provides account registration, login, and logout. |
| Detection history | Allows users to review previous analysis results. |
| PDF reporting | Generates downloadable analysis reports. |
| Administration | Provides administrative functionality for application management. |

Detection modules address different problems and should not be treated as interchangeable. For example, a live person may appear in a manipulated video, while a genuine photograph can still be used in a presentation attack.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, Vite, HTML, CSS, JavaScript / TypeScript |
| Backend | Python, Flask, Flask-CORS |
| Deep learning | PyTorch, TorchVision, timm |
| Computer vision | OpenCV, MediaPipe |
| Model inference | PyTorch, ONNX Runtime |
| Data processing | NumPy, pandas, scikit-learn |
| Database | SQLite, SQLAlchemy, Alembic / Flask-Migrate |
| Authentication and security libraries | Flask-Login, Flask-WTF, Flask-Limiter, Argon2 |
| Report generation | ReportLab |
| Production server | Gunicorn |
| Deployment | Docker, Railway |
| Version control | Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    U["User / Web Browser"] --> F["React + Vite Frontend"]
    F -->|"HTTPS / REST API"| B["Flask Backend"]
    B --> A["Authentication and Request Validation"]
    A --> D["Detection Engine"]
    D --> I["Image and Video Analysis"]
    D --> S["Synthetic Face Analysis"]
    D --> L["Liveness and Anti-Spoofing"]
    I --> R["Detection Results"]
    S --> R
    L --> R
    R --> F
    B --> DB["SQLite Database"]
    R --> P["PDF Reports"]
    P --> F
    DB --- V["Persistent Storage"]
    P --- V
```

The production deployment serves the frontend and backend through a single public HTTPS domain. The frontend communicates with Flask using API routes under `/api/`. AI inference runs on the backend, while persistent storage is used for application data and selected model assets.

### Detection Workflow

1. The user uploads supported media or uses the camera-based interface.
2. The backend validates the request and prepares the input for analysis.
3. Computer vision and the relevant detection model process the input.
4. The application returns its assessment and associated confidence information where available.
5. Results can be reviewed through detection history or exported as a report.

## AI Models and Datasets

### Model Components

| Component | Implementation |
| --- | --- |
| Deepfake detection | PyTorch-based detection model |
| Synthetic face detection | Separate PyTorch-based synthetic-face model |
| Anti-spoofing | MiniFASNet-based ONNX inference |
| Liveness analysis | MediaPipe face-landmark-based processing |

The models are used as complementary components. Large model weights are managed separately from the public source repository and are not required to be published with the code.

### Dataset Resources

FaceForensics++ was used during the project's dataset preparation and development workflow. It includes original facial videos and manipulated video sequences covering multiple manipulation techniques, such as Deepfakes, Face2Face, FaceSwap, FaceShifter, and NeuralTextures.

The development workflow includes:

- Dataset collection and validation
- Training, validation, and test dataset preparation
- Video frame extraction and face preprocessing
- Model training, checkpoint evaluation, and inference integration

Refer to each dataset's official access conditions, license, and usage restrictions before obtaining or redistributing its data. Raw datasets and private evaluation samples are not included in this README.

### References and Acknowledgments

- [FaceForensics++](https://github.com/ondyari/FaceForensics)
- [Silent-Face Anti-Spoofing](https://github.com/minivision-ai/Silent-Face-Anti-Spoofing)
- [PyTorch](https://pytorch.org/)
- [MediaPipe](https://ai.google.dev/edge/mediapipe)
- [ONNX Runtime](https://onnxruntime.ai/)

External datasets, pretrained components, and libraries remain subject to their respective terms and licenses. The references above do not imply affiliation or endorsement.

## Model Performance and Accuracy

Quantitative performance results should be reported only after evaluation on a documented, held-out test dataset. Verified aggregate metrics are not published in this README at present.

| Metric | Evaluation status |
| --- | --- |
| Accuracy | Not published |
| Precision | Not published |
| Recall | Not published |
| F1-score | Not published |
| ROC-AUC | Not published |
| False acceptance / rejection rates for liveness | Not published |

A reproducible evaluation should report the test dataset, split strategy, model version, classification threshold, class distribution, and hardware. Video-level and image-level metrics should be reported separately. Tests should include unseen manipulation techniques, compression levels, lighting conditions, and representative examples of both authentic and synthetic content.

The deployed application has completed a backend availability check. An API health check confirms that the service responds; it does not establish detection accuracy, fairness, robustness, or security certification.

## Installation Guide

### Prerequisites

- Python 3.12
- Node.js 22 and npm
- Git
- Authorized access to the required model weights
- A webcam for live face and liveness-related features (optional)

### 1. Clone the repository

```bash
git clone https://github.com/Sneha010101/DeepGuard-AI.git
cd DeepGuard-AI
```

### 2. Create and activate a Python virtual environment

**Windows PowerShell**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install backend dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Use a compatible CPU or GPU installation of PyTorch and TorchVision if the selected environment requires a separate installation. Follow the project's dependency versions and the official PyTorch installation guidance.

### 4. Configure the environment and model files

- Follow the repository's configuration definitions and any provided example environment file.
- Configure a unique application secret key using environment variables or a local, ignored environment file.
- Obtain the required model checkpoints and external model components through authorized sources, and place them in the directories expected by the application.
- Do not commit actual environment files, trained model weights, private data, or credentials.
- Use a fresh local database, rather than copying a production or personal database.

To generate a random application secret locally:

```bash
python -c "import secrets; print(secrets.token_hex(48))"
```

Keep the generated value private. Database migrations should be applied using Flask-Migrate according to the application's configuration before using a fresh database.

### 5. Start the backend

From the repository root:

```bash
python backend/app.py
```

The local Flask development server is expected at `http://127.0.0.1:5000`.

### 6. Start the frontend

Open a separate terminal from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open the URL printed by Vite, normally `http://localhost:5173`.

The frontend must use the corresponding local API or development proxy configuration. If the API URL is configurable, follow the repository's configuration instructions rather than hardcoding a production address into local source files.

> The local Flask development server is intended for development only. Use a production WSGI server when hosting the application.

## API Overview

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Check backend availability |
| POST | `/api/detect/image` | Submit an image for detection |
| POST | `/api/detect/video` | Submit a video for detection |

Detection endpoints should be used through the application or with the appropriate authentication and request format defined by its API implementation.

## Deployment

DeepGuard AI is deployed using a Docker-based architecture on Railway. The production container builds and serves the frontend together with the Flask API, using Gunicorn as the production WSGI server. Database migrations and model-integrity checks are performed during deployment startup.

- **Public application:** [Open DeepGuard AI](https://deepguard-security.up.railway.app/)
- **Backend health:** [Check API status](https://deepguard-security.up.railway.app/api/health)

Production credentials, internal infrastructure identifiers, environment values, and storage details are intentionally omitted. Availability is subject to the hosting provider's resource limits and account plan.

## Application Screenshots

Screenshots can be added to this section after reviewing them for sensitive information. Suggested views include:

| View | Suggested content |
| --- | --- |
| Home page | Public landing page and application navigation |
| User dashboard | An anonymized demonstration account |
| Image detection | Result using a public or consented sample |
| Video detection | Result using a public or consented sample |
| Live detection | Non-identifying or consented demonstration |
| Report generation | A redacted example report |

<!-- When reviewed screenshots are available, upload them under docs/screenshots/ and embed them here with descriptive Markdown alt text. Do not include personal email addresses, user records, credentials, private media, or administrative secrets. -->

## Security and Privacy

DeepGuard AI processes potentially sensitive facial imagery and videos. Use only media for which you have appropriate permission, and avoid submitting sensitive information to a public demonstration deployment.

The public repository should exclude:

- Real environment files, passwords, secret keys, API tokens, and SSH keys
- Local or production databases and database backups
- User-uploaded media, reports, and private test samples
- Restricted datasets, large model checkpoints, and external assets that cannot be redistributed
- Private deployment configuration values and infrastructure identifiers
- Virtual environments, dependency directories, and generated build artifacts

Keep secrets in a private environment configuration or a hosting provider's secret-management facility. Review access controls, upload validation, data retention, and dependency vulnerabilities before production use. Rotate any credential that has been exposed. The application is a research and development project, not a certified security or identity-verification product.

## Future Scope

- Evaluate additional manipulation techniques and previously unseen synthetic media.
- Improve cross-dataset generalization and robustness to compression and low-light imagery.
- Optimize inference memory, latency, and resource consumption.
- Expand liveness and presentation-attack evaluation under diverse real-world conditions.
- Add explainability tools to help users interpret detection decisions.
- Improve automated testing, security review, monitoring, and data retention controls.
- Explore privacy-preserving processing and scalable deployment options.

## License and Usage

Review the repository's license and the terms of any third-party datasets, model components, and dependencies before using or redistributing the project. Do not assume that public repository access grants permission to redistribute restricted data or model weights.

---

**DeepGuard AI** | AI · Computer Vision · Cybersecurity · Digital Media Verification

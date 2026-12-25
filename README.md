# DeepGuard AI
## AI-Based Deepfake Detection and Live Face Verification System

DeepGuard AI is an AI-powered digital authenticity and
cybersecurity platform designed to identify potentially
manipulated images, videos, and AI-generated faces.

The system combines deep learning, live face verification,
anti-spoofing, role-based access control, and security monitoring
within a web-based application.

## Project Objectives

- Detect potentially manipulated images and videos.
- Identify AI-generated facial images.
- Perform live face verification using gesture challenges.
- Reduce photographic and video replay spoofing risks.
- Maintain detection and verification history.
- Generate PDF analysis reports.
- Provide centralized administration and security monitoring.

## Key Features

### User Module

- User registration and authentication
- Image deepfake detection
- Video deepfake detection
- AI-generated face detection
- Live face verification
- Seven gesture challenges
- Detection history
- Verification history
- PDF report generation and download
- Change password
- Email OTP-based password recovery

### Administrator Module

- Administrator authentication
- Administrator dashboard
- User management
- Account blocking and deactivation
- AI detection monitoring
- Live verification monitoring
- Report management
- Advanced analytics
- Login activity monitoring
- Audit logs
- Database backup and verification
- Administrator account recovery

## AI Models

| Model | Purpose |
|---|---|
| Xception | Image and video deepfake detection |
| EfficientNet-B0 | AI-generated face detection |
| Silent-Face Anti-Spoofing | Presentation attack detection |
| MiniFASNet V2 | Anti-spoofing inference |
| MediaPipe Face Landmarker | Facial landmarks and gesture verification |

## Technologies Used

### Frontend

- React.js
- Vite
- JavaScript
- HTML5
- CSS3
- Tailwind CSS
- Lucide Icons
- Recharts

### Backend

- Python 3.12
- Flask
- Flask-Login
- Flask-SQLAlchemy
- Flask-Migrate
- Flask-Limiter
- Flask-WTF

### Artificial Intelligence

- PyTorch
- Torchvision
- OpenCV
- MediaPipe
- ONNX Runtime
- TIMM
- NumPy
- Scikit-learn

### Database

- SQLite
- SQLAlchemy ORM
- Alembic migrations

### Additional Technologies

- Argon2 password hashing
- Gmail SMTP
- ReportLab PDF generation
- Git and GitHub

## System Architecture

```mermaid
flowchart TD
    A[User / Administrator] --> B[React Frontend]
    B --> C[Flask REST API]
    C --> D[Authentication and Security]
    C --> E[AI Detection Engine]
    C --> F[Live Face Verification]
    C --> G[PDF Report Service]
    D --> H[(SQLite Database)]
    E --> H
    F --> H
    G --> H
```

## Project Structure

```text
Deepfake-Detection-System/
├── backend/
│   ├── anti_spoofing/
│   ├── liveness/
│   ├── app.py
│   ├── auth.py
│   ├── admin_routes.py
│   ├── password_routes.py
│   └── models.py
├── frontend/
│   ├── public/
│   ├── src/
│   └── package.json
├── migrations/
├── preprocessing/
├── database_manager.py
├── download.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

The dataset, private database, trained model weights,
third-party model dependencies, generated reports and
uploaded media are maintained separately.

## Required Model Files

The following model assets are required for full AI
functionality:

```text
model/
├── improved_best_model.pth
├── anti_spoofing/
│   └── minifasnet_v2.onnx
├── liveness/
│   └── face_landmarker.task
└── synthetic/
    └── synthetic_best_model.pth

external_models_clean/
└── Silent-Face-Anti-Spoofing-master/
```

The trained weights and external model assets are not
included in this repository. Obtain the required assets
separately from authorized sources, respecting their
respective licenses and terms of use.

## Installation

### Prerequisites

- Python 3.12
- Node.js and npm
- Git
- Webcam
- Required AI model files

### Create Python Environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Install Python Dependencies

```powershell
python -m pip install -r requirements.txt
```

The requirements file records the local development
environment. PyTorch CPU dependencies may require
installation through the official PyTorch package index.

Fresh-environment installation should be verified before
deployment.

### Environment Configuration

Copy the sample environment file:

```powershell
Copy-Item .env.example .env
```

Generate a secure random Flask secret key:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Configure the generated secret key and your own SMTP
credentials in the local `.env` file.

Never commit the actual `.env` file.

### Start Backend

After configuring the models and initializing the
application database:

```powershell
python backend/app.py
```

Backend URL:

http://127.0.0.1:5000

### Start Frontend

Open another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Frontend URL:

http://localhost:5173

### Production Frontend Build

```powershell
npm run build
```

## Application Routes

| Page | Route |
|---|---|
| Home | / |
| User Login | /login |
| User Registration | /signup |
| Forgot Password | /forgot-password |
| User Dashboard | /user/dashboard |
| Admin Login | /admin/login |
| Admin Dashboard | /admin/dashboard |
| Backend Health Check | /api/health |

## Security Features

- Argon2 password hashing
- Role-based access control
- CSRF protection
- API rate limiting
- Session management and revocation
- Email OTP password recovery
- Administrator recovery
- Login activity tracking
- Administrative audit logs
- Database backups
- Server-side liveness access checks

## Dataset

FaceForensics++ was used as part of the image and video
deepfake detection training and evaluation workflow.

The preprocessing pipeline includes:

- Dataset verification
- Dataset splitting
- Video frame extraction
- Facial region extraction

Dataset redistribution is subject to its original
terms and conditions.

## Model Evaluation

The retained Xception model was evaluated on 4,153
cropped test frames.

| Metric | Result |
|---|---:|
| Correct classification | 66.24% |
| Balanced accuracy measure | 63.68% |
| Uncertain predictions | 19.14% |
| Incorrect predictions | 14.62% |

These results apply to the specific evaluation dataset
and decision thresholds. They do not guarantee equivalent
performance on unseen real-world media.

## Limitations

- AI-based predictions are not definitive proof of authenticity.
- Detection performance depends on image and video quality.
- Unseen manipulation techniques may reduce accuracy.
- Live face verification does not establish a person's identity.
- Anti-spoofing may not detect every presentation attack.
- Independent evaluation of the synthetic face model remains necessary.
- Comprehensive production security auditing remains necessary.

## Future Scope

- Improved deepfake detection accuracy
- Audio deepfake detection
- Multimodal detection
- Explainable AI visualizations
- Cloud deployment
- Improved independent model evaluation

## Developer

Sneha Deepak Panchal

MCA Student | Artificial Intelligence and Cybersecurity

## Disclaimer

DeepGuard AI is an academic and research-oriented project.
Its predictions should be used as supporting indicators,
not as definitive forensic, legal, or identity evidence.
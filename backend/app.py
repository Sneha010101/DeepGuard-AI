from flask_migrate import Migrate

from flask import Flask, jsonify, request
from flask_cors import CORS

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from PIL import Image, UnidentifiedImageError
from dual_detector import detect_image

from config import Config
from extensions import db, login_manager, csrf, limiter
from models import User
from session_security import validate_user_session
from sqlalchemy import event
from auth import auth_bp
from admin_routes import admin_bp
from password_routes import password_bp
from liveness_routes import liveness_bp
from flask_login import login_required, current_user
from history_service import save_detection, safe_filename
from history_routes import history_bp
from report_routes import report_bp
from analytics_routes import analytics_bp
from backup_routes import backup_bp
from recovery_routes import recovery_bp
from flask_wtf.csrf import CSRFError

app = Flask(__name__)

app.config.from_object(Config)

db.init_app(app)

# Enable SQLite foreign key enforcement
with app.app_context():

    @event.listens_for(db.engine, "connect")
    def enable_foreign_keys(connection, record):

        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


migrate = Migrate(app, db, render_as_batch=True)

login_manager.init_app(app)

csrf.init_app(app)

limiter.init_app(app)

app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(password_bp)

app.register_blueprint(liveness_bp)
app.register_blueprint(history_bp)
app.register_blueprint(report_bp)
app.register_blueprint(analytics_bp)
app.register_blueprint(backup_bp)
app.register_blueprint(recovery_bp)

@login_manager.user_loader
def load_user(user_id):

    return validate_user_session(user_id)


@login_manager.unauthorized_handler
def unauthorized():

    return jsonify({
        "status": "error",
        "message": "Authentication required"
    }), 401


@app.errorhandler(CSRFError)
def csrf_error(error):

    return jsonify({
        "status": "error",
        "message": "Invalid or expired security token"
    }), 400


@app.errorhandler(429)
def rate_limit_error(error):

    return jsonify({
        "status": "error",
        "message": "Too many requests. Please try again later."
    }), 429

CORS(
    app,
    origins=["http://localhost:5173"],
    supports_credentials=True,
    allow_headers=["Content-Type", "X-CSRFToken"],
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
)

# Maximum request size: 100 MB
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp"
}

ALLOWED_VIDEO_EXTENSIONS = {
    ".mp4", ".avi", ".mov", ".mkv"
}

inference_lock = Lock()


# ==============================
# HOME API
# ==============================

@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "project": "AI-Based Deepfake and Synthetic Face Detection System",
        "status": "Backend is running",
        "version": "1.0",
        "models": [
            "Xception",
            "EfficientNet-B0"
        ]
    })


# ==============================
# HEALTH API
# ==============================

@app.route("/api/health", methods=["GET"])
def health():

    return jsonify({
        "status": "success",
        "server": "online",
        "message": "Flask API is working"
    })


# ==============================
# IMAGE DETECTION API
# ==============================

@app.route("/api/detect/image", methods=["POST"])
@login_required
@limiter.limit("10 per minute")
def image_detection():

    if "image" not in request.files:

        return jsonify({
            "status": "error",
            "message": "No image uploaded"
        }), 400

    file = request.files["image"]

    mode = request.form.get("mode", "both")

    if mode not in ["deepfake", "synthetic", "both"]:

        return jsonify({
            "status": "error",
            "message": "Invalid detection mode"
        }), 400

    if not file.filename:

        return jsonify({
            "status": "error",
            "message": "No file selected"
        }), 400

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:

        return jsonify({
            "status": "error",
            "message": "Unsupported image format"
        }), 400

    try:

        with TemporaryDirectory() as temp_dir:

            image_path = (
                Path(temp_dir) / f"input{extension}"
            )

            file.save(str(image_path))

            # Maximum image size: 10 MB
            if image_path.stat().st_size > 10 * 1024 * 1024:

                return jsonify({
                    "status": "error",
                    "message": "Maximum image size is 10 MB"
                }), 413

            # Validate uploaded image
            try:

                with Image.open(image_path) as img:

                    if img.width * img.height > 25000000:

                        return jsonify({
                            "status": "error",
                            "message": "Image dimensions too large"
                        }), 400

                    img.verify()

            except (
                UnidentifiedImageError,
                OSError,
                Image.DecompressionBombError
            ):

                return jsonify({
                    "status": "error",
                    "message": "Invalid or damaged image"
                }), 400

            # Run AI models
            with inference_lock:

                result = detect_image(
                    image_path,
                    mode=mode
                )

            result["image"] = safe_filename(file.filename)

            history_id = save_detection(
                current_user.id,
                "image_" + mode,
                file.filename,
                result
            )

            result["history_id"] = history_id

            return jsonify({
                "status": "success",
                "result": result
            })

    except Exception:

        app.logger.exception("Image detection failed")

        return jsonify({
            "status": "error",
            "message": "Image detection failed"
        }), 500


# ==============================
# VIDEO DETECTION API
# ==============================

@app.route("/api/detect/video", methods=["POST"])
@login_required
@limiter.limit("3 per minute")
def video_detection():

    if "video" not in request.files:

        return jsonify({
            "status": "error",
            "message": "No video uploaded"
        }), 400

    file = request.files["video"]

    if not file.filename:

        return jsonify({
            "status": "error",
            "message": "No video selected"
        }), 400

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_VIDEO_EXTENSIONS:

        return jsonify({
            "status": "error",
            "message": "Unsupported video format"
        }), 400

    try:

        from video_detector import predict_video

        with TemporaryDirectory() as temp_dir:

            video_path = (
                Path(temp_dir) / f"input{extension}"
            )

            file.save(str(video_path))

            if video_path.stat().st_size == 0:

                return jsonify({
                    "status": "error",
                    "message": "Uploaded video is empty"
                }), 400

            # Run video detection
            with inference_lock:

                result = predict_video(video_path)

            result["video"] = safe_filename(file.filename)

            history_id = save_detection(
                current_user.id,
                "video",
                file.filename,
                result
            )

            result["history_id"] = history_id
            result["model"] = "Xception"

            result["notice"] = (
                "Experimental prediction, "
                "not proof of authenticity."
            )

            return jsonify({
                "status": "success",
                "result": result
            })

    except Exception:

        app.logger.exception("Video detection failed")

        return jsonify({
            "status": "error",
            "message": "Unable to analyze video"
        }), 500


# ==============================
# FILE SIZE ERROR HANDLER
# ==============================

@app.after_request
def add_security_headers(response):

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["Permissions-Policy"] = (
        "camera=(self), microphone=(), geolocation=()"
    )

    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; "
        "frame-ancestors 'none'; "
        "base-uri 'none'"
    )

    response.headers["Cache-Control"] = "no-store"

    return response

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "status": "error",
        "message": "Maximum request size is 100 MB"
    }), 413


# ==============================
# START FLASK SERVER
# ==============================

if __name__ == "__main__":

    print("\n===== AI DETECTION API SERVER =====")

    print("Server: http://127.0.0.1:5000")

    print("\nAvailable API Endpoints:")

    print("GET  /")
    print("GET  /api/health")
    print("POST /api/detect/image")
    print("POST /api/detect/video")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )

import math
import json

from extensions import db

from models import (
    DetectionHistory,
    VerificationHistory
)


VALID_PREDICTIONS = {
    "REAL",
    "FAKE",
    "UNCERTAIN"
}


def safe_score(value):

    try:

        score = float(value)

        if math.isfinite(score) and 0 <= score <= 100:

            return score

    except (TypeError, ValueError, OverflowError):

        pass

    return None


def safe_filename(filename):

    if not filename:

        return None

    return str(filename).replace(
        "\\", "/"
    ).split("/")[-1][:255]


# =====================================
# EXTRACT CORRECT MODEL SUMMARY
# =====================================

def extract_detection_summary(
    detection_type,
    details
):

    if detection_type == "image_both":

        return "MULTI_MODEL", None

    model_keys = {

        "image_deepfake": (
            "deepfake",
            "deepfake_detection"
        ),

        "image_synthetic": (
            "synthetic",
            "synthetic_detection"
        )

    }

    result = details

    for key in model_keys.get(
        detection_type, ()
    ):

        candidate = details.get(key)

        if (
            isinstance(candidate, dict)
            and candidate.get("prediction")
            in VALID_PREDICTIONS
        ):

            result = candidate

            break

    prediction = result.get(
        "prediction"
    )

    confidence = safe_score(
        result.get("confidence")
    )

    if prediction not in VALID_PREDICTIONS:

        prediction = "UNCERTAIN"
        confidence = None

    return prediction, confidence


# =====================================
# SAVE DETECTION HISTORY
# =====================================

def save_detection(
    user_id,
    detection_type,
    filename,
    result
):

    details = json.loads(
        json.dumps(
            result,
            allow_nan=False
        )
    )

    prediction, confidence = (
        extract_detection_summary(
            detection_type,
            details
        )
    )

    try:

        record = DetectionHistory(

            user_id=int(user_id),

            detection_type=detection_type,

            file_name=safe_filename(
                filename
            ),

            prediction=prediction,

            confidence=confidence,

            analysis_result=details

        )

        db.session.add(record)

        db.session.flush()

        record_id = record.id

        db.session.commit()

        return record_id

    except Exception:

        db.session.rollback()

        raise


# =====================================
# SAVE VERIFICATION HISTORY
# =====================================

def save_verification(
    user_id,
    result
):

    session_id = result.get(
        "session_id"
    )

    if not session_id:

        raise ValueError(
            "Verification session ID missing"
        )

    existing = (
        VerificationHistory.query.filter_by(

            session_id=session_id,

            user_id=int(user_id)

        ).first()
    )

    if existing:

        return existing.id

    allowed_fields = {

        "status",

        "stage",

        "message",

        "total_gestures",

        "gestures_completed",

        "photo_status",

        "video_status",

        "live_score",

        "spoof_score"

    }

    details = {

        key: value

        for key, value in result.items()

        if key in allowed_fields

    }

    details = json.loads(
        json.dumps(
            details,
            allow_nan=False
        )
    )

    try:

        record = VerificationHistory(

            user_id=int(user_id),

            session_id=session_id,

            status=result.get(
                "status", "REJECTED"
            ),

            total_gestures=result.get(
                "total_gestures", 7
            ),

            gestures_completed=result.get(
                "gestures_completed", 0
            ),

            photo_status=result.get(
                "photo_status", "PENDING"
            ),

            video_status=result.get(
                "video_status", "PENDING"
            ),

            live_score=safe_score(
                result.get("live_score")
            ),

            spoof_score=safe_score(
                result.get("spoof_score")
            ),

            result_details=details

        )

        db.session.add(record)

        db.session.flush()

        record_id = record.id

        db.session.commit()

        return record_id

    except Exception:

        db.session.rollback()

        raise
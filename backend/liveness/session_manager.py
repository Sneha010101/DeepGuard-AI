import time
import hashlib
import secrets
import threading

import numpy as np

from .verification_controller import (
    VerificationController,
    FacialLandmarkDetector,
    AntiSpoofEngine
)


class SessionError(Exception):

    def __init__(self, message, status_code=400):

        super().__init__(message)

        self.status_code = status_code


class VerificationSessionManager:

    def __init__(self):

        self.sessions = {}

        self.lock = threading.RLock()

        self.engine = None

        self.session_timeout = 300

        self.max_sessions = 5

        self.max_frames = 4500

        self.min_frame_interval = 0.05

    def get_engine(self):

        if self.engine is None:

            self.engine = AntiSpoofEngine()

        return self.engine

    def close_detector(self, entry):

        detector = entry.get("detector")

        if detector is not None:

            entry["detector"] = None

            detector.close()

    def remove_session(self, session_id):

        entry = self.sessions.pop(
            session_id, None
        )

        if entry is not None:

            self.close_detector(entry)

    def cleanup(self):

        with self.lock:

            now = time.monotonic()

            expired = [

                session_id

                for session_id, entry
                in self.sessions.items()

                if now >= entry["expires_at"]

            ]

            for session_id in expired:

                self.remove_session(session_id)

    def create_session(self, user_id, login_id):

        if not login_id:

            raise SessionError(
                "Invalid login session", 401
            )

        with self.lock:

            self.cleanup()

            # Only one active session per user
            old_sessions = [

                session_id

                for session_id, entry
                in self.sessions.items()

                if entry["user_id"] == str(user_id)

            ]

            for session_id in old_sessions:

                self.remove_session(session_id)

            if len(self.sessions) >= self.max_sessions:

                raise SessionError(
                    "Verification service is busy",
                    503
                )

            engine = self.get_engine()

            controller = VerificationController(
                engine
            )

            detector = FacialLandmarkDetector()

            session_id = controller.session_id

            now = time.monotonic()

            self.sessions[session_id] = {

                "user_id": str(user_id),

                "login_id": login_id,

                "controller": controller,

                "detector": detector,

                "created_at": now,

                "expires_at": (
                    now + self.session_timeout
                ),

                "last_frame_at": None,

                "next_sequence": 1,

                "frame_hashes": set(),

                "frame_token": secrets.token_hex(32),

                "result_consumed": False

            }

            return self.snapshot(
                session_id,
                self.sessions[session_id]
            )

    def get_entry(
        self, user_id, login_id, session_id
    ):

        self.cleanup()

        entry = self.sessions.get(session_id)

        if entry is None:

            raise SessionError(
                "Session not found or expired",
                404
            )

        if (
            entry["user_id"] != str(user_id)
            or entry["login_id"] != login_id
        ):

            raise SessionError(
                "Session not found or expired",
                404
            )

        return entry

    def snapshot(self, session_id, entry):

        controller = entry["controller"]

        result = controller.get_result()

        challenge = (
            controller.gesture_verifier
            .current_challenge
        )

        result["session_id"] = session_id

        result["expires_in"] = max(
            0,
            int(
                entry["expires_at"]
                - time.monotonic()
            )
        )

        result["next_sequence"] = (
            entry["next_sequence"]
        )

        result["current_challenge"] = None

        if (
            controller.stage == "GESTURES"
            and controller.status == "RUNNING"
            and challenge is not None
        ):

            result["current_challenge"] = {

                "type": challenge["type"],

                "instruction": challenge["instruction"],

                "number": (
                    controller.gesture_verifier
                    .current_index + 1
                ),

                "remaining_time": round(
                    controller.gesture_verifier
                    .remaining_time,
                    2
                )

            }

        result["frame_token"] = (

            entry["frame_token"]

            if controller.status == "RUNNING"

            else None

        )

        return result

    def submit_frame(
        self,
        user_id,
        login_id,
        session_id,
        sequence,
        frame_token,
        frame
    ):

        with self.lock:

            entry = self.get_entry(
                user_id,
                login_id,
                session_id
            )

            controller = entry["controller"]

            if controller.status != "RUNNING":

                raise SessionError(
                    "Verification already finished",
                    409
                )

            if (
                type(sequence) is not int
                or sequence != entry["next_sequence"]
            ):

                raise SessionError(
                    "Invalid frame sequence",
                    409
                )

            if (
                not isinstance(frame_token, str)
                or not secrets.compare_digest(
                    frame_token,
                    entry["frame_token"]
                )
            ):

                raise SessionError(
                    "Invalid or reused frame token",
                    409
                )

            if (
                not isinstance(frame, np.ndarray)
                or frame.ndim != 3
                or frame.shape[2] != 3
                or frame.dtype != np.uint8
                or frame.size == 0
            ):

                raise SessionError(
                    "Invalid camera frame"
                )

            height, width = frame.shape[:2]

            if (
                width < 160
                or height < 120
                or width > 1280
                or height > 720
            ):

                raise SessionError(
                    "Invalid frame dimensions"
                )

            now = time.monotonic()

            last_frame_at = entry["last_frame_at"]

            if (
                last_frame_at is not None
                and now - last_frame_at
                < self.min_frame_interval
            ):

                raise SessionError(
                    "Frames submitted too quickly",
                    429
                )

            if sequence > self.max_frames:

                controller.fail(
                    "Maximum frame limit reached"
                )

                self.close_detector(entry)

                return self.snapshot(
                    session_id, entry
                )

            frame_hash = hashlib.sha256(
                frame.tobytes()
            ).hexdigest()

            if frame_hash in entry["frame_hashes"]:

                controller.fail(
                    "Duplicate camera frame detected"
                )

                self.close_detector(entry)

                return self.snapshot(
                    session_id, entry
                )

            entry["frame_hashes"].add(frame_hash)

            entry["last_frame_at"] = now

            entry["next_sequence"] += 1

            entry["frame_token"] = (
                secrets.token_hex(32)
            )

            try:

                landmarks = entry["detector"].detect(
                    frame
                )

                controller.update(
                    frame,
                    landmarks
                )

            except Exception:

                controller.fail(
                    "Verification analysis failed"
                )

            if time.monotonic() >= entry["expires_at"]:

                self.remove_session(session_id)

                raise SessionError(
                    "Verification session expired",
                    410
                )

            if controller.status != "RUNNING":

                self.close_detector(entry)

            return self.snapshot(
                session_id, entry
            )

    def get_status(
        self, user_id, login_id, session_id
    ):

        with self.lock:

            entry = self.get_entry(
                user_id,
                login_id,
                session_id
            )

            return self.snapshot(
                session_id, entry
            )

    def cancel_session(
        self, user_id, login_id, session_id
    ):

        with self.lock:

            entry = self.get_entry(
                user_id,
                login_id,
                session_id
            )

            entry["controller"].fail(
                "Verification cancelled"
            )

            self.remove_session(session_id)

            return {
                "status": "CANCELLED"
            }

    def consume_result(
        self, user_id, login_id, session_id,
        save_callback=None
    ):

        with self.lock:

            entry = self.get_entry(
                user_id,
                login_id,
                session_id
            )

            controller = entry["controller"]

            if controller.status != "VERIFIED":

                raise SessionError(
                    "Verification not completed",
                    409
                )

            if entry["result_consumed"]:

                raise SessionError(
                    "Verification result already used",
                    409
                )

            result = controller.get_result()

            if save_callback is not None:

                result["history_id"] = save_callback(
                    result
                )

            entry["result_consumed"] = True

            return result

    def revoke_login(self, user_id, login_id):

        with self.lock:

            matching = [

                session_id

                for session_id, entry
                in self.sessions.items()

                if (
                    entry["user_id"] == str(user_id)
                    and entry["login_id"] == login_id
                )

            ]

            for session_id in matching:

                self.remove_session(session_id)


session_manager = VerificationSessionManager()
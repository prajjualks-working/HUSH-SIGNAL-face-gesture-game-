"""
face_controls.py — webcam head-gesture control, built INTO the game.

    Head up / down / left / right  ->  the four arrow actions (held)
    Open mouth                     ->  "z"      (one deliberate press)
    Blink (both eyes)              ->  "space"  (one deliberate press)

How it works:
  * A background thread owns the webcam (OpenCV) and runs MediaPipe
    Face Mesh / Face Landmarker landmark detection, so the Pygame loop
    never waits on the camera and holds a smooth 60 FPS.
  * Head pose = nose position relative to the eye line, normalised by
    inter-eye distance, compared against an auto-calibrated neutral
    pose (look at the screen for ~1.5s after launch). Holding your
    head turned = holding the key; the game polls `held_actions()`.
  * Mouth-open and blink are edge-triggered presses with re-arm
    hysteresis + cooldowns, so holding your mouth open never
    machine-guns the Hush Tractor, and one blink = one shield.
  * The preview frame is mirrored, so turning your head left moves
    the ship left, like looking into a mirror.

Fallback: if OpenCV, MediaPipe, the model file or the webcam itself
is unavailable, `enabled` stays False and the keyboard works exactly
as before. Disable on purpose with the HUSH_NO_CAMERA=1 environment
variable or the --no-camera flag. Thresholds live in config.py.
"""
import math
import os
import queue
import threading
import time

from config import (BLINK_EAR_THRESHOLD, CAMERA_ENABLED, CAMERA_INDEX,
                    HEAD_PITCH_THRESHOLD, HEAD_YAW_THRESHOLD,
                    MOUTH_OPEN_RATIO)

# Face Mesh landmark indices (identical in solutions + Tasks topology)
_NOSE = 1
_EYE_A = (33, 160, 158, 133, 153, 144)    # outer, up1, up2, inner, low1, low2
_EYE_B = (362, 385, 387, 263, 373, 380)
_LIP_TOP, _LIP_BOTTOM = 13, 14
_MOUTH_L, _MOUTH_R = 78, 308

_CALIB_FRAMES = 40          # ~1.5s of looking at the screen
_MOUTH_REARM = 0.20         # mouth must close below this to re-arm
_BLINK_REARM = 0.235        # eyes must reopen above this to re-arm
_ACTION_COOLDOWN = 0.8      # seconds between mouth/blink presses


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _eye_aspect_ratio(p, idx):
    outer, up1, up2, inner, low1, low2 = (p[i] for i in idx)
    return (_dist(up1, low2) + _dist(up2, low1)) / (2.0 * max(_dist(outer, inner), 1e-6))


def pose_ratios(points):
    """(yaw, pitch, mouth_ratio, ear) from pixel-space landmarks."""
    nose = points[_NOSE]
    eye_mid = ((points[33][0] + points[263][0]) / 2, (points[33][1] + points[263][1]) / 2)
    scale = max(_dist(points[33], points[263]), 1e-6)
    yaw = (nose[0] - eye_mid[0]) / scale
    pitch = (nose[1] - eye_mid[1]) / scale
    mouth = _dist(points[_LIP_TOP], points[_LIP_BOTTOM]) / max(_dist(points[_MOUTH_L], points[_MOUTH_R]), 1e-6)
    ear = (_eye_aspect_ratio(points, _EYE_A) + _eye_aspect_ratio(points, _EYE_B)) / 2.0
    return yaw, pitch, mouth, ear


class FaceGestureController:
    def __init__(self):
        self.enabled = False            # True only while the camera runs
        self.face_seen = False
        self.status = "keyboard control (camera off)"
        self._held = set()
        self._lock = threading.Lock()
        self._events = queue.Queue()
        self._thread = None
        self._stop = threading.Event()
        self._preview = None            # latest small RGB frame (numpy)
        self._preview_count = 0
        self._preview_surface = None
        self._preview_surface_count = -1
        # gesture state (also driven directly by check_combined.py tests)
        self.calibrated = False
        self.neutral = (0.0, 0.85)
        self._calib_samples = []
        self._mouth_armed = True
        self._blink_armed = True
        self._last_z = 0.0
        self._last_space = 0.0

    # ------------------------------------------------------------ gestures
    def process_ratios(self, yaw, pitch, mouth_ratio, ear, now=None):
        """Fold one frame of measurements into held keys + press events.
        Pure enough to unit-test without a camera."""
        now = time.monotonic() if now is None else now
        if not self.calibrated:
            self._calib_samples.append((yaw, pitch))
            if len(self._calib_samples) >= _CALIB_FRAMES:
                n = len(self._calib_samples)
                self.neutral = (sum(s[0] for s in self._calib_samples) / n,
                                sum(s[1] for s in self._calib_samples) / n)
                self.calibrated = True
                self.status = "face control live"
            return set()
        dx = yaw - self.neutral[0]
        dy = pitch - self.neutral[1]
        held = set()
        if dx < -HEAD_YAW_THRESHOLD:
            held.add("left")
        elif dx > HEAD_YAW_THRESHOLD:
            held.add("right")
        if dy < -HEAD_PITCH_THRESHOLD:
            held.add("up")
        elif dy > HEAD_PITCH_THRESHOLD:
            held.add("down")
        if not held:  # slow drift re-centring while you sit neutral
            self.neutral = (self.neutral[0] + dx * 0.01, self.neutral[1] + dy * 0.01)
        # open mouth -> Z (edge-triggered, re-arms when mouth closes)
        if mouth_ratio > MOUTH_OPEN_RATIO:
            if self._mouth_armed and now - self._last_z > _ACTION_COOLDOWN:
                self._events.put("z")
                self._last_z = now
                self._mouth_armed = False
        elif mouth_ratio < _MOUTH_REARM:
            self._mouth_armed = True
        # blink -> Space (suppressed while nodding down, which also
        # lowers the eye aspect ratio — a nod must never fire the shield)
        if ear < BLINK_EAR_THRESHOLD:
            if self._blink_armed and dy <= HEAD_PITCH_THRESHOLD \
                    and now - self._last_space > _ACTION_COOLDOWN:
                self._events.put("space")
                self._last_space = now
                self._blink_armed = False
        elif ear > _BLINK_REARM:
            self._blink_armed = True
        with self._lock:
            self._held = held
        return held

    def held_actions(self):
        with self._lock:
            return set(self._held)

    def pop_actions(self):
        out = []
        while True:
            try:
                out.append(self._events.get_nowait())
            except queue.Empty:
                return out

    # -------------------------------------------------------------- camera
    def start(self):
        if not CAMERA_ENABLED or os.environ.get("HUSH_NO_CAMERA"):
            self.status = "keyboard control (camera disabled)"
            return False
        if self._thread is not None:
            return self.enabled
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="face-control", daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.5)
            self._thread = None

    def _set_unavailable(self, why):
        self.enabled = False
        self.status = "keyboard control (%s)" % why
        with self._lock:
            self._held = set()

    def _make_detector(self, cv2):
        """Return detect(rgb_frame)->points|None, for either MediaPipe API."""
        try:  # legacy API (mediapipe < 1.0): solutions.face_mesh
            import mediapipe as mp
            mesh = mp.solutions.face_mesh.FaceMesh(
                max_num_faces=1, refine_landmarks=True,
                min_detection_confidence=0.5, min_tracking_confidence=0.5)

            def detect_solutions(rgb):
                res = mesh.process(rgb)
                if not res.multi_face_landmarks:
                    return None
                h, w = rgb.shape[:2]
                return [(lm.x * w, lm.y * h) for lm in res.multi_face_landmarks[0].landmark]
            return detect_solutions
        except Exception:
            pass
        # current API (mediapipe >= 1.0): Tasks FaceLandmarker + model file
        import mediapipe as mp
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision
        model = os.environ.get("HUSH_FACE_MODEL") or os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "assets", "models", "face_landmarker.task")
        if not os.path.exists(model):
            raise RuntimeError("face model missing: %s" % model)
        landmarker = vision.FaceLandmarker.create_from_options(
            vision.FaceLandmarkerOptions(
                base_options=mp_python.BaseOptions(model_asset_path=model),
                running_mode=vision.RunningMode.IMAGE, num_faces=1))

        def detect_tasks(rgb):
            res = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
            if not res.face_landmarks:
                return None
            h, w = rgb.shape[:2]
            return [(lm.x * w, lm.y * h) for lm in res.face_landmarks[0]]
        return detect_tasks

    def _run(self):
        try:
            import cv2
        except Exception:
            return self._set_unavailable("opencv not installed")
        try:
            detect = self._make_detector(cv2)
        except Exception:
            return self._set_unavailable("mediapipe/model unavailable")
        cap = cv2.VideoCapture(CAMERA_INDEX)
        if not cap.isOpened():
            return self._set_unavailable("no webcam found")
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.enabled = True
        self.status = "calibrating - look at the screen"
        try:
            while not self._stop.is_set():
                ok, frame = cap.read()
                if not ok:
                    time.sleep(0.03)
                    continue
                frame = cv2.flip(frame, 1)          # mirror view
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                points = detect(rgb)
                self.face_seen = points is not None
                if points is not None:
                    self.process_ratios(*pose_ratios(points))
                    if self.status.startswith("no face"):
                        self.status = "face control live" if self.calibrated \
                            else "calibrating - look at the screen"
                else:
                    with self._lock:
                        self._held = set()
                    self.status = "no face seen - keyboard still works"
                small = cv2.resize(frame, (176, 132))
                self._preview = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                self._preview_count += 1
        finally:
            cap.release()
            self.enabled = False

    # -------------------------------------------------------------- preview
    def preview_surface(self):
        """Latest camera frame as a small pygame Surface (or None)."""
        if self._preview is None:
            return None
        if self._preview_surface_count == self._preview_count and self._preview_surface:
            return self._preview_surface
        try:
            import numpy as np
            import pygame
            surf = pygame.surfarray.make_surface(
                np.ascontiguousarray(self._preview.transpose(1, 0, 2)))
            self._preview_surface = surf
            self._preview_surface_count = self._preview_count
            return surf
        except Exception:
            return None

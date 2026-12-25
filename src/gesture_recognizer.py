from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

import numpy as np


@dataclass
class GestureResult:
    """Output of the Week 2 recognition pipeline for a single frame."""

    gesture: str = "NONE"          # Confirmed gesture ("PINCH", "OPEN_PALM", "PEACE_SIGN", "POINTING", "THUMBS_UP", "NONE")
    candidate: str = "NONE"        # Currently building gesture during CONFIRMING state
    state: str = "IDLE"            # "IDLE", "CONFIRMING", or "CONFIRMED"
    confidence: float = 0.0        # 0.0 to 1.0 geometric confidence
    confirm_progress: float = 0.0  # 0.0 to 1.0 confirmation progress bar value
    just_triggered: bool = False   # True only on the exact frame a gesture becomes CONFIRMED
    smoothed_pts: Optional[np.ndarray] = None  # (21, 2) smoothed pixel coordinates
    metrics: Dict[str, float] = field(default_factory=dict)


def angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Return the angle ABC in degrees at vertex b."""
    v1 = a - b
    v2 = c - b
    n1 = float(np.linalg.norm(v1))
    n2 = float(np.linalg.norm(v2))
    if n1 < 1e-6 or n2 < 1e-6:
        return 0.0
    cos_theta = float(np.dot(v1, v2) / (n1 * n2))
    cos_theta = float(np.clip(cos_theta, -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_theta)))


def _score_above(value: float, threshold: float, span: float) -> float:
    """Map value >= threshold into [0.5, 1.0] smoothly."""
    return float(np.clip(0.5 + 0.5 * (value - threshold) / max(span, 1e-6), 0.0, 1.0))


def _score_below(value: float, threshold: float, span: float) -> float:
    """Map value <= threshold into [0.5, 1.0] smoothly."""
    return float(np.clip(0.5 + 0.5 * (threshold - value) / max(span, 1e-6), 0.0, 1.0))


class AdaptiveLandmarkSmoother:
    """Velocity-aware EMA smoother for 21 hand landmarks in pixel coordinates."""

    def __init__(
        self,
        min_alpha: float = 0.25,
        max_alpha: float = 0.80,
        low_motion: float = 0.015,
        high_motion: float = 0.12,
        reset_after_missed: int = 8,
    ) -> None:
        self.min_alpha = min_alpha
        self.max_alpha = max_alpha
        self.low_motion = low_motion
        self.high_motion = high_motion
        self.reset_after_missed = reset_after_missed
        self._prev: Optional[np.ndarray] = None
        self._missed_frames = 0

    def update(self, raw_pts: np.ndarray) -> np.ndarray:
        self._missed_frames = 0
        if self._prev is None:
            self._prev = raw_pts.copy()
            return self._prev.copy()

        palm_scale = float(np.linalg.norm(raw_pts[9] - raw_pts[0]))
        mean_disp = float(np.mean(np.linalg.norm(raw_pts - self._prev, axis=1)))
        norm_motion = mean_disp / max(palm_scale, 1.0)

        t = float(
            np.clip(
                (norm_motion - self.low_motion)
                / max(self.high_motion - self.low_motion, 1e-6),
                0.0,
                1.0,
            )
        )
        alpha = self.min_alpha + t * (self.max_alpha - self.min_alpha)
        self._prev = alpha * raw_pts + (1.0 - alpha) * self._prev
        return self._prev.copy()

    def mark_missing(self) -> None:
        self._missed_frames += 1
        if self._missed_frames >= self.reset_after_missed:
            self._prev = None


class GeometricGestureClassifier:
    """Rule-based classifier for Pinch, Open Palm, Peace Sign, Pointing, and Thumbs Up."""

    def classify(
        self, pts: np.ndarray, was_pinching: bool = False
    ) -> Tuple[str, float, Dict[str, float]]:
        if pts.shape[0] < 21:
            return "NONE", 0.0, {}

        wrist = pts[0]
        palm_scale = float(np.linalg.norm(pts[9] - wrist))
        if palm_scale < 1e-3:
            return "NONE", 0.0, {}

        # Finger angles at PIP (and IP for thumb)
        angles = {
            "thumb": angle_deg(pts[2], pts[3], pts[4]),
            "index": angle_deg(pts[5], pts[6], pts[8]),
            "middle": angle_deg(pts[9], pts[10], pts[12]),
            "ring": angle_deg(pts[13], pts[14], pts[16]),
            "pinky": angle_deg(pts[17], pts[18], pts[20]),
        }

        # Guard against foreshortened/tilted hands: extended tips should be farther from wrist than PIP
        tip_farther = {
            "index": np.linalg.norm(pts[8] - wrist) > np.linalg.norm(pts[6] - wrist) * 1.05,
            "middle": np.linalg.norm(pts[12] - wrist) > np.linalg.norm(pts[10] - wrist) * 1.05,
            "ring": np.linalg.norm(pts[16] - wrist) > np.linalg.norm(pts[14] - wrist) * 1.05,
            "pinky": np.linalg.norm(pts[20] - wrist) > np.linalg.norm(pts[18] - wrist) * 1.05,
        }

        pinch_ratio = float(np.linalg.norm(pts[4] - pts[8]) / palm_scale)
        v_spread = float(np.linalg.norm(pts[8] - pts[12]) / palm_scale)
        thumb_spread = float(np.linalg.norm(pts[4] - pts[5]) / palm_scale)

        # Upward alignment of thumb (image y increases downward, so MCP.y - TIP.y > 0 means pointing up)
        thumb_len = float(np.linalg.norm(pts[4] - pts[2]))
        thumb_up_ratio = float((pts[2][1] - pts[4][1]) / max(thumb_len, 1e-6))

        metrics = {
            "palm_scale": palm_scale,
            "pinch_ratio": pinch_ratio,
            "v_spread": v_spread,
            "thumb_spread": thumb_spread,
            "thumb_up_ratio": thumb_up_ratio,
            "index_angle": angles["index"],
            "middle_angle": angles["middle"],
        }

        # 1. PINCH (checked first with hysteresis for stable grab/hold)
        pinch_thresh = 0.35 if was_pinching else 0.27
        if pinch_ratio < pinch_thresh:
            conf = _score_below(pinch_ratio, pinch_thresh, span=0.14)
            return "PINCH", conf, metrics

        # 2. OPEN PALM
        if (
            angles["index"] > 150.0 and tip_farther["index"]
            and angles["middle"] > 150.0 and tip_farther["middle"]
            and angles["ring"] > 150.0 and tip_farther["ring"]
            and angles["pinky"] > 150.0 and tip_farther["pinky"]
            and angles["thumb"] > 140.0
            and thumb_spread > 0.32
            and pinch_ratio > 0.38
        ):
            scores = [
                _score_above(angles["index"], 150.0, 25.0),
                _score_above(angles["middle"], 150.0, 25.0),
                _score_above(angles["ring"], 150.0, 25.0),
                _score_above(angles["pinky"], 150.0, 25.0),
                _score_above(angles["thumb"], 140.0, 30.0),
                _score_above(thumb_spread, 0.32, 0.25),
            ]
            return "OPEN_PALM", float(np.mean(scores)), metrics

        # 3. PEACE SIGN
        if (
            angles["index"] > 150.0 and tip_farther["index"]
            and angles["middle"] > 150.0 and tip_farther["middle"]
            and angles["ring"] < 115.0
            and angles["pinky"] < 115.0
            and v_spread > 0.20
            and pinch_ratio > 0.36
        ):
            scores = [
                _score_above(angles["index"], 150.0, 25.0),
                _score_above(angles["middle"], 150.0, 25.0),
                _score_below(angles["ring"], 115.0, 45.0),
                _score_below(angles["pinky"], 115.0, 45.0),
                _score_above(v_spread, 0.20, 0.20),
            ]
            return "PEACE_SIGN", float(np.mean(scores)), metrics

        # 4. POINTING
        if (
            angles["index"] > 155.0 and tip_farther["index"]
            and angles["middle"] < 115.0
            and angles["ring"] < 115.0
            and angles["pinky"] < 115.0
            and pinch_ratio > 0.36
        ):
            scores = [
                _score_above(angles["index"], 155.0, 20.0),
                _score_below(angles["middle"], 115.0, 45.0),
                _score_below(angles["ring"], 115.0, 45.0),
                _score_below(angles["pinky"], 115.0, 45.0),
            ]
            return "POINTING", float(np.mean(scores)), metrics

        # 5. THUMBS UP
        if (
            angles["thumb"] > 145.0
            and thumb_up_ratio > 0.70
            and pts[4][1] < pts[3][1] < pts[2][1]
            and pts[4][1] < pts[5][1]
            and thumb_spread > 0.35
            and angles["index"] < 120.0
            and angles["middle"] < 120.0
            and angles["ring"] < 120.0
            and angles["pinky"] < 120.0
            and pinch_ratio > 0.36
        ):
            scores = [
                _score_above(angles["thumb"], 145.0, 25.0),
                _score_above(thumb_up_ratio, 0.70, 0.25),
                _score_above(thumb_spread, 0.35, 0.25),
                _score_below(angles["index"], 120.0, 45.0),
                _score_below(angles["middle"], 120.0, 45.0),
                _score_below(angles["ring"], 120.0, 45.0),
                _score_below(angles["pinky"], 120.0, 45.0),
            ]
            return "THUMBS_UP", float(np.mean(scores)), metrics

        return "NONE", 0.0, metrics


class GestureDebouncer:
    """State-confirmation and debounce filter to eliminate gesture flicker."""

    def __init__(
        self,
        confirm_frames: int = 5,
        release_frames: int = 4,
        min_confidence: float = 0.55,
    ) -> None:
        self.confirm_frames = confirm_frames
        self.release_frames = release_frames
        self.min_confidence = min_confidence

        self.active_gesture: str = "NONE"
        self.candidate_gesture: str = "NONE"
        self.confirm_count: int = 0
        self.miss_count: int = 0
        self.smooth_conf: float = 0.0

    def update(self, raw_gesture: str, raw_conf: float) -> Tuple[str, str, str, float, float, bool]:
        """Returns (confirmed_gesture, candidate, state, confidence, progress, just_triggered)."""
        incoming = raw_gesture if raw_conf >= self.min_confidence else "NONE"
        just_triggered = False

        # Case A: Holding a confirmed gesture
        if self.active_gesture != "NONE":
            if incoming == self.active_gesture:
                self.miss_count = 0
                self.smooth_conf = 0.35 * raw_conf + 0.65 * self.smooth_conf
                return self.active_gesture, self.active_gesture, "CONFIRMED", self.smooth_conf, 1.0, False

            self.miss_count += 1
            if self.miss_count < self.release_frames:
                # Absorb brief glitches without dropping the active gesture
                return self.active_gesture, self.active_gesture, "CONFIRMED", self.smooth_conf, 1.0, False

            # Release active gesture
            self.active_gesture = "NONE"
            self.miss_count = 0
            self.candidate_gesture = "NONE"
            self.confirm_count = 0
            self.smooth_conf = 0.0

        # Case B: Idle or confirming a new gesture
        if incoming == "NONE":
            self.candidate_gesture = "NONE"
            self.confirm_count = 0
            self.smooth_conf = 0.0
            return "NONE", "NONE", "IDLE", 0.0, 0.0, False

        if incoming == self.candidate_gesture:
            self.confirm_count += 1
            self.smooth_conf = 0.4 * raw_conf + 0.6 * self.smooth_conf
        else:
            self.candidate_gesture = incoming
            self.confirm_count = 1
            self.smooth_conf = raw_conf

        progress = min(self.confirm_count / self.confirm_frames, 1.0)
        if self.confirm_count >= self.confirm_frames:
            self.active_gesture = self.candidate_gesture
            self.miss_count = 0
            just_triggered = True
            return self.active_gesture, self.active_gesture, "CONFIRMED", self.smooth_conf, 1.0, just_triggered

        return "NONE", self.candidate_gesture, "CONFIRMING", self.smooth_conf, progress, False


class GesturePipeline:
    """Combines landmark smoothing, geometric classification, and state debouncing."""

    def __init__(self, confirm_frames: int = 5, release_frames: int = 4) -> None:
        self.smoother = AdaptiveLandmarkSmoother()
        self.classifier = GeometricGestureClassifier()
        self.debouncer = GestureDebouncer(
            confirm_frames=confirm_frames,
            release_frames=release_frames,
        )

    def process(self, hand_landmarks, frame_w: int, frame_h: int) -> GestureResult:
        if hand_landmarks is None:
            self.smoother.mark_missing()
            gesture, cand, state, conf, prog, triggered = self.debouncer.update("NONE", 0.0)
            return GestureResult(
                gesture=gesture,
                candidate=cand,
                state=state,
                confidence=conf,
                confirm_progress=prog,
                just_triggered=triggered,
            )

        raw_pts = np.asarray(
            [[lm.x * frame_w, lm.y * frame_h] for lm in hand_landmarks],
            dtype=np.float32,
        )
        smoothed_pts = self.smoother.update(raw_pts)

        was_pinching = self.debouncer.active_gesture == "PINCH"
        raw_gesture, raw_conf, metrics = self.classifier.classify(
            smoothed_pts, was_pinching=was_pinching
        )
        gesture, cand, state, conf, prog, triggered = self.debouncer.update(raw_gesture, raw_conf)

        return GestureResult(
            gesture=gesture,
            candidate=cand,
            state=state,
            confidence=conf,
            confirm_progress=prog,
            just_triggered=triggered,
            smoothed_pts=smoothed_pts,
            metrics=metrics,
        )
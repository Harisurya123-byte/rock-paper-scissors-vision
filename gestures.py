"""Pure hand-gesture classification from MediaPipe-style landmarks.

No camera, OpenCV or MediaPipe imports here -- this module only does
geometry on 21 hand landmarks, so it is fully unit-testable with the
standard library alone.

Landmark layout (MediaPipe Hand Landmarker / Hands, 21 points):

    0        wrist
    1-4      thumb   (cmc, mcp, ip, tip)
    5-8      index   (mcp, pip, dip, tip)
    9-12     middle  (mcp, pip, dip, tip)
    13-16    ring    (mcp, pip, dip, tip)
    17-20    pinky   (mcp, pip, dip, tip)

Landmarks may be (x, y) / (x, y, z) sequences, or objects with
``.x`` / ``.y`` attributes (as MediaPipe returns). Coordinates are
normalised image coordinates; only relative distances are used, so
the classifier is invariant to hand position, scale and rotation
in the image plane.
"""

from __future__ import annotations

import math
from enum import Enum
from typing import Sequence


class Gesture(str, Enum):
    ROCK = "rock"
    PAPER = "paper"
    SCISSORS = "scissors"
    UNKNOWN = "unknown"


# (mcp, pip, tip) landmark indices per finger, thumb first.
FINGERS = {
    "thumb": (2, 3, 4),
    "index": (5, 6, 8),
    "middle": (9, 10, 12),
    "ring": (13, 14, 16),
    "pinky": (17, 18, 20),
}
FINGER_ORDER = ("thumb", "index", "middle", "ring", "pinky")

# A finger counts as extended when its tip is meaningfully farther
# from the wrist than its PIP joint. A folded finger curls its tip
# back towards the palm, so this ratio drops below 1.
EXTENSION_RATIO = 1.12


def _xy(point) -> tuple[float, float]:
    if hasattr(point, "x") and hasattr(point, "y"):
        return float(point.x), float(point.y)
    return float(point[0]), float(point[1])


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def finger_extended(landmarks: Sequence, finger: str) -> bool:
    """True if ``finger`` looks straightened rather than curled."""
    if len(landmarks) != 21:
        raise ValueError(f"expected 21 landmarks, got {len(landmarks)}")
    pts = [_xy(p) for p in landmarks]
    wrist = pts[0]
    _mcp, pip, tip = FINGERS[finger]
    tip_dist = _dist(pts[tip], wrist)
    pip_dist = _dist(pts[pip], wrist)
    if pip_dist == 0:
        return False
    return tip_dist > pip_dist * EXTENSION_RATIO


def extended_fingers(landmarks: Sequence) -> dict[str, bool]:
    """Map of finger name -> extended, for all five fingers."""
    return {name: finger_extended(landmarks, name) for name in FINGER_ORDER}


def count_extended(landmarks: Sequence) -> int:
    return sum(extended_fingers(landmarks).values())


def classify_gesture(landmarks: Sequence) -> Gesture:
    """Classify 21 landmarks as rock, paper, scissors or unknown.

    rock     -- no fingers extended (a fist)
    paper    -- all five fingers extended (an open hand)
    scissors -- index + middle extended, ring + pinky folded
                (the thumb is ignored: people hold it both ways)
    unknown  -- anything else (one finger up, three fingers, ...)
    """
    ext = extended_fingers(landmarks)
    count = sum(ext.values())

    if count == 0:
        return Gesture.ROCK
    if count == 5:
        return Gesture.PAPER
    if ext["index"] and ext["middle"] and not ext["ring"] and not ext["pinky"]:
        # count is 2, or 3 with only the thumb also out.
        if count in (2, 3):
            return Gesture.SCISSORS
    return Gesture.UNKNOWN


class SteadyGestureDetector:
    """Reports a gesture only once it has been held steady.

    Feed it one classification per frame; it returns the gesture
    once the same playable gesture has been seen for ``frames``
    consecutive frames, and then stays quiet until the gesture
    changes -- so one held pose triggers exactly one throw.
    """

    def __init__(self, frames: int = 10):
        if frames < 1:
            raise ValueError("frames must be >= 1")
        self.frames = frames
        self._candidate: Gesture | None = None
        self._streak = 0
        self._reported: Gesture | None = None

    def reset(self) -> None:
        self._candidate = None
        self._streak = 0
        self._reported = None

    def update(self, gesture: Gesture) -> Gesture | None:
        if gesture == Gesture.UNKNOWN:
            self._candidate = None
            self._streak = 0
            self._reported = None
            return None
        if gesture != self._candidate:
            self._candidate = gesture
            self._streak = 1
            self._reported = None
        else:
            self._streak += 1
        if self._streak >= self.frames and self._reported != gesture:
            self._reported = gesture
            return gesture
        return None

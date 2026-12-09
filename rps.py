#!/usr/bin/env python3
"""Rock Paper Scissors vs the computer, played with your hand + webcam.

Run:
    python rps.py [--camera 0] [--countdown 3] [--steady-frames 10]
                  [--best-of 5] [--no-auto]

Controls:
    SPACE   start the countdown (or let a steady gesture auto-start it)
    R       reset the score
    Q / Esc quit

How a round works:
    Press SPACE and the screen counts ROCK... PAPER... SCISSORS...
    On SHOOT, show your throw to the camera and hold it for a moment.
    The computer throws at random, the winner is shown big, and the
    scoreboard updates. If auto mode is on (the default), simply
    holding a steady rock / paper / scissors pose also starts a round.

The hand model (Google's MediaPipe Hand Landmarker, ~8 MB) is
downloaded into memory/temp at startup, so the first run needs an
internet connection. The model file is never committed to the repo.

Detection itself lives in gestures.py / game.py and has no camera
dependency -- see tests/ for camera-free tests of all of it.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]

EMOJI = {"rock": "ROCK", "paper": "PAPER", "scissors": "SCISSORS"}


def load_model_bytes() -> bytes:
    print("Downloading hand model (one-off, ~8 MB)...")
    with urllib.request.urlopen(MODEL_URL, timeout=60) as resp:  # noqa: S310 - fixed Google URL
        return resp.read()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--countdown", type=float, default=3.0,
                        help="countdown length in seconds (default 3)")
    parser.add_argument("--steady-frames", type=int, default=10,
                        help="frames a gesture must hold to count / auto-start")
    parser.add_argument("--best-of", type=int, default=None,
                        help="odd number, e.g. 5: first to a majority wins the match")
    parser.add_argument("--no-auto", action="store_true",
                        help="disable auto-start when a steady gesture appears")
    args = parser.parse_args()

    try:
        import cv2
        import mediapipe as mp
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision
    except ImportError:
        print("Missing dependencies. Run:  pip install -r requirements.txt",
              file=sys.stderr)
        return 1

    from game import CountdownRound, RoundState, ScoreBoard, computer_throw, decide_winner
    from gestures import Gesture, SteadyGestureDetector, classify_gesture

    model_path = Path(tempfile.gettempdir()) / "hand_landmarker.task"
    if not model_path.exists():
        model_path.write_bytes(load_model_bytes())

    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(model_path)),
        running_mode=vision.RunningMode.IMAGE,
        num_hands=1,
        min_hand_detection_confidence=0.6,
        min_hand_presence_confidence=0.5,
    )

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        print(f"Could not open camera {args.camera}. "
              "Check permissions / try --camera 1.", file=sys.stderr)
        return 1

    score = ScoreBoard()
    round_ = CountdownRound(countdown_s=args.countdown)
    steady = SteadyGestureDetector(frames=args.steady_frames)
    player_throw: Gesture | None = None
    cpu_throw: Gesture | None = None
    last_result = ""
    match_over = ""

    print("SPACE = countdown, R = reset score, Q/Esc = quit.")

    with vision.HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)  # mirror, like a real mirror game
            h, w = frame.shape[:2]
            now = time.monotonic()

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))

            gesture = Gesture.UNKNOWN
            if result.hand_landmarks:
                hand = result.hand_landmarks[0]
                pts = [(int(p.x * w), int(p.y * h)) for p in hand]
                for a, b in HAND_CONNECTIONS:
                    cv2.line(frame, pts[a], pts[b], (0, 220, 180), 2)
                for px, py in pts:
                    cv2.circle(frame, (px, py), 4, (255, 255, 255), -1)
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                pad = 24
                cv2.rectangle(frame, (max(0, min(xs) - pad), max(0, min(ys) - pad)),
                              (min(w, max(xs) + pad), min(h, max(ys) + pad)),
                              (0, 220, 180), 2)
                gesture = classify_gesture(hand)

            state = round_.update(now)
            held = steady.update(gesture)

            if state == RoundState.IDLE and held is not None and not args.no_auto and not match_over:
                round_.start(now)
                state = round_.state
            if state == RoundState.SHOOT and gesture in (Gesture.ROCK, Gesture.PAPER, Gesture.SCISSORS):
                player_throw = gesture
                cpu_throw = computer_throw()
                last_result = score.record(player_throw, cpu_throw)
                winner = score.match_winner(args.best_of)
                if winner:
                    match_over = "YOU WIN THE MATCH!" if winner == "player" else "COMPUTER WINS THE MATCH"
                round_.resolve(now)
                state = round_.state

            # ---- drawing -------------------------------------------------
            cv2.rectangle(frame, (0, 0), (w, 64), (20, 20, 20), -1)
            cv2.putText(frame, f"YOU {score.player}   CPU {score.computer}   TIES {score.ties}",
                        (16, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)

            centre = (w // 2, h // 2)
            if state == RoundState.COUNTDOWN:
                cv2.putText(frame, round_.countdown_step(now) or "", (centre[0] - 170, centre[1]),
                            cv2.FONT_HERSHEY_SIMPLEX, 2.2, (0, 200, 255), 5)
            elif state == RoundState.SHOOT:
                cv2.putText(frame, "SHOOT!", (centre[0] - 150, centre[1]),
                            cv2.FONT_HERSHEY_SIMPLEX, 2.2, (0, 255, 120), 5)
            elif state == RoundState.RESULT and player_throw and cpu_throw:
                headline = {"player": "YOU WIN!", "computer": "CPU WINS", "tie": "TIE"}.get(last_result, "")
                cv2.putText(frame, headline, (centre[0] - 170, centre[1] - 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 255, 120), 5)
                cv2.putText(frame, f"You: {EMOJI[player_throw.value]}   CPU: {EMOJI[cpu_throw.value]}",
                            (centre[0] - 260, centre[1] + 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
                _ = decide_winner(player_throw, cpu_throw)
            elif match_over:
                cv2.putText(frame, match_over, (60, centre[1]),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 200, 255), 4)
            else:
                cv2.putText(frame, "SPACE to play - show rock, paper or scissors",
                            (60, h - 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)

            if gesture != Gesture.UNKNOWN:
                cv2.putText(frame, f"hand: {gesture.value.upper()}", (16, h - 28),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 220, 180), 2)

            cv2.imshow("Rock Paper Scissors", frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q")):
                break
            if key == ord(" "):
                if match_over:
                    score = ScoreBoard()
                    match_over = ""
                round_.start(now)
            if key == ord("r"):
                score = ScoreBoard()
                match_over = ""

    cap.release()
    cv2.destroyAllWindows()
    print(f"Final score -- you {score.player}, computer {score.computer}, ties {score.ties}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

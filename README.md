# Rock Paper Scissors Vision

Play **rock paper scissors against your computer with your hand**. Hold up a fist for rock, an open hand for paper, or two fingers for scissors. A webcam, MediaPipe's Hand Landmarker and a bit of geometry do the rest: no controller, no clicks, no training a model yourself.

Built in the same spirit as a dab tracker: take a pretrained pose/hand model, add simple, testable rules on top of its landmarks, and make the result feel like a toy, not a demo.

## Run

Use Python 3.12. From this folder:

```
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python rps.py
```

Or run `./start.sh`, which creates the venv and installs dependencies on first run.

The app downloads Google's Hand Landmarker model (about 8 MB) to your temp folder the first time it starts, so it needs an internet connection once. The model is never saved into the repo. Stand or sit so one hand is clearly in frame, and allow camera access for your terminal app if prompted.

## How a round works

1. Press **SPACE**, or just hold a steady throw pose, to start.
2. The screen counts **ROCK... PAPER... SCISSORS...**
3. On **SHOOT**, show your throw and hold it still for a moment.
4. The computer throws at random, the result (**YOU WIN!** / **CPU WINS** / **TIE**) is shown big, and the scoreboard at the top updates.

## Controls

- **SPACE**: start the countdown. After a finished match, resets the score and plays again.
- **R**: reset the score.
- **Q** or **Escape**: quit.

## Options

- `--camera 1`: use another camera.
- `--countdown 2`: shorten the countdown (seconds, default 3).
- `--steady-frames 15`: frames a gesture must hold before it auto-starts a round or counts (default 10). Lower is twitchier, higher is calmer.
- `--best-of 5`: play a match. First to a majority (3 of 5) wins, and the match result is announced.
- `--no-auto`: disable auto-start. Rounds only start with SPACE.

## How detection works

MediaPipe returns 21 landmarks per hand. `gestures.py` never touches the camera: it only measures distances between landmarks.

- A finger is **extended** when its tip is meaningfully farther from the wrist than its middle (PIP) joint. A curled finger folds its tip back towards the palm, so that distance shrinks. Distance ratios, not screen positions, so it works wherever your hand is in frame, at any size.
- **Rock**: 0 fingers extended, a fist.
- **Paper**: all 5 fingers extended, an open hand.
- **Scissors**: index and middle extended, ring and pinky folded. The thumb is ignored, because people hold it both ways.
- Anything else (one finger up, three fingers) is **unknown** and never counts as a throw.
- A `SteadyGestureDetector` requires the same throw for several consecutive frames before it counts, so a hand passing through a shape on its way somewhere else does not accidentally throw it.

`game.py` holds the rules (rock beats scissors, scissors beats paper, paper beats rock), the scoreboard, best-of match logic, and the countdown state machine (IDLE, COUNTDOWN, SHOOT, RESULT). Time is passed into the state machine rather than read from a clock, which keeps it deterministic and testable.

## Files

- `rps.py`: model loading, camera loop and drawing (hand skeleton, corner brackets, countdown, big result, scoreboard).
- `gestures.py`: finger-extension geometry, gesture classification, steady-gesture detection. No camera or model needed.
- `game.py`: winner rules, score tracking, best-of matches, countdown state machine. No camera needed.
- `tests/`: camera-free tests. Synthetic landmark hands for rock, paper, scissors and unknown poses, plus winner/scoreboard/countdown tests.
- `start.sh`: one-command setup and run.

## Tests

```
python -m pip install pytest
python -m pytest tests/ -v
```

The logic modules only use the Python standard library, so the tests run with no MediaPipe, OpenCV or camera installed.

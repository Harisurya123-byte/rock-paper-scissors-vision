from gestures import Gesture, SteadyGestureDetector, classify_gesture, count_extended
from helpers import make_hand

ALL = ("thumb", "index", "middle", "ring", "pinky")


def test_rock_is_a_fist():
    assert classify_gesture(make_hand(())) == Gesture.ROCK
    assert count_extended(make_hand(())) == 0


def test_paper_is_an_open_hand():
    assert classify_gesture(make_hand(ALL)) == Gesture.PAPER
    assert count_extended(make_hand(ALL)) == 5


def test_scissors_is_index_and_middle():
    assert classify_gesture(make_hand(("index", "middle"))) == Gesture.SCISSORS


def test_scissors_still_counts_with_thumb_out():
    assert classify_gesture(make_hand(("thumb", "index", "middle"))) == Gesture.SCISSORS


def test_one_finger_up_is_unknown():
    assert classify_gesture(make_hand(("index",))) == Gesture.UNKNOWN


def test_three_fingers_is_unknown():
    assert classify_gesture(make_hand(("index", "middle", "ring"))) == Gesture.UNKNOWN


def test_four_fingers_without_thumb_is_unknown():
    assert classify_gesture(make_hand(("index", "middle", "ring", "pinky"))) == Gesture.UNKNOWN


def test_bad_landmark_count_raises():
    try:
        classify_gesture([(0.0, 0.0)] * 10)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for 10 landmarks")


def test_steady_detector_needs_a_held_gesture():
    det = SteadyGestureDetector(frames=3)
    assert det.update(Gesture.ROCK) is None
    assert det.update(Gesture.ROCK) is None
    assert det.update(Gesture.ROCK) == Gesture.ROCK
    # Same held pose does not fire twice.
    assert det.update(Gesture.ROCK) is None


def test_steady_detector_resets_on_unknown():
    det = SteadyGestureDetector(frames=2)
    assert det.update(Gesture.PAPER) is None
    assert det.update(Gesture.UNKNOWN) is None
    assert det.update(Gesture.PAPER) is None
    assert det.update(Gesture.PAPER) == Gesture.PAPER

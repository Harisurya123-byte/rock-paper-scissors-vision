from game import CountdownRound, RoundState, ScoreBoard, computer_throw, decide_winner
from gestures import Gesture

R, P, S = Gesture.ROCK, Gesture.PAPER, Gesture.SCISSORS


def test_rock_beats_scissors():
    assert decide_winner(R, S) == "player"
    assert decide_winner(S, R) == "computer"


def test_scissors_beats_paper():
    assert decide_winner(S, P) == "player"
    assert decide_winner(P, S) == "computer"


def test_paper_beats_rock():
    assert decide_winner(P, R) == "player"
    assert decide_winner(R, P) == "computer"


def test_ties():
    for g in (R, P, S):
        assert decide_winner(g, g) == "tie"


def test_unknown_is_invalid():
    assert decide_winner(Gesture.UNKNOWN, R) == "invalid"
    assert decide_winner(R, Gesture.UNKNOWN) == "invalid"


def test_computer_throw_is_always_playable():
    for _ in range(50):
        assert computer_throw() in (R, P, S)


def test_scoreboard_records_rounds():
    score = ScoreBoard()
    assert score.record(R, S) == "player"
    assert score.record(R, P) == "computer"
    assert score.record(P, P) == "tie"
    assert (score.player, score.computer, score.ties, score.rounds) == (1, 1, 1, 3)
    assert score.leader() is None


def test_scoreboard_ignores_invalid_rounds():
    score = ScoreBoard()
    assert score.record(Gesture.UNKNOWN, R) == "invalid"
    assert score.rounds == 0


def test_best_of_five_needs_three_wins():
    score = ScoreBoard()
    for _ in range(2):
        score.record(R, S)
    assert score.match_winner(5) is None
    score.record(R, S)
    assert score.match_winner(5) == "player"
    assert score.match_winner(None) is None


def test_countdown_state_machine():
    rnd = CountdownRound(countdown_s=3.0, result_s=2.0)
    assert rnd.state == RoundState.IDLE
    rnd.start(now=0.0)
    assert rnd.state == RoundState.COUNTDOWN
    assert rnd.countdown_step(0.0) == "ROCK"
    assert rnd.countdown_step(1.0) == "PAPER"
    assert rnd.countdown_step(2.0) == "SCISSORS"
    assert rnd.update(now=2.9) == RoundState.COUNTDOWN
    assert rnd.update(now=3.0) == RoundState.SHOOT
    rnd.resolve(now=3.5)
    assert rnd.state == RoundState.RESULT
    assert rnd.update(now=5.4) == RoundState.RESULT
    assert rnd.update(now=5.5) == RoundState.IDLE

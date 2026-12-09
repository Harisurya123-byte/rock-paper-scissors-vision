"""Rock Paper Scissors game logic: rules, scoring and the round timer.

Pure standard-library logic with no camera imports. Time is passed
in by the caller (``now``, in seconds from any monotonic clock), so
the countdown state machine is deterministic and unit-testable.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum

from gestures import Gesture

PLAYABLE = (Gesture.ROCK, Gesture.PAPER, Gesture.SCISSORS)

# key beats value
_BEATS = {
    Gesture.ROCK: Gesture.SCISSORS,
    Gesture.SCISSORS: Gesture.PAPER,
    Gesture.PAPER: Gesture.ROCK,
}


def decide_winner(player: Gesture, computer: Gesture) -> str:
    """Return 'player', 'computer', 'tie' or 'invalid'."""
    if player not in PLAYABLE or computer not in PLAYABLE:
        return "invalid"
    if player == computer:
        return "tie"
    return "player" if _BEATS[player] == computer else "computer"


def computer_throw(rng: random.Random | None = None) -> Gesture:
    return (rng or random).choice(PLAYABLE)


@dataclass
class ScoreBoard:
    player: int = 0
    computer: int = 0
    ties: int = 0
    rounds: int = 0

    def record(self, player: Gesture, computer: Gesture) -> str:
        result = decide_winner(player, computer)
        if result == "invalid":
            return result
        self.rounds += 1
        if result == "player":
            self.player += 1
        elif result == "computer":
            self.computer += 1
        else:
            self.ties += 1
        return result

    def leader(self) -> str | None:
        if self.player == self.computer:
            return None
        return "player" if self.player > self.computer else "computer"

    def match_winner(self, best_of: int | None) -> str | None:
        """Winner once someone takes a majority of ``best_of`` rounds.

        ``best_of`` must be odd (3, 5, ...). Returns None while the
        match is still undecided, or always when best_of is None
        (endless play).
        """
        if best_of is None:
            return None
        if best_of < 1 or best_of % 2 == 0:
            raise ValueError("best_of must be a positive odd number")
        needed = best_of // 2 + 1
        if self.player >= needed:
            return "player"
        if self.computer >= needed:
            return "computer"
        return None


class RoundState(str, Enum):
    IDLE = "idle"          # waiting to start a round
    COUNTDOWN = "countdown"  # "ROCK... PAPER... SCISSORS..."
    SHOOT = "shoot"        # "...SHOOT!" -- read the player's throw now
    RESULT = "result"      # hold the outcome on screen


@dataclass
class CountdownRound:
    """State machine for one round.

    IDLE --start()--> COUNTDOWN --(countdown_s)--> SHOOT
    SHOOT --resolve()--> RESULT --(result_s)--> IDLE
    """

    countdown_s: float = 3.0
    result_s: float = 2.5
    state: RoundState = field(default=RoundState.IDLE)
    _started_at: float = 0.0
    _resolved_at: float = 0.0

    def start(self, now: float) -> None:
        if self.state in (RoundState.IDLE, RoundState.RESULT):
            self.state = RoundState.COUNTDOWN
            self._started_at = now

    def countdown_step(self, now: float) -> str | None:
        """Current spoken step during COUNTDOWN: rock/paper/scissors/shoot."""
        if self.state != RoundState.COUNTDOWN:
            return None
        elapsed = now - self._started_at
        steps = ("ROCK", "PAPER", "SCISSORS", "SHOOT")
        idx = int(elapsed / (self.countdown_s / 3))
        return steps[min(idx, 3)]

    def update(self, now: float) -> RoundState:
        if self.state == RoundState.COUNTDOWN and now - self._started_at >= self.countdown_s:
            self.state = RoundState.SHOOT
        elif self.state == RoundState.RESULT and now - self._resolved_at >= self.result_s:
            self.state = RoundState.IDLE
        return self.state

    def resolve(self, now: float) -> None:
        """Move SHOOT -> RESULT (call once the throw has been read)."""
        if self.state == RoundState.SHOOT:
            self.state = RoundState.RESULT
            self._resolved_at = now

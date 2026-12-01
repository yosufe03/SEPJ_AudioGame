import random
from dataclasses import dataclass


VALID_KEYS = ("1", "2", "3", "4")


@dataclass(frozen=True)
class Difficulty:
    name: str
    tone_duration: float
    delay_between_sounds: float
    input_timeout: float


DIFFICULTIES = {
    "easy": Difficulty(
        "Easy", tone_duration=0.45, delay_between_sounds=0.15, input_timeout=20
    ),
    "medium": Difficulty(
        "Medium", tone_duration=0.45, delay_between_sounds=0.15, input_timeout=10
    ),
    "hard": Difficulty(
        "Hard", tone_duration=0.45, delay_between_sounds=0.15, input_timeout=5
    ),
}


class Game:
    def __init__(self, rng=None, difficulty="medium"):
        if difficulty not in DIFFICULTIES:
            raise ValueError(f"Unknown difficulty: {difficulty!r}")

        self.rng = rng or random
        self.difficulty = DIFFICULTIES[difficulty]
        self.reset()

    def reset(self):
        self.sequence = []
        self.score = 0
        self.game_over = False

    def next_round(self):
        if self.game_over:
            raise RuntimeError("Cannot start a round after game over")

        self.sequence.append(self.rng.choice(VALID_KEYS))
        return self.sequence.copy()

    def check_answer(self, answer):
        if self.game_over:
            return False

        if list(answer) == self.sequence:
            self.score += 1
            return True

        self.game_over = True
        return False


def valid_answer(answer):
    return bool(answer) and all(key in VALID_KEYS for key in answer)

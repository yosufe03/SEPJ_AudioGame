import random
from dataclasses import dataclass
from typing import Protocol


VALID_KEYS = ("1", "2", "3", "4")


@dataclass(frozen=True)
class Difficulty:
    name: str
    input_timeout: float


DIFFICULTIES = {
    "easy": Difficulty("Easy", input_timeout=20),
    "medium": Difficulty("Medium", input_timeout=10),
    "hard": Difficulty("Hard", input_timeout=5),
}


class RandomSource(Protocol):
    def choice(self, options: tuple[str, ...]) -> str: ...


class Game:
    _ATTEMPTS_PER_DIFFICULTY = {
        "easy": 10,
        "medium": 5,
        "hard": 0,
    }

    def __init__(
        self, rng: RandomSource | None = None, difficulty: str = "medium"
    ) -> None:
        if difficulty not in DIFFICULTIES:
            raise ValueError(f"Unknown difficulty: {difficulty!r}")

        self.rng = rng or random
        self.difficulty = DIFFICULTIES[difficulty]
        self.max_attempts = self._ATTEMPTS_PER_DIFFICULTY[difficulty]
        self.reset()

    def reset(self) -> None:
        self.sequence = []
        self.score = 0
        self.game_over = False
        self.attempts_left = self.max_attempts

    def next_round(self) -> list[str]:
        if self.game_over:
            raise RuntimeError("Cannot start a round after game over")

        self.sequence.append(self.rng.choice(VALID_KEYS))
        return self.sequence.copy()

    def check_answer(self, answer: str) -> bool:
        if self.game_over:
            return False

        if list(answer) == self.sequence:
            self.score += 1
            return True

        # Wrong answer – decrement attempts and possibly end game
        if self.attempts_left > 0:
            self.attempts_left -= 1
        if self.attempts_left == 0:
            self.game_over = True
        return False

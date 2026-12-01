"""Shared state and input timing for game modes."""

from ..game import Game


class GameMode:
    def __init__(self, difficulty: str) -> None:
        self.game = Game(difficulty=difficulty)
        self.time_left = 0.0
        self.accepting_input = False

    @property
    def score(self) -> int:
        return self.game.score

    def begin_input(self) -> None:
        self.time_left = self.game.difficulty.input_timeout
        self.accepting_input = True

    def update_input_timer(self, elapsed: float) -> bool:
        if not self.accepting_input:
            return False

        self.time_left -= elapsed
        if self.time_left > 0:
            return False

        self.accepting_input = False
        return True

    def check_answer(self, answer: str) -> bool:
        self.accepting_input = False
        return self.game.check_answer(answer)

"""Rules and state for the fixed-round Time game mode."""

from .base import GameMode


class TimeMode(GameMode):
    TOTAL_ROUNDS = 10
    SEQUENCE_LENGTH = 4
    BASE_SCORE = 100
    POINTS_PER_SECOND_LEFT = 10

    def __init__(self, difficulty: str) -> None:
        super().__init__(difficulty)
        self.round_number = 0
        self.rounds_completed = 0
        self.elapsed = 0.0
        self.points = 0

    @property
    def score(self) -> int:
        return self.points

    @property
    def correct_rounds(self) -> int:
        return self.game.score

    @property
    def attempts_left(self) -> int:
        return self.game.attempts_left

    @property
    def finished(self) -> bool:
        return (
            self.game.game_over
            or self.rounds_completed >= self.TOTAL_ROUNDS
        )

    def start_round(self) -> list[str]:
        if self.finished:
            raise RuntimeError("Cannot start another Time round")

        self.round_number += 1
        self.game.sequence.clear()
        for _ in range(self.SEQUENCE_LENGTH):
            self.game.next_round()
        self.accepting_input = False
        return self.game.sequence.copy()

    def update(self, elapsed: float, *, awaiting_input: bool) -> bool:
        """Advance elapsed time and return whether the input timer expired."""
        self.elapsed += elapsed
        if not awaiting_input or not self.update_input_timer(elapsed):
            return False

        self.check_answer("")
        return True

    def check_answer(self, answer: str) -> bool:
        correct = super().check_answer(answer)
        self.rounds_completed += 1
        if correct:
            time_bonus = int(max(0, self.time_left)) * self.POINTS_PER_SECOND_LEFT
            self.points += self.BASE_SCORE + time_bonus
        return correct

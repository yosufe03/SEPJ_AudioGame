"""Rules and state for the growing-sequence Endless game mode."""

from .base import GameMode


class EndlessMode(GameMode):
    def __init__(self, difficulty: str) -> None:
        super().__init__(difficulty)
        self.game.max_attempts = self.game.attempts_left = 1
        self.player_input = ""

    def start_round(self) -> list[str]:
        self.player_input = ""
        self.accepting_input = False
        return self.game.next_round()

    def begin_input(self) -> None:
        self.player_input = ""
        super().begin_input()

    def update(self, elapsed: float) -> bool:
        if not self.update_input_timer(elapsed):
            return False

        self.check_answer("")
        return True

    def receive_key(self, key: str) -> bool | None:
        if not self.accepting_input:
            return None

        self.player_input += key
        position = len(self.player_input) - 1
        if (
            key == self.game.sequence[position]
            and len(self.player_input) < len(self.game.sequence)
        ):
            return None
        return self.check_answer(self.player_input)

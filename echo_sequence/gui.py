"""Pygame interface for the Echo Sequence audio memory game."""

from __future__ import annotations

import pygame

from . import audio
from .game import DIFFICULTIES
from .leaderboard import LeaderboardEntry, LeaderboardStore, MODES
from .modes.endless import EndlessMode
from .modes.time import TimeMode
from .rendering import GameRenderer, WINDOW_SIZE
from .speech import SpeechQueue


FPS = 60
KEYS = {
    pygame.K_UP: "1",
    pygame.K_RIGHT: "2",
    pygame.K_DOWN: "3",
    pygame.K_LEFT: "4",
    pygame.K_1: "1",
    pygame.K_2: "2",
    pygame.K_3: "3",
    pygame.K_4: "4",
    pygame.K_KP1: "1",
    pygame.K_KP2: "2",
    pygame.K_KP3: "3",
    pygame.K_KP4: "4",
}


class SimonPygame:
    MAIN_OPTIONS = ("Play", "Settings", "Leaderboard", "Quit")
    PLAY_OPTIONS = ("Endless", "Time", "Tutorial", "Back")
    SETTINGS_OPTIONS = ("Difficulty", "Speech", "Back")
    MENUS = {
        "menu": MAIN_OPTIONS,
        "play_menu": PLAY_OPTIONS,
        "settings": SETTINGS_OPTIONS,
    }
    DIFFICULTY_NAMES = tuple(DIFFICULTIES)

    def __init__(self) -> None:
        pygame.init()
        try:
            (
                self.sounds,
                self.success_sound,
                self.failure_sound,
            ) = audio.load_game_sounds()
        except audio.AudioPlaybackError:
            pygame.quit()
            raise

        self.screen = pygame.display.set_mode(WINDOW_SIZE)
        pygame.display.set_caption("Echo Sequence")
        self.clock = pygame.time.Clock()
        self.renderer = GameRenderer(self.screen)
        self.speech = SpeechQueue()
        self.leaderboard = LeaderboardStore()

        self.state = "menu"
        self.option_index = 0
        self.parent_option_index = 0
        self.difficulty_index = self.DIFFICULTY_NAMES.index("medium")
        self.speech_enabled = True
        self.endless_mode: EndlessMode | None = None
        self.sequence: list[str] = []
        self.player_input = ""
        self.score = 0
        self.time_left = 0.0
        self.time_mode: TimeMode | None = None
        self.flash_index = 0
        self.flash_left = 0.0
        self.result_message = ""
        self.result_left = 0.0
        self.active_key: str | None = None
        self.flash_pending = False
        self.pending_feedback: pygame.mixer.Sound | None = None
        self.leaderboard_mode_index = 0
        self.leaderboard_difficulty_index = self.difficulty_index
        self.leaderboard_scores: list[LeaderboardEntry] = []
        self.leaderboard_error = ""
        self.record_name = ""
        self.record_error = ""
        self.announce_selection()

    @property
    def difficulty(self) -> str:
        return self.DIFFICULTY_NAMES[self.difficulty_index]

    @property
    def leaderboard_mode(self) -> str:
        return MODES[self.leaderboard_mode_index]

    @property
    def leaderboard_difficulty(self) -> str:
        return self.DIFFICULTY_NAMES[self.leaderboard_difficulty_index]

    def speak(self, text: str) -> None:
        if self.speech_enabled:
            pygame.mixer.stop()
            self.speech.say(text)

    def announce_selection(self) -> None:
        if self.state == "tutorial":
            self.speak(
                "Tutorial. Listen, wait for Your turn, then repeat the sounds "
                "using arrow keys or number keys one through four."
            )
            return
        if self.state == "leaderboard":
            self.speak(
                f"Leaderboard. {self.leaderboard_mode.title()} mode, "
                f"{DIFFICULTIES[self.leaderboard_difficulty].name} difficulty."
            )
            return
        if self.state == "name_entry":
            self.speak("Enter your name for the leaderboard.")
            return
        option = self.MENUS[self.state][self.option_index]
        if self.state == "settings" and option != "Back":
            value = DIFFICULTIES[self.difficulty].name
            if option == "Speech":
                value = "On" if self.speech_enabled else "Off"
            self.speak(f"{option}: {value}")
            return
        self.speak(option)

    def move_selection(self, direction: int) -> None:
        options = self.MENUS[self.state]
        self.option_index = (self.option_index + direction) % len(options)
        self.announce_selection()

    def change_setting(self, direction: int) -> None:
        setting = self.SETTINGS_OPTIONS[self.option_index]
        if setting == "Difficulty":
            self.difficulty_index = (
                self.difficulty_index + direction
            ) % len(self.DIFFICULTY_NAMES)
        elif setting == "Speech":
            self.speech_enabled = not self.speech_enabled
            if self.speech_enabled:
                self.speak("Speech on")
                return
            self.speech.say("Speech off")
            return
        self.announce_selection()

    def start_game(self) -> None:
        self.time_mode = None
        self.endless_mode = EndlessMode(self.difficulty)
        self.score = 0
        self.player_input = ""
        self.start_round()

    def start_time_mode(self) -> None:
        self.endless_mode = None
        self.time_mode = TimeMode(self.difficulty)
        self.score = 0
        self.player_input = ""
        self.start_round()

    def start_round(self) -> None:
        if self.time_mode is not None:
            if self.time_mode.finished:
                return
            sequence = self.time_mode.start_round()
        elif self.endless_mode is not None:
            sequence = self.endless_mode.start_round()
        else:
            return
        self.start_sequence(sequence)

    def start_sequence(self, sequence: list[str]) -> None:
        self.sequence = sequence
        self.flash_index = 0
        self.flash_left = 0.0
        self.active_key = None
        self.state = "showing"
        self.advance_sequence()

    def advance_sequence(self) -> None:
        if self.flash_index >= len(self.sequence):
            self.flash_pending = False
            self.active_key = None
            self.speak("Your turn.")
            self.state = "waiting"
            self.player_input = ""
            if self.time_mode is not None:
                self.time_mode.begin_input()
                self.time_left = self.time_mode.time_left
            elif self.endless_mode is not None:
                self.endless_mode.begin_input()
                self.time_left = self.endless_mode.time_left
            else:
                self.time_left = DIFFICULTIES[self.difficulty].input_timeout
            return
        if self.speech.is_busy:
            self.flash_pending = True
            self.active_key = None
            self.flash_left = 0.0
            return
        self.flash_pending = False
        self.active_key = self.sequence[self.flash_index]
        self.sounds[self.active_key].play()
        self.flash_left = max(0.55, self.sounds[self.active_key].get_length())

    def receive_key(self, key: str) -> None:
        if self.state != "waiting" or self.speech.is_busy:
            return
        self.sounds[key].play()
        self.active_key = key
        if self.time_mode is not None:
            self.player_input += key
            if len(self.player_input) == len(self.sequence):
                self.finish_game(self.time_mode.check_answer(self.player_input))
            return

        if self.endless_mode is None:
            return
        outcome = self.endless_mode.receive_key(key)
        self.player_input = self.endless_mode.player_input
        if outcome is not None:
            self.finish_game(outcome)

    def finish_game(self, success: bool) -> None:
        self.pending_feedback = (
            self.success_sound if success else self.failure_sound
        )
        if self.time_mode is not None:
            if success:
                self.score = self.time_mode.score
            self.result_message = self.time_round_result(success)
        else:
            if self.endless_mode is not None and success:
                self.score = self.endless_mode.score
            self.result_message = "Correct!" if success else (
                f"Game over. Final score: {self.score}"
            )

        self.state = "result"
        self.result_left = 1.0

    def time_round_result(self, success: bool) -> str:
        if self.time_mode is None:
            return ""
        outcome = "correct" if success else "incorrect"
        return (
            f"Round {self.time_mode.round_number}/"
            f"{self.time_mode.TOTAL_ROUNDS}: {outcome}. "
            f"Score: {self.time_mode.score}, "
            f"Attempts left: {self.time_mode.attempts_left}"
        )

    def return_to_menu(self) -> None:
        self.state = "menu"
        self.option_index = self.parent_option_index
        self.announce_selection()

    def handle_keydown(self, key: int, character: str = "") -> bool:
        # Handle Tab key to switch to leaderboard with speech when not already on leaderboard
        if key == pygame.K_TAB and self.state != "leaderboard":
            self.state = "leaderboard"
            self.leaderboard_mode_index = 0
            self.leaderboard_difficulty_index = self.difficulty_index
            self.load_leaderboard()
            self.announce_selection()
            return True
        # If already on leaderboard, allow further handling (e.g., TTS readout)

        if key == pygame.K_ESCAPE:
            if self.state != "menu":
                self.return_to_menu()
            return True

        if self.state == "name_entry":
            return self.handle_name_entry_key(key, character)
        # Tab key on leaderboard reads out scores via TTS
        if self.state == "leaderboard" and key == pygame.K_TAB:
            if self.leaderboard_scores:
                lines = []
                for i, entry in enumerate(self.leaderboard_scores[:5]):
                    lines.append(f"{i+1}. {entry.name} score {entry.score}")
                self.speak("Top scores: " + ", ".join(lines))
            else:
                self.speak("No scores available.")
            return True
        if self.state == "leaderboard":
            return self.handle_leaderboard_key(key)
        if self.state == "game_over" and key in (pygame.K_RETURN, pygame.K_SPACE):
            self.state = "name_entry"
            self.record_name = ""
            self.record_error = ""
            self.announce_selection()
            return True
        if self.state in self.MENUS:
            return self.handle_menu_key(key)
        if self.state == "waiting" and key in KEYS:
            self.receive_key(KEYS[key])
        elif self.state == "tutorial" and key in (pygame.K_RETURN, pygame.K_SPACE):
            self.return_to_menu()
        return True

    def handle_menu_key(self, key: int) -> bool:
        if self.state == "settings":
            if key in (pygame.K_UP, pygame.K_DOWN):
                self.move_selection(-1 if key == pygame.K_UP else 1)
            elif key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.change_setting(-1 if key == pygame.K_LEFT else 1)
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.SETTINGS_OPTIONS[self.option_index] == "Back":
                    self.return_to_menu()
                else:
                    self.change_setting(1)
            return True

        if key in (pygame.K_UP, pygame.K_LEFT):
            self.move_selection(-1)
        elif key in (pygame.K_DOWN, pygame.K_RIGHT):
            self.move_selection(1)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            return self.select_option()
        return True

    def select_option(self) -> bool:
        option = self.MENUS[self.state][self.option_index]
        if self.state == "menu":
            if option == "Quit":
                return False
            self.parent_option_index = self.option_index
            if option == "Leaderboard":
                self.state = "leaderboard"
                self.leaderboard_mode_index = 0
                self.leaderboard_difficulty_index = self.difficulty_index
                self.load_leaderboard()
                self.announce_selection()
            else:
                self.state = "play_menu" if option == "Play" else "settings"
                self.option_index = 0
                self.announce_selection()
        elif option == "Endless":
            self.start_game()
        elif option == "Time":
            self.start_time_mode()
        elif option == "Tutorial":
            self.state = "tutorial"
            self.announce_selection()
        else:
            self.return_to_menu()
        return True

    def handle_leaderboard_key(self, key: int) -> bool:
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            direction = -1 if key == pygame.K_LEFT else 1
            self.leaderboard_mode_index = (
                self.leaderboard_mode_index + direction
            ) % len(MODES)
            self.load_leaderboard()
            self.announce_selection()
        elif key in (pygame.K_UP, pygame.K_DOWN):
            direction = -1 if key == pygame.K_UP else 1
            self.leaderboard_difficulty_index = (
                self.leaderboard_difficulty_index + direction
            ) % len(self.DIFFICULTY_NAMES)
            self.load_leaderboard()
            self.announce_selection()
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            self.return_to_menu()
        return True

    def handle_name_entry_key(self, key: int, character: str) -> bool:
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            mode = "time" if self.time_mode is not None else "endless"
            elapsed = self.time_mode.elapsed if self.time_mode is not None else None
            try:
                self.leaderboard_scores = self.leaderboard.add_score(
                    mode,
                    self.difficulty,
                    self.record_name or "Player",
                    self.score,
                    elapsed,
                )
            except (OSError, ValueError) as error:
                self.record_error = f"Could not save score: {error}"
                return True
            self.leaderboard_mode_index = MODES.index(mode)
            self.leaderboard_difficulty_index = self.difficulty_index
            self.leaderboard_error = ""
            self.state = "leaderboard"
            self.load_leaderboard()
            self.announce_selection()
        elif key == pygame.K_BACKSPACE:
            self.record_name = self.record_name[:-1]
        else:
            self.add_name_character(character)
        return True

    def add_name_character(self, character: str) -> None:
        if (
            len(self.record_name) < 16
            and character.isprintable()
            and (character.isalnum() or character in " _-")
        ):
            self.record_name += character

    def load_leaderboard(self) -> None:
        try:
            self.leaderboard_scores = self.leaderboard.get_scores(
                self.leaderboard_mode, self.leaderboard_difficulty
            )
            self.leaderboard_error = ""
        except (OSError, ValueError) as error:
            self.leaderboard_scores = []
            self.leaderboard_error = f"Leaderboard unavailable: {error}"

    def update(self, elapsed: float) -> None:
        if self.speech.is_busy:
            return
        if self.pending_feedback is not None:
            self.pending_feedback.play()
            self.pending_feedback = None
            return

        if self.state == "showing":
            self.update_sequence(elapsed)
        elif self.state == "waiting":
            self.update_input(elapsed)
        elif self.state == "result":
            self.update_result(elapsed)

    def update_sequence(self, elapsed: float) -> None:
        if self.time_mode is not None:
            self.time_mode.update(elapsed, awaiting_input=False)
        if self.flash_pending:
            self.advance_sequence()
        else:
            self.flash_left -= elapsed
        if not self.flash_pending and self.flash_left <= 0:
            self.flash_index += 1
            self.advance_sequence()

    def update_input(self, elapsed: float) -> None:
        if self.time_mode is not None:
            timed_out = self.time_mode.update(elapsed, awaiting_input=True)
            self.time_left = self.time_mode.time_left
        elif self.endless_mode is not None:
            timed_out = self.endless_mode.update(elapsed)
            self.time_left = self.endless_mode.time_left
        else:
            self.time_left -= elapsed
            timed_out = self.time_left <= 0

        if timed_out:
            self.finish_game(False)

    def update_result(self, elapsed: float) -> None:
        if self.time_mode is not None:
            self.time_mode.update(elapsed, awaiting_input=False)
        self.result_left -= elapsed
        if self.result_left > 0:
            return

        if self.time_mode is not None and not self.time_mode.finished:
            self.start_round()
        elif self.time_mode is not None:
            self.finish_time_mode()
        elif self.result_message == "Correct!":
            self.start_round()
        else:
            self.state = "game_over"

    def finish_time_mode(self) -> None:
        if self.time_mode is None:
            return
        self.result_message = (
            f"Time mode finished! Score: {self.score} points. "
            f"Correct rounds: {self.time_mode.correct_rounds}/"
            f"{self.time_mode.TOTAL_ROUNDS}. "
            f"Total time: {self.time_mode.elapsed:.2f}s"
        )
        self.speak(self.result_message)
        self.state = "game_over"

    def draw(self) -> None:
        self.renderer.draw(self)

    def run(self) -> None:
        running = True
        try:
            while running:
                elapsed = self.clock.tick(FPS) / 1000
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN:
                        running = self.handle_keydown(event.key, event.unicode)
                self.update(elapsed)
                self.draw()
        finally:
            self.speech.close()
            pygame.quit()


def main() -> None:
    game = SimonPygame()
    game.run()


if __name__ == "__main__":
    main()

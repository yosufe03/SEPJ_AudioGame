"""Screen drawing for the Echo Sequence Pygame interface."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from .game import DIFFICULTIES

if TYPE_CHECKING:
    from .gui import SimonPygame


WINDOW_SIZE = (640, 560)
BACKGROUND = (24, 28, 40)
FOREGROUND = (239, 242, 250)
MUTED = (165, 174, 193)
ACCENT = (255, 215, 83)
BUTTON_COLORS = {
    "1": (227, 76, 80),
    "2": (65, 182, 122),
    "3": (77, 132, 226),
    "4": (235, 190, 62),
}
BUTTON_RECTS = {
    "1": pygame.Rect(130, 120, 170, 150),
    "2": pygame.Rect(340, 120, 170, 150),
    "3": pygame.Rect(130, 310, 170, 150),
    "4": pygame.Rect(340, 310, 170, 150),
}


class GameRenderer:
    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.title_font = pygame.font.SysFont("arial", 42, bold=True)
        self.font = pygame.font.SysFont("arial", 26)
        self.small_font = pygame.font.SysFont("arial", 19)

    def draw_text(
        self,
        text: str,
        font: pygame.font.Font,
        color: tuple[int, int, int],
        y: int,
        center_x: int | None = None,
    ) -> pygame.Rect:
        surface = font.render(text, True, color)
        rect = surface.get_rect(
            center=(WINDOW_SIZE[0] // 2 if center_x is None else center_x, y)
        )
        self.screen.blit(surface, rect)
        return rect

    def draw_options(
        self,
        game: SimonPygame,
        title: str,
        options: tuple[str, ...],
        start_y: int,
        spacing: int,
    ) -> None:
        self.draw_text(title, self.title_font, FOREGROUND, 100)
        for index, option in enumerate(options):
            color = ACCENT if index == game.option_index else FOREGROUND
            self.draw_text(option, self.font, color, start_y + index * spacing)
        hint = (
            "Up/Down: select   Left/Right: change"
            if game.state == "settings"
            else "Use arrow keys to navigate, Enter to select"
        )
        self.draw_text(hint, self.small_font, MUTED, 470)

    def draw_menu(self, game: SimonPygame) -> None:
        self.draw_options(game, "ECHO SEQUENCE", game.MAIN_OPTIONS, 210, 54)
        self.draw_text(
            f"Current difficulty: {DIFFICULTIES[game.difficulty].name}",
            self.small_font,
            MUTED,
            505,
        )

    def draw_play_menu(self, game: SimonPygame) -> None:
        self.draw_options(game, "PLAY MODE", game.PLAY_OPTIONS, 210, 54)

    def draw_settings(self, game: SimonPygame) -> None:
        options = (
            f"Difficulty: {DIFFICULTIES[game.difficulty].name}",
            f"Speech: {'On' if game.speech_enabled else 'Off'}",
            "Back",
        )
        self.draw_options(game, "SETTINGS", options, 220, 64)

    def draw_tutorial(self) -> None:
        self.draw_text("HOW TO PLAY", self.title_font, FOREGROUND, 100)
        lines = (
            "Listen to the growing sequence; wait for Your turn.",
            "Then repeat it with the arrow keys or number keys 1-4:",
            "Up / 1       Right / 2",
            "Down / 3     Left / 4",
            "The sequence is audio-only. Avoid mistakes!",
            "Press Enter or Escape to return.",
        )
        for index, line in enumerate(lines):
            self.draw_text(line, self.small_font, FOREGROUND, 205 + index * 43)

    def draw_leaderboard(self, game: SimonPygame) -> None:
        title = f"{game.leaderboard_mode.upper()} LEADERBOARD"
        self.draw_text(title, self.title_font, FOREGROUND, 75)
        self.draw_text(
            f"{DIFFICULTIES[game.leaderboard_difficulty].name} difficulty",
            self.font,
            ACCENT,
            125,
        )
        self.draw_text(
            "Left/Right: mode   Up/Down: difficulty",
            self.small_font,
            MUTED,
            165,
        )

        if game.leaderboard_error:
            self.draw_text(
                game.leaderboard_error[:72], self.small_font, (255, 130, 130), 260
            )
        elif not game.leaderboard_scores:
            self.draw_text("No scores yet.", self.font, MUTED, 260)
        else:
            for index, entry in enumerate(game.leaderboard_scores):
                elapsed = (
                    f"{entry.elapsed:.2f}s"
                    if game.leaderboard_mode == "time"
                    and entry.elapsed is not None
                    else ""
                )
                row = f"{index + 1:>2}. {entry.name:<16} {entry.score:>3}  {elapsed}"
                self.draw_text(
                    row, self.small_font, FOREGROUND, 205 + index * 29
                )
        self.draw_text("Enter or Escape: return", self.small_font, MUTED, 525)

    def draw_name_entry(self, game: SimonPygame) -> None:
        self.draw_text("SAVE YOUR SCORE", self.title_font, FOREGROUND, 115)
        self.draw_text(
            f"Score: {game.score}    Mode: "
            f"{'Time' if game.time_mode is not None else 'Endless'}",
            self.font,
            FOREGROUND,
            220,
        )
        self.draw_text(
            game.record_name or "Type your name (default: Player)",
            self.font,
            ACCENT,
            290,
        )
        self.draw_text(
            "Enter: save   Backspace: delete   Escape: skip",
            self.small_font,
            MUTED,
            390,
        )
        if game.record_error:
            self.draw_text(
                game.record_error[:76], self.small_font, (255, 130, 130), 460
            )

    def draw_game(self, game: SimonPygame) -> None:
        self.draw_text(f"Score: {game.score}", self.font, FOREGROUND, 42, 100)
        if game.time_mode is not None:
            self.draw_text(
                f"Round: {game.time_mode.round_number}/"
                f"{game.time_mode.TOTAL_ROUNDS}",
                self.font,
                FOREGROUND,
                42,
                320,
            )
            seconds = int(game.time_mode.time_left + 0.99)
        elif game.state == "waiting":
            seconds = int(game.time_left + 0.99)
        else:
            self.draw_text(
                f"Level: {len(game.sequence)}", self.font, FOREGROUND, 42, 520
            )
            seconds = None

        if seconds is not None:
            self.draw_text(
                f"Time: {max(0, seconds)}s", self.font, FOREGROUND, 42, 520
            )

        for key, rect in BUTTON_RECTS.items():
            color = BUTTON_COLORS[key]
            if game.active_key == key:
                color = tuple(min(255, part + 50) for part in color)
            pygame.draw.rect(self.screen, color, rect, border_radius=18)
            label = self.font.render(key, True, (255, 255, 255))
            self.screen.blit(label, label.get_rect(center=rect.center))

        if game.state == "showing":
            hint = "Listen..."
        elif game.state == "waiting":
            hint = (
                f"Your turn: repeat the sequence "
                f"{len(game.player_input)}/{len(game.sequence)}"
            )
        elif game.state in ("game_over", "result"):
            hint = game.result_message
        else:
            hint = ""
        if hint:
            self.draw_text(hint, self.small_font, FOREGROUND, 500)

        if game.state == "game_over":
            self.draw_text(
                "Enter: submit score     Escape: menu", self.small_font, MUTED, 535
            )
        elif game.state == "waiting":
            self.draw_text("Use arrow keys or 1-4", self.small_font, MUTED, 535)

    def draw(self, game: SimonPygame) -> None:
        self.screen.fill(BACKGROUND)
        if game.state == "menu":
            self.draw_menu(game)
        elif game.state == "play_menu":
            self.draw_play_menu(game)
        elif game.state == "settings":
            self.draw_settings(game)
        elif game.state == "tutorial":
            self.draw_tutorial()
        elif game.state == "leaderboard":
            self.draw_leaderboard(game)
        elif game.state == "name_entry":
            self.draw_name_entry(game)
        else:
            self.draw_game(game)

        if game.speech.error:
            self.draw_text(
                game.speech.error[:76], self.small_font, (255, 130, 130), 550
            )
        pygame.display.flip()

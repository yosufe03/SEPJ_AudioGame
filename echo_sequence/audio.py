"""Load Pygame sounds used by Echo Sequence."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame


ASSETS_DIR = Path(__file__).with_name("assets")
SOUND_FILES = {
    "1": "1.mp3",
    "2": "2.mp3",
    "3": "3.mp3",
    "4": "4.mp3",
    "success": "success.mp3",
    "failure": "error.mp3",
}


class AudioPlaybackError(RuntimeError):
    """Raised when an audio asset or playback backend is unavailable."""


def load_game_sounds() -> tuple[
    dict[str, pygame.mixer.Sound],
    pygame.mixer.Sound,
    pygame.mixer.Sound,
]:
    """Load key, success, and failure sounds for non-blocking playback."""
    try:
        import pygame
    except ImportError as error:
        raise AudioPlaybackError(f"Unable to load game audio: {error}") from error

    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()

        sounds = {}
        for name, filename in SOUND_FILES.items():
            path = ASSETS_DIR / filename
            if not path.is_file():
                raise AudioPlaybackError(f"Audio file not found: {path}")
            sounds[name] = pygame.mixer.Sound(str(path))
    except AudioPlaybackError:
        raise
    except (OSError, pygame.error) as error:
        raise AudioPlaybackError(f"Unable to load game audio: {error}") from error

    return (
        {key: sounds[key] for key in ("1", "2", "3", "4")},
        sounds["success"],
        sounds["failure"],
    )

"""Launch the Echo Sequence Pygame game."""

from echo_sequence import audio
from echo_sequence.gui import main as run_game


def main() -> None:
    try:
        run_game()
    except audio.AudioPlaybackError as error:
        print(f"Audio unavailable: {error}")


if __name__ == "__main__":
    main()

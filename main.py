import audio
import select
import sys
import time
from game import DIFFICULTIES, Game, valid_answer


def tutorial() -> None:
    print("Tutorial:")
    for key in audio.KEY_FREQUENCIES:
        print(f"Press {key}")
        audio.play_tone(key)


def play_game() -> None:
    difficulty = choose_difficulty()
    game = Game(difficulty=difficulty)
    print("Enter the sequence as keys such as 132. The target sequence is audio-only.")

    while True:
        sequence = game.next_round()
        audio.play_sequence(
            sequence,
            duration=game.difficulty.tone_duration,
            delay_between_sounds=game.difficulty.delay_between_sounds,
        )
        deadline = time.monotonic() + game.difficulty.input_timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                print("Time is up.")
                audio.play_feedback(False)
                print(f"Game over. Score: {game.score}")
                return

            answer = timed_input("Your turn: ", remaining)
            if answer is None:
                print("\nTime is up.")
                audio.play_feedback(False)
                print(f"Game over. Score: {game.score}")
                return
            if valid_answer(answer):
                break
            print("Use only 1, 2, 3, or 4.")

        if not game.check_answer(answer):
            audio.play_feedback(False)
            print(f"Game over. Score: {game.score}")
            return

        audio.play_feedback(True)
        print(f"Correct. Score: {game.score}")


def choose_difficulty() -> str:
    print("\nChoose difficulty:")
    print("1. Easy (20-second input timer)")
    print("2. Medium")
    print("3. Hard (5-second input timer)")

    choices = {"1": "easy", "2": "medium", "3": "hard"}
    while True:
        choice = input("> ").strip()
        if choice in choices:
            selected = choices[choice]
            print(f"{DIFFICULTIES[selected].name} mode selected.")
            return selected
        print("Choose 1, 2, or 3.")


def timed_input(prompt: str, timeout: float) -> str | None:
    deadline = time.monotonic() + timeout
    print(f"Time remaining: {timeout:.0f}s")
    print(prompt, end="", flush=True)
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            print()
            return None

        sys.stdout.write(f"\033[s\033[1A\033[2K\rTime remaining: {remaining:.0f}s\033[u")
        sys.stdout.flush()
        ready, _, _ = select.select([sys.stdin], [], [], min(1.0, remaining))
        if ready:
            return sys.stdin.readline().strip()


def main() -> None:
    while True:
        print("\n1. Play\n2. Tutorial\nQ. Quit")
        choice = input("> ").strip().lower()

        try:
            if choice == "1":
                play_game()
            elif choice == "2":
                tutorial()
            elif choice == "q":
                print("Bye")
                return
            else:
                print("Choose 1, 2, or Q.")
        except (ImportError, OSError) as error:
            print(f"Audio unavailable: {error}")


if __name__ == "__main__":
    main()

import audio


def main() -> None:
    print("1-4: tone | D: demo | Q: quit")

    while True:
        choice = input("> ").strip().lower()
        if choice == "q":
            print("Bye")
            return

        try:
            if choice == "d":
                audio.play_demo()
                continue
            if choice in audio.KEY_FREQUENCIES:
                audio.play_tone(choice)
                continue
        except (ImportError, OSError) as error:
            print(f"Audio unavailable: {error}")
            continue

        print("Use 1, 2, 3, 4, D, or Q.")


if __name__ == "__main__":
    main()

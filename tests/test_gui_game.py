import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from echo_sequence import gui


class FakeSpeechQueue:
    def __init__(self):
        self.messages = []
        self.error = None
        self.is_busy = False

    def say(self, text):
        self.messages.append(text)

    def close(self):
        pass


class FakeSound:
    def __init__(self, played_sounds):
        self.played_sounds = played_sounds

    def play(self):
        self.played_sounds.append(True)

    def get_length(self):
        return 0.1


def create_game(monkeypatch):
    monkeypatch.setattr(gui, "SpeechQueue", FakeSpeechQueue)
    return gui.SimonPygame()


def test_arrow_navigation_settings_and_speech_announcement(monkeypatch):
    game = create_game(monkeypatch)
    try:
        assert game.speech.messages[-1] == "Play"
        game.handle_keydown(pygame.K_DOWN)
        assert game.speech.messages[-1] == "Settings"
        game.handle_keydown(pygame.K_RETURN)
        assert game.state == "settings"
        game.handle_keydown(pygame.K_RIGHT)
        assert game.difficulty == "hard"
        assert game.speech.messages[-1] == "Difficulty: Hard"
        game.handle_keydown(pygame.K_DOWN)
        game.handle_keydown(pygame.K_RIGHT)
        assert game.speech_enabled is False
        assert game.speech.messages[-1] == "Speech off"
        game.handle_keydown(pygame.K_ESCAPE)
        assert game.state == "menu"
    finally:
        game.speech.close()
        pygame.quit()


def test_menu_keypress_keeps_event_loop_running(monkeypatch):
    game = create_game(monkeypatch)
    try:
        assert game.PLAY_OPTIONS[:2] == ("Endless", "Time")
        assert game.handle_keydown(pygame.K_DOWN) is True
        assert game.option_index == 1
        assert game.handle_keydown(pygame.K_RETURN) is True
        assert game.state == "settings"
    finally:
        game.speech.close()
        pygame.quit()


def test_gui_loads_audio_through_audio_module(monkeypatch):
    loaded_sounds = {key: object() for key in "1234"}
    success_sound = object()
    failure_sound = object()
    monkeypatch.setattr(
        gui.audio,
        "load_game_sounds",
        lambda: (loaded_sounds, success_sound, failure_sound),
    )
    game = create_game(monkeypatch)
    try:
        assert game.sounds is loaded_sounds
        assert game.success_sound is success_sound
        assert game.failure_sound is failure_sound
    finally:
        game.speech.close()
        pygame.quit()


def test_menu_back_restores_parent_selection(monkeypatch):
    game = create_game(monkeypatch)
    try:
        game.handle_keydown(pygame.K_DOWN)
        game.handle_keydown(pygame.K_RETURN)
        assert game.state == "settings"

        game.handle_keydown(pygame.K_DOWN)
        game.handle_keydown(pygame.K_DOWN)
        game.handle_keydown(pygame.K_RETURN)
        assert game.state == "menu"
        assert game.option_index == 1
        assert game.speech.messages[-1] == "Settings"
    finally:
        game.speech.close()
        pygame.quit()


def test_gui_draws_each_screen(monkeypatch):
    game = create_game(monkeypatch)
    try:
        for state in ("menu", "play_menu", "settings", "tutorial"):
            game.state = state
            game.draw()

        game.start_game()
        game.draw()
        finish_sequence_display(game)
        game.draw()
        game.finish_game(False)
        game.draw()
    finally:
        game.speech.close()
        pygame.quit()


def test_game_accepts_arrow_keys_and_progresses_round(monkeypatch):
    game = create_game(monkeypatch)
    try:
        game.start_game()
        game.update(5)
        assert game.state == "waiting"
        key_events = {
            "1": pygame.K_UP,
            "2": pygame.K_RIGHT,
            "3": pygame.K_DOWN,
            "4": pygame.K_LEFT,
        }
        for key in game.sequence:
            game.handle_keydown(key_events[key])
        assert game.score == 1
        assert game.state == "result"
        game.update(0)
        game.update(1.1)
        assert game.state == "showing"
        assert len(game.sequence) == 2
    finally:
        game.speech.close()
        pygame.quit()


def test_game_accepts_number_keys_and_progresses_round(monkeypatch):
    game = create_game(monkeypatch)
    try:
        game.start_game()
        game.update(5)
        assert game.state == "waiting"

        number_keys = {
            "1": pygame.K_1,
            "2": pygame.K_2,
            "3": pygame.K_3,
            "4": pygame.K_4,
        }
        for value in game.sequence:
            game.handle_keydown(number_keys[value])

        assert game.score == 1
        assert game.state == "result"
    finally:
        game.speech.close()
        pygame.quit()


def test_game_waits_for_speech_before_starting_sequence(monkeypatch):
    game = create_game(monkeypatch)
    played_sounds = []
    try:
        for key in game.sounds:
            monkeypatch.setitem(game.sounds, key, FakeSound(played_sounds))

        game.speech.is_busy = True
        game.start_game()
        assert game.state == "showing"
        assert game.flash_pending is True
        assert played_sounds == []

        game.update(5)
        assert game.flash_index == 0
        assert played_sounds == []

        game.speech.is_busy = False
        game.update(0)
        assert game.flash_pending is False
        assert game.active_key is not None
        assert played_sounds == [True]
    finally:
        game.speech.close()
        pygame.quit()


def test_game_pauses_input_and_countdown_while_speech_is_active(monkeypatch):
    game = create_game(monkeypatch)
    played_sounds = []
    try:
        for key in game.sounds:
            monkeypatch.setitem(game.sounds, key, FakeSound(played_sounds))
        game.start_game()
        finish_sequence_display(game)
        assert game.state == "waiting"
        played_sounds.clear()
        time_left = game.time_left

        game.speech.is_busy = True
        game.update(time_left + 1)
        game.receive_key("1")
        assert game.state == "waiting"
        assert game.time_left == time_left
        assert game.player_input == ""
        assert played_sounds == []
    finally:
        game.speech.close()
        pygame.quit()


def test_feedback_sound_waits_until_speech_finishes(monkeypatch):
    game = create_game(monkeypatch)
    played_sounds = []
    try:
        game.start_game()
        game.finish_game(True)
        game.pending_feedback = FakeSound(played_sounds)
        result_left = game.result_left

        assert game.speech.messages == ["Play"]
        game.speech.is_busy = True
        game.update(5)
        assert played_sounds == []
        assert game.result_left == result_left

        game.speech.is_busy = False
        game.update(0)
        assert played_sounds == [True]
        assert game.result_left == result_left
    finally:
        game.speech.close()
        pygame.quit()


def test_next_endless_sequence_is_not_delayed_by_result_speech(monkeypatch):
    game = create_game(monkeypatch)
    played_sounds = []
    try:
        for key in game.sounds:
            monkeypatch.setitem(game.sounds, key, FakeSound(played_sounds))

        game.start_game()
        finish_sequence_display(game)
        enter_sequence(game)
        assert game.state == "result"
        assert game.speech.messages == ["Play"]

        advance_result(game)
        assert game.state == "showing"
        assert len(game.sequence) == 2
        assert played_sounds
        assert game.speech.messages == ["Play"]
    finally:
        game.speech.close()
        pygame.quit()


def finish_sequence_display(game):
    while game.state == "showing":
        game.update(1.0)


def advance_result(game):
    game.update(0)
    game.update(1.1)


def enter_sequence(game):
    key_events = {
        "1": pygame.K_1,
        "2": pygame.K_2,
        "3": pygame.K_3,
        "4": pygame.K_4,
    }
    for key in game.sequence:
        game.handle_keydown(key_events[key])


def test_time_mode_uses_ten_independent_four_note_rounds(monkeypatch):
    game = create_game(monkeypatch)
    try:
        game.start_time_mode()
        assert game.time_mode.round_number == 1
        assert len(game.sequence) == game.time_mode.SEQUENCE_LENGTH
        finish_sequence_display(game)
        assert game.state == "waiting"

        enter_sequence(game)
        assert game.score == 1
        assert game.state == "result"
        advance_result(game)

        assert game.time_mode.round_number == 2
        assert len(game.sequence) == game.time_mode.SEQUENCE_LENGTH
        assert game.score == 1
        assert game.state == "showing"
    finally:
        game.speech.close()
        pygame.quit()


def test_time_mode_timeout_uses_attempts_and_continues(monkeypatch):
    game = create_game(monkeypatch)
    try:
        game.start_time_mode()
        finish_sequence_display(game)
        assert game.state == "waiting"

        game.update(game.time_left + 0.1)
        assert game.state == "result"
        assert game.time_mode.attempts_left == game.time_mode.game.max_attempts - 1

        advance_result(game)
        assert game.time_mode.round_number == 2
        assert len(game.sequence) == game.time_mode.SEQUENCE_LENGTH
        assert game.state == "showing"
    finally:
        game.speech.close()
        pygame.quit()


def test_time_mode_finishes_after_ten_rounds(monkeypatch):
    game = create_game(monkeypatch)
    try:
        game.start_time_mode()
        for round_number in range(1, game.time_mode.TOTAL_ROUNDS + 1):
            finish_sequence_display(game)
            enter_sequence(game)
            assert game.score == round_number
            if round_number < game.time_mode.TOTAL_ROUNDS:
                advance_result(game)

        advance_result(game)
        assert game.state == "game_over"
        assert "Score: 10/10" in game.result_message
    finally:
        game.speech.close()
        pygame.quit()

import pytest

from echo_sequence.modes.endless import EndlessMode


class FixedRandom:
    def __init__(self, keys):
        self.keys = iter(keys)

    def choice(self, _options):
        return next(self.keys)


def test_endless_mode_grows_sequence_and_scores_success():
    mode = EndlessMode("medium")
    mode.game.rng = FixedRandom(["1", "3"])

    assert mode.start_round() == ["1"]
    mode.begin_input()
    assert mode.receive_key("1") is True
    assert mode.score == 1

    assert mode.start_round() == ["1", "3"]
    assert mode.score == 1


def test_endless_mode_ends_on_first_incorrect_key():
    mode = EndlessMode("medium")
    mode.game.rng = FixedRandom(["1"])
    mode.start_round()
    mode.begin_input()

    assert mode.receive_key("2") is False
    assert mode.game.game_over is True
    assert mode.accepting_input is False


def test_endless_mode_accepts_sequence_one_key_at_a_time():
    mode = EndlessMode("medium")
    mode.game.rng = FixedRandom(["1", "3"])
    mode.start_round()
    mode.start_round()
    mode.begin_input()

    assert mode.receive_key("1") is None
    assert mode.receive_key("3") is True
    assert mode.score == 1


def test_endless_mode_ends_immediately_on_wrong_key_in_long_sequence():
    mode = EndlessMode("medium")
    mode.game.rng = FixedRandom(["1", "3"])
    mode.start_round()
    mode.start_round()
    mode.begin_input()

    assert mode.receive_key("1") is None
    assert mode.receive_key("2") is False
    assert mode.game.game_over is True


def test_endless_mode_timeout_ends_game_once():
    mode = EndlessMode("medium")
    mode.game.rng = FixedRandom(["1"])
    mode.start_round()
    mode.begin_input()

    assert mode.update(9.9) is False
    assert mode.update(0.2) is True
    assert mode.game.game_over is True
    assert mode.update(0.2) is False
    assert mode.game.attempts_left == 0


def test_endless_mode_cannot_start_round_after_game_over():
    mode = EndlessMode("medium")
    mode.game.rng = FixedRandom(["1"])
    mode.start_round()
    mode.begin_input()
    assert mode.receive_key("2") is False

    with pytest.raises(RuntimeError, match="Cannot start a round"):
        mode.start_round()

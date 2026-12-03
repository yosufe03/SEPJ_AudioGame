import pytest

from echo_sequence.modes.time import TimeMode


class FixedRandom:
    def __init__(self, keys):
        self.keys = iter(keys)

    def choice(self, _options):
        return next(self.keys)


def test_time_mode_generates_independent_four_key_rounds():
    trial = TimeMode("medium")
    trial.game.rng = FixedRandom(["1", "2", "3", "4", "4", "3", "2", "1"])

    assert trial.start_round() == ["1", "2", "3", "4"]
    assert trial.start_round() == ["4", "3", "2", "1"]
    assert trial.round_number == 2
    assert trial.score == 0


def test_time_mode_shares_score_and_attempts_between_rounds():
    trial = TimeMode("medium")
    trial.game.rng = FixedRandom(["1", "2", "3", "4", "1", "1", "1", "1"])

    first_round = trial.start_round()
    assert trial.check_answer(first_round) is True
    assert trial.score == trial.BASE_SCORE
    assert trial.correct_rounds == 1

    second_round = trial.start_round()
    assert trial.check_answer(["2", "2", "2", "2"]) is False
    assert trial.score == trial.BASE_SCORE
    assert trial.attempts_left == trial.game.max_attempts - 1
    assert len(second_round) == trial.SEQUENCE_LENGTH


def test_time_mode_awards_more_points_for_a_faster_correct_answer():
    trial = TimeMode("easy")
    sequence = trial.start_round()
    trial.begin_input()
    trial.update(5, awaiting_input=True)

    assert trial.check_answer(sequence) is True
    assert trial.score == trial.BASE_SCORE + 15 * trial.POINTS_PER_SECOND_LEFT


def test_time_mode_round_timeout_uses_difficulty_input_limit():
    trial = TimeMode("hard")
    trial.start_round()
    trial.begin_input()

    assert trial.update(4.9, awaiting_input=True) is False
    assert trial.update(0.2, awaiting_input=True) is True
    assert trial.time_left == pytest.approx(-0.1)
    assert trial.elapsed == pytest.approx(5.1)


def test_time_mode_stops_after_ten_rounds():
    trial = TimeMode("easy")
    for _ in range(trial.TOTAL_ROUNDS):
        sequence = trial.start_round()
        assert trial.check_answer(sequence) is True

    assert trial.finished is True
    assert trial.rounds_completed == trial.TOTAL_ROUNDS
    assert trial.score == trial.TOTAL_ROUNDS * trial.BASE_SCORE
    with pytest.raises(RuntimeError, match="Cannot start another"):
        trial.start_round()

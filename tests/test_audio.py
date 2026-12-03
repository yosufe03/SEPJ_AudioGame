import numpy as np
import pytest

from audio import FEEDBACK_FREQUENCIES, KEY_FREQUENCIES, SAMPLE_RATE, generate_tone
from game import DIFFICULTIES, Game, valid_answer


def test_four_distinct_tone_keys_are_defined() -> None:
    assert list(KEY_FREQUENCIES) == ["1", "2", "3", "4"]
    assert len(set(KEY_FREQUENCIES.values())) == 4


def test_feedback_uses_different_pitches_than_gameplay() -> None:
    gameplay = set(KEY_FREQUENCIES.values())
    feedback = {
        frequency
        for frequencies in FEEDBACK_FREQUENCIES.values()
        for frequency in frequencies
    }

    assert gameplay.isdisjoint(feedback)


def test_feedback_has_distinct_success_and_failure_patterns() -> None:
    assert len(FEEDBACK_FREQUENCIES["success"]) == 3
    assert len(FEEDBACK_FREQUENCIES["failure"]) == 2
    assert FEEDBACK_FREQUENCIES["success"][0] < FEEDBACK_FREQUENCIES["success"][-1]
    assert FEEDBACK_FREQUENCIES["failure"][0] > FEEDBACK_FREQUENCIES["failure"][-1]


def test_generate_tone_has_expected_shape_and_range() -> None:
    tone = generate_tone(440.0, duration=0.1)

    assert tone.dtype == np.float32
    assert len(tone) == int(0.1 * SAMPLE_RATE)
    assert np.max(np.abs(tone)) <= 0.35
    assert np.max(np.abs(tone)) > 0


def test_generate_tone_rejects_invalid_duration() -> None:
    with pytest.raises(ValueError):
        generate_tone(440.0, duration=0)


def test_game_adds_one_sound_and_scores_correct_answers() -> None:
    game = Game(rng=type("FixedRng", (), {"choice": lambda self, keys: "2"})())

    assert game.next_round() == ["2"]
    assert game.check_answer("2")
    assert game.score == 1


def test_game_rejects_wrong_answer_and_keeps_score() -> None:
    game = Game(rng=type("FixedRng", (), {"choice": lambda self, keys: "2"})())
    game.next_round()

    assert not game.check_answer("1")
    assert game.score == 0


def test_game_reset_clears_sequence_and_score() -> None:
    game = Game(rng=type("FixedRng", (), {"choice": lambda self, keys: "2"})())
    game.next_round()
    game.check_answer("2")

    game.reset()

    assert game.sequence == []
    assert game.score == 0
    assert not game.game_over


def test_difficulty_modes_have_input_time_limits() -> None:
    assert DIFFICULTIES["easy"].input_timeout > DIFFICULTIES["medium"].input_timeout
    assert DIFFICULTIES["medium"].input_timeout > DIFFICULTIES["hard"].input_timeout
    assert DIFFICULTIES["easy"].tone_duration == DIFFICULTIES["hard"].tone_duration
    assert (
        DIFFICULTIES["easy"].delay_between_sounds
        == DIFFICULTIES["hard"].delay_between_sounds
    )


def test_game_over_blocks_new_rounds_until_reset() -> None:
    game = Game(rng=type("FixedRng", (), {"choice": lambda self, keys: "2"})())
    game.next_round()

    assert not game.check_answer("1")
    assert game.game_over

    with pytest.raises(RuntimeError):
        game.next_round()

    game.reset()
    assert game.next_round() == ["2"]


def test_invalid_answers_are_rejected() -> None:
    assert valid_answer("1234")
    assert not valid_answer("")
    assert not valid_answer("15")

import numpy as np
import pytest

from audio import KEY_FREQUENCIES, SAMPLE_RATE, generate_tone


def test_four_distinct_tone_keys_are_defined() -> None:
    assert list(KEY_FREQUENCIES) == ["1", "2", "3", "4"]
    assert len(set(KEY_FREQUENCIES.values())) == 4


def test_generate_tone_has_expected_shape_and_range() -> None:
    tone = generate_tone(440.0, duration=0.1)

    assert tone.dtype == np.float32
    assert len(tone) == int(0.1 * SAMPLE_RATE)
    assert np.max(np.abs(tone)) <= 0.35
    assert np.max(np.abs(tone)) > 0


def test_generate_tone_rejects_invalid_duration() -> None:
    with pytest.raises(ValueError):
        generate_tone(440.0, duration=0)

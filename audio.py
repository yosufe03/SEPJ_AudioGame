import time

import numpy as np

KEY_FREQUENCIES = {
    "1": 261.63,
    "2": 329.63,
    "3": 392.00,
    "4": 523.25,
}
FEEDBACK_FREQUENCIES = {
    "success": (659.25, 830.61, 987.77),
    "failure": (164.81, 123.47),
}
SAMPLE_RATE = 44_100
TONE_DURATION = 0.45
DELAY_BETWEEN_SOUNDS = 0.15


def generate_tone(frequency, duration=TONE_DURATION, sample_rate=SAMPLE_RATE):
    if duration <= 0:
        raise ValueError("Tone duration must be greater than zero")

    sample_count = max(int(duration * sample_rate), 1)
    index = np.arange(sample_count, dtype=np.float32)
    times = index / sample_rate
    envelope = np.clip(np.minimum(index / 256.0, (sample_count - index) / 256.0), 0.0, 1.0)
    samples = 0.35 * envelope * np.sin(2 * np.pi * frequency * times)
    return samples.astype(np.float32)


def play_tone(key, duration=TONE_DURATION):
    if key not in KEY_FREQUENCIES:
        raise ValueError(f"Unknown tone key: {key!r}")

    play_frequency(KEY_FREQUENCIES[key], duration=duration)


def play_sequence(
    sequence,
    duration=TONE_DURATION,
    delay_between_sounds=DELAY_BETWEEN_SOUNDS,
):
    for index, key in enumerate(sequence):
        play_tone(key, duration=duration)
        if index < len(sequence) - 1:
            time.sleep(delay_between_sounds)


def play_feedback(success):
    frequencies = FEEDBACK_FREQUENCIES["success" if success else "failure"]
    duration = 0.18 if success else 0.35
    for index, frequency in enumerate(frequencies):
        play_frequency(frequency, duration=duration, harmonics=not success)
        if index < len(frequencies) - 1:
            time.sleep(0.06 if success else 0.12)


def play_frequency(frequency, duration=TONE_DURATION, harmonics=False):
    import pygame

    try:
        if pygame.mixer.get_init() is None:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1)
        samples = generate_tone(frequency, duration)
        if harmonics:
            samples += generate_tone(frequency * 2, duration) * 0.2
            samples = np.clip(samples, -0.35, 0.35)
        samples = (samples * 32767).astype(np.int16)
        channel = pygame.mixer.Sound(buffer=samples.tobytes()).play()
        while channel and channel.get_busy():
            time.sleep(0.01)
    except pygame.error as error:
        raise OSError(f"Could not play audio: {error}") from error

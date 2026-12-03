from pathlib import Path
import sys

import pytest

from echo_sequence import audio
import main


def test_missing_playback_backend_is_reported_as_audio_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "pygame", None)

    with pytest.raises(audio.AudioPlaybackError, match="Unable to load game audio"):
        audio.load_game_sounds()


def test_load_game_sounds_loads_all_assets_as_reusable_sounds(
    monkeypatch, tmp_path
):
    import pygame

    filenames = ("1.mp3", "2.mp3", "3.mp3", "4.mp3", "success.mp3", "error.mp3")
    for filename in filenames:
        (tmp_path / filename).touch()
    monkeypatch.setattr(audio, "ASSETS_DIR", tmp_path)
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: True)
    monkeypatch.setattr(pygame.mixer, "Sound", lambda path: Path(path).name)

    keys, success, failure = audio.load_game_sounds()

    assert keys == {key: f"{key}.mp3" for key in "1234"}
    assert success == "success.mp3"
    assert failure == "error.mp3"


def test_load_game_sounds_reports_missing_assets(monkeypatch, tmp_path):
    monkeypatch.setattr(audio, "ASSETS_DIR", tmp_path)

    with pytest.raises(audio.AudioPlaybackError, match="Audio file not found"):
        audio.load_game_sounds()


def test_audio_failure_is_reported_by_launcher(monkeypatch, capsys):
    def unavailable():
        raise audio.AudioPlaybackError("device unavailable")

    monkeypatch.setattr(main, "run_game", unavailable)

    main.main()

    assert "Audio unavailable: device unavailable" in capsys.readouterr().out

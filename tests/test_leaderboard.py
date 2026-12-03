import json
from pathlib import Path

import pytest

from echo_sequence.leaderboard import LeaderboardEntry, LeaderboardStore


def test_default_leaderboard_file_is_in_project_root():
    assert LeaderboardStore().path == (
        Path(__file__).resolve().parents[1] / "leaderboard.json"
    )


def test_leaderboards_persist_and_rank_time_scores_by_elapsed(tmp_path):
    path = tmp_path / "scores.json"
    store = LeaderboardStore(path)
    store.add_score("time", "medium", "Slow", 8, 42.0)
    store.add_score("time", "medium", "Fast", 8, 36.0)
    store.add_score("time", "medium", "Champion", 9, 50.0)
    store.add_score("endless", "medium", "Echo", 3)

    reloaded = LeaderboardStore(path)
    assert reloaded.get_scores("time", "medium") == [
        LeaderboardEntry("Champion", 9, 50.0),
        LeaderboardEntry("Fast", 8, 36.0),
        LeaderboardEntry("Slow", 8, 42.0),
    ]
    assert [entry.name for entry in reloaded.get_scores("endless", "medium")] == [
        "Echo"
    ]
    assert reloaded.get_scores("time", "easy") == []


def test_leaderboard_keeps_only_ten_highest_scores(tmp_path):
    store = LeaderboardStore(tmp_path / "scores.json")
    for score in range(12):
        store.add_score("endless", "easy", f"Player {score}", score)

    scores = store.get_scores("endless", "easy")
    assert len(scores) == 10
    assert [entry.score for entry in scores] == list(range(11, 1, -1))


def test_loaded_boards_are_sorted_by_score_descending(tmp_path):
    path = tmp_path / "scores.json"
    path.write_text(
        json.dumps(
            {
                "boards": {
                    "endless:easy": [
                        {"name": "Low", "score": 2, "elapsed": None},
                        {"name": "High", "score": 9, "elapsed": None},
                    ],
                    "time:easy": [
                        {"name": "Slow", "score": 8, "elapsed": 40.0},
                        {"name": "Champion", "score": 10, "elapsed": 50.0},
                        {"name": "Fast", "score": 8, "elapsed": 30.0},
                    ],
                }
            }
        )
    )
    store = LeaderboardStore(path)

    assert [entry.score for entry in store.get_scores("endless", "easy")] == [9, 2]
    assert [
        (entry.score, entry.name)
        for entry in store.get_scores("time", "easy")
    ] == [(10, "Champion"), (8, "Fast"), (8, "Slow")]


@pytest.mark.parametrize(
    ("mode", "difficulty", "name", "score", "elapsed"),
    [
        ("unknown", "easy", "Player", 1, None),
        ("time", "unknown", "Player", 1, None),
        ("time", "easy", "  ", 1, None),
        ("time", "easy", "Player", -1, None),
        ("time", "easy", "Player", 1, float("inf")),
    ],
)
def test_leaderboard_rejects_invalid_entries(
    tmp_path, mode, difficulty, name, score, elapsed
):
    store = LeaderboardStore(tmp_path / "scores.json")
    with pytest.raises(ValueError):
        store.add_score(mode, difficulty, name, score, elapsed)


def test_leaderboard_reports_malformed_persisted_data(tmp_path):
    path = tmp_path / "scores.json"
    path.write_text(json.dumps({"boards": {"time:easy": [{"name": "Bad"}]}}))

    with pytest.raises(ValueError, match="invalid score entry"):
        LeaderboardStore(path).get_scores("time", "easy")

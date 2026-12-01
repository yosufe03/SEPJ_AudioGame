"""Local persistent scoreboards for Echo Sequence."""

from __future__ import annotations

import json
import math
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path


MODES = ("endless", "time")
DIFFICULTIES = ("easy", "medium", "hard")
MAX_ENTRIES = 10


@dataclass(frozen=True)
class LeaderboardEntry:
    name: str
    score: int
    elapsed: float | None = None


class LeaderboardStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (
            Path(__file__).resolve().parent.parent / "leaderboard.json"
        )

    def get_scores(self, mode: str, difficulty: str) -> list[LeaderboardEntry]:
        self._validate_board(mode, difficulty)
        return sorted(
            self._read_entries().get(self._board_key(mode, difficulty), []),
            key=self._score_order,
        )

    def add_score(
        self,
        mode: str,
        difficulty: str,
        name: str,
        score: int,
        elapsed: float | None = None,
    ) -> list[LeaderboardEntry]:
        self._validate_board(mode, difficulty)
        name = name.strip()
        if not name:
            raise ValueError("Player name cannot be empty")
        if type(score) is not int or score < 0:
            raise ValueError("Score must be a non-negative integer")
        if not self._valid_elapsed(elapsed):
            raise ValueError("Elapsed time must be a finite non-negative number")

        entries = self._read_entries()
        key = self._board_key(mode, difficulty)
        board = entries.setdefault(key, [])
        board.append(
            LeaderboardEntry(
                name[:16],
                score,
                float(elapsed) if elapsed is not None else None,
            )
        )
        board.sort(key=self._score_order)
        del board[MAX_ENTRIES:]
        self._write_entries(entries)
        return board.copy()

    def _read_entries(self) -> dict[str, list[LeaderboardEntry]]:
        if not self.path.exists():
            return {}

        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("boards"), dict):
            raise ValueError("Leaderboard file has an invalid format")

        boards: dict[str, list[LeaderboardEntry]] = {}
        for key, board in data["boards"].items():
            if not isinstance(key, str) or not isinstance(board, list):
                raise ValueError("Leaderboard file has an invalid board")
            validated: list[LeaderboardEntry] = []
            for entry in board:
                if (
                    not isinstance(entry, dict)
                    or not isinstance(entry.get("name"), str)
                    or type(entry.get("score")) is not int
                    or entry["score"] < 0
                    or not self._valid_elapsed(entry.get("elapsed"))
                ):
                    raise ValueError("Leaderboard file has an invalid score entry")
                validated.append(
                    LeaderboardEntry(
                        entry["name"],
                        entry["score"],
                        entry.get("elapsed"),
                    )
                )
            boards[key] = validated
        return boards

    def _write_entries(self, entries: dict[str, list[LeaderboardEntry]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                json.dump(
                    {
                        "boards": {
                            key: [asdict(entry) for entry in board]
                            for key, board in entries.items()
                        }
                    },
                    temporary_file,
                    indent=2,
                )
                temporary_file.write("\n")
            os.replace(temporary_path, self.path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    @staticmethod
    def _board_key(mode: str, difficulty: str) -> str:
        return f"{mode}:{difficulty}"

    @staticmethod
    def _score_order(entry: LeaderboardEntry) -> tuple[int, float]:
        elapsed = entry.elapsed if entry.elapsed is not None else math.inf
        return -entry.score, elapsed

    @staticmethod
    def _validate_board(mode: str, difficulty: str) -> None:
        if mode not in MODES:
            raise ValueError(f"Unknown game mode: {mode!r}")
        if difficulty not in DIFFICULTIES:
            raise ValueError(f"Unknown difficulty: {difficulty!r}")

    @staticmethod
    def _valid_elapsed(elapsed: object) -> bool:
        return (
            elapsed is None
            or (
                isinstance(elapsed, (int, float))
                and not isinstance(elapsed, bool)
                and math.isfinite(elapsed)
                and elapsed >= 0
            )
        )

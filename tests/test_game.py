import pytest

from echo_sequence.game import Game


class FixedRandom:
    def __init__(self, keys):
        self.keys = iter(keys)

    def choice(self, _options):
        return next(self.keys)


def test_sequence_grows_by_one_and_returns_a_copy():
    game = Game(rng=FixedRandom(["1", "3"]))

    first_round = game.next_round()
    assert first_round == ["1"]
    first_round.append("4")

    assert game.next_round() == ["1", "3"]
    assert game.sequence == ["1", "3"]


def test_correct_answer_increments_score():
    game = Game(rng=FixedRandom(["2"]))
    sequence = game.next_round()

    assert game.check_answer(sequence) is True
    assert game.score == 1
    assert game.game_over is False


@pytest.mark.parametrize("answer", ["21", "13", "1", "123", "1x"])
def test_wrong_answers_decrement_attempts(answer):
    # Using default medium difficulty (5 attempts)
    game = Game(rng=FixedRandom(["1", "2", "3"]))
    game.next_round()
    game.next_round()

    initial_attempts = game.attempts_left
    assert game.check_answer(answer) is False
    assert game.score == 0
    # After a wrong answer attempts should decrement but not end the game unless zero
    assert game.attempts_left == initial_attempts - 1
    assert game.game_over is (game.attempts_left == 0)
    # Ensure next round is still possible unless attempts exhausted
    if not game.game_over:
        game.next_round()


def test_reset_starts_a_new_game():
    game = Game(rng=FixedRandom(["1", "2"]))
    game.next_round()
    game.check_answer("wrong")

    game.reset()

    assert game.sequence == []
    assert game.score == 0
    assert game.game_over is False
    assert game.next_round() == ["2"]

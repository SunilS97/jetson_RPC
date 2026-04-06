"""Unit tests for the Rock-Paper-Scissors game logic."""

import pytest
from game.rock_paper_scissors import Move, Outcome, determine_outcome, play_round


class TestDetermineOutcome:
    def test_rock_beats_scissors(self):
        assert determine_outcome(Move.ROCK, Move.SCISSORS) == Outcome.WIN

    def test_scissors_beats_paper(self):
        assert determine_outcome(Move.SCISSORS, Move.PAPER) == Outcome.WIN

    def test_paper_beats_rock(self):
        assert determine_outcome(Move.PAPER, Move.ROCK) == Outcome.WIN

    def test_rock_loses_to_paper(self):
        assert determine_outcome(Move.ROCK, Move.PAPER) == Outcome.LOSE

    def test_paper_loses_to_scissors(self):
        assert determine_outcome(Move.PAPER, Move.SCISSORS) == Outcome.LOSE

    def test_scissors_loses_to_rock(self):
        assert determine_outcome(Move.SCISSORS, Move.ROCK) == Outcome.LOSE

    def test_rock_draw(self):
        assert determine_outcome(Move.ROCK, Move.ROCK) == Outcome.DRAW

    def test_paper_draw(self):
        assert determine_outcome(Move.PAPER, Move.PAPER) == Outcome.DRAW

    def test_scissors_draw(self):
        assert determine_outcome(Move.SCISSORS, Move.SCISSORS) == Outcome.DRAW


class TestPlayRound:
    def test_returns_expected_keys(self):
        result = play_round("rock")
        assert set(result.keys()) == {"player", "ai", "outcome"}

    def test_player_move_reflected(self):
        result = play_round("paper")
        assert result["player"] == "paper"

    def test_ai_move_is_valid(self):
        result = play_round("scissors")
        assert result["ai"] in ("rock", "paper", "scissors")

    def test_outcome_is_valid(self):
        result = play_round("rock")
        assert result["outcome"] in ("win", "lose", "draw")

    def test_case_insensitive(self):
        result = play_round("ROCK")
        assert result["player"] == "rock"

    def test_invalid_move_raises(self):
        with pytest.raises(ValueError):
            play_round("invalid_move")

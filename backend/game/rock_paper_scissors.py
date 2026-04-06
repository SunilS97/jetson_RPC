"""Rock-Paper-Scissors game logic (pure Python, no I/O)."""

import random
from enum import Enum


class Move(str, Enum):
    ROCK = "rock"
    PAPER = "paper"
    SCISSORS = "scissors"


class Outcome(str, Enum):
    WIN = "win"
    LOSE = "lose"
    DRAW = "draw"


# Lookup: winner[player] beats winner[player]'s key
_BEATS: dict[Move, Move] = {
    Move.ROCK: Move.SCISSORS,
    Move.SCISSORS: Move.PAPER,
    Move.PAPER: Move.ROCK,
}


def get_ai_move() -> Move:
    """Return a random AI move."""
    return random.choice(list(Move))


def determine_outcome(player: Move, ai: Move) -> Outcome:
    """
    Compare the player's move against the AI's move.

    Returns
    -------
    Outcome.WIN  if the player beats the AI
    Outcome.LOSE if the AI beats the player
    Outcome.DRAW if both moves are equal
    """
    if player == ai:
        return Outcome.DRAW
    if _BEATS[player] == ai:
        return Outcome.WIN
    return Outcome.LOSE


def play_round(player_move: str) -> dict:
    """
    Play one round of Rock-Paper-Scissors.

    Parameters
    ----------
    player_move : str
        One of "rock", "paper", "scissors" (case-insensitive).

    Returns
    -------
    dict with keys: player, ai, outcome
    """
    player = Move(player_move.lower())
    ai = get_ai_move()
    outcome = determine_outcome(player, ai)
    return {"player": player.value, "ai": ai.value, "outcome": outcome.value}

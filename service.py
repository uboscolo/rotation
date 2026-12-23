"""Shared game-planning services for CLI and UI entrypoints."""

import tomllib
from dataclasses import dataclass

from formation import FORMATIONS, Formation
from game import Game
from lineup import (
    DEFAULT_CHANGE_PENALTY,
    DEFAULT_REPEAT_PENALTY,
    assign_positions,
    optimize_positions,
)
from planner import Planner
from player import Player
from position import Position
from team import Team


@dataclass
class Roster:
    """Game-day roster used to build a team."""

    players: list[str]
    goalkeeper: str
    goalkeeper_subs: list[str]


@dataclass
class GamePlan:
    """The objects and names needed to render a completed game plan."""

    team: Team
    game: Game
    favorites: dict[str, list[Position]]
    player_names: list[str]


def load_database_player_names(path: str) -> list[str]:
    """Loads the player names in database file order."""
    with open(path, "rb") as handle:
        data = tomllib.load(handle)
    return list(data)


def load_favorites(path: str) -> dict[str, list[Position]]:
    """Loads each player's favorite positions, in preference order."""
    with open(path, "rb") as handle:
        data = tomllib.load(handle)
    return {
        name: [Position(code) for code in entry.get("favorites", [])]
        for name, entry in data.items()
    }


def pick_formation(num_active_players: int) -> Formation:
    """Returns the known formation matching the active-player count."""
    num_field_players = num_active_players - 1
    for formation in FORMATIONS.values():
        if formation.num_players == num_field_players:
            return formation
    raise ValueError(
        f"No known formation for {num_field_players} field players. "
        f"Known formations: {list(FORMATIONS)}."
    )


def build_team(
    name: str,
    roster: Roster,
    favorites: dict[str, list[Position]],
    num_active_players: int,
) -> Team:
    """Creates a team and assigns initial positions from the favorites."""
    missing = [
        player_name
        for player_name in [roster.goalkeeper, *roster.players]
        if player_name not in favorites
    ]
    if missing:
        raise ValueError(f"Players missing from the database: {missing}")

    team = Team(name, num_active_players)
    team.formation = pick_formation(num_active_players)

    goalkeeper = Player(roster.goalkeeper)
    team.add_player(goalkeeper)
    for player_name in roster.players:
        team.add_player(Player(player_name))
    team.set_goalkeeper(goalkeeper)

    assign_positions(team, favorites)
    optimize_positions(team, favorites)
    return team


def create_game_plan(
    name: str,
    database_path: str,
    starting_goalkeeper: str,
    field_players: list[str],
    goalkeeper_subs: list[str],
    num_active_players: int,
    periods_per_half: int = Game.DEFAULT_PERIODS_PER_HALF,
    repeat_penalty: int = DEFAULT_REPEAT_PENALTY,
    change_penalty: int = DEFAULT_CHANGE_PENALTY,
) -> GamePlan:
    """Builds and plans a game from user selections."""
    if starting_goalkeeper in field_players:
        raise ValueError("The starting goalkeeper must not be listed as a field player.")

    invalid_subs = [
        name
        for name in goalkeeper_subs
        if name not in field_players and name != starting_goalkeeper
    ]
    if invalid_subs:
        raise ValueError(f"Goalkeeper substitutes are not in the roster: {invalid_subs}")

    favorites = load_favorites(database_path)
    roster = Roster(
        players=list(field_players),
        goalkeeper=starting_goalkeeper,
        goalkeeper_subs=list(goalkeeper_subs),
    )
    team = build_team(name, roster, favorites, num_active_players)
    player_names = [player.name for player in team.active_players + team.bench]
    game = Game(periods_per_half)
    Planner(
        team,
        game,
        goalkeeper_subs,
        favorites,
        repeat_penalty=repeat_penalty,
        change_penalty=change_penalty,
    ).plan()

    return GamePlan(team, game, favorites, player_names)

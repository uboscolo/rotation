"""Builds a team from a roster and a player database.

Usage:
    python main.py input_data/default.toml database/B5_dynamo.toml 9

The goalkeeper is added first and starts in goal. The first N players from
the roster (goalkeeper included) become active, the rest go to the bench.
The formation matching N is picked automatically and active field players
are assigned positions according to their favorites: everyone's first
choice is honored where possible, then second choices, and so on. Players
left without a favorite slot fill whatever is still open.
"""

import argparse
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from formation import FORMATIONS, Formation
from player import Player
from position import Position
from team import Team


@dataclass
class Roster:
    """Game-day roster loaded from the input TOML file."""

    players: list[str]
    goalkeeper: str
    goalkeeper_subs: list[str] = field(default_factory=list)


def load_roster(path: str) -> Roster:
    """
    Loads the game-day roster.

    Raises:
        ValueError: If the goalkeeper is also listed as a field player, or
            a goalkeeper sub is not in the players list.
    """
    with open(path, "rb") as handle:
        data = tomllib.load(handle)
    roster = Roster(
        players=list(data["players"]),
        goalkeeper=data["goalkeeper"],
        goalkeeper_subs=list(data.get("goalkeeper_subs", [])),
    )
    if roster.goalkeeper in roster.players:
        raise ValueError(
            f"Goalkeeper {roster.goalkeeper} must not be listed in players."
        )
    missing_subs = [sub for sub in roster.goalkeeper_subs if sub not in roster.players]
    if missing_subs:
        raise ValueError(f"Goalkeeper subs not in players: {missing_subs}")
    return roster


def load_favorites(path: str) -> dict[str, list[Position]]:
    """Loads each player's favorite positions, in order of preference."""
    with open(path, "rb") as handle:
        data = tomllib.load(handle)
    return {
        name: [Position(code) for code in entry.get("favorites", [])]
        for name, entry in data.items()
    }


def pick_formation(num_active_players: int) -> Formation:
    """
    Returns the known formation whose size matches the number of field players.

    Raises:
        ValueError: If no known formation fits.
    """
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
    """
    Creates the team, fills it from the roster and assigns positions.

    Raises:
        ValueError: If a roster player is missing from the database.
    """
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
    return team


def assign_positions(team: Team, favorites: dict[str, list[Position]]) -> None:
    """
    Assigns a formation slot to each active field player.

    Walks preference ranks in order: every player gets their first choice
    if it is free, then unassigned players get their second choice, etc.
    Players with no free favorite take the remaining open slots.
    """
    open_slots: list[Position] = team.formation.positions
    unassigned: list[Player] = [
        player for player in team.active_players if player.position is None
    ]
    max_rank = max((len(favorites[player.name]) for player in unassigned), default=0)

    for rank in range(max_rank):
        for player in list(unassigned):
            player_favorites = favorites[player.name]
            if rank >= len(player_favorites):
                continue
            wanted = player_favorites[rank]
            if wanted in open_slots:
                player.position = wanted
                open_slots.remove(wanted)
                unassigned.remove(player)

    for player in unassigned:
        player.position = open_slots.pop(0)


def preference_rank(player: Player, favorites: dict[str, list[Position]]) -> str:
    """Describes how well a player's assigned position matches their favorites."""
    player_favorites = favorites.get(player.name, [])
    if player.position in player_favorites:
        return f"choice #{player_favorites.index(player.position) + 1}"
    return "not a favorite"


def print_team(team: Team, favorites: dict[str, list[Position]]) -> None:
    """Prints the active lineup and the bench."""
    print(f"Team: {team.name}  ({team.num_active_players} active, formation {team.formation.name})")
    print()
    print("Active:")
    for player in team.active_players:
        detail = "goalkeeper" if player.position is Position.GK else preference_rank(player, favorites)
        print(f"  {player.position.value:<3} {player.name:<10} ({detail})")
    print()
    print("Bench:")
    for player in team.bench:
        print(f"      {player.name}")
    if not team.bench:
        print("      (empty)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a team from a roster and a player database.")
    parser.add_argument("roster", help="Game-day roster TOML (input_data/*.toml).")
    parser.add_argument("db", help="Player database TOML (database/*.toml).")
    parser.add_argument(
        "num_active_players",
        type=int,
        choices=Team.ALLOWED_ACTIVE_PLAYERS,
        help="Number of active players on the field.",
    )
    parser.add_argument("--name", help="Team name (default: database file name).")
    args = parser.parse_args()

    name = args.name or Path(args.db).stem
    try:
        roster = load_roster(args.roster)
        favorites = load_favorites(args.db)
        team = build_team(name, roster, favorites, args.num_active_players)
    except (OSError, KeyError, ValueError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print_team(team, favorites)
    return 0


if __name__ == "__main__":
    sys.exit(main())

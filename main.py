"""Builds a team from a roster and a player database.

Usage:
    python main.py --players_file input_data/default_B5.toml \
                   --players_db database/B5_dynamo.toml \
                   --num_active_players 9

The goalkeeper is added first and starts in goal. The first N players from
the roster (goalkeeper included) become active, the rest go to the bench.
The formation matching N is picked automatically and active field players
are assigned positions according to their favorites: a greedy pass honors
first choices where possible, then second choices, and so on; an optimizer
then searches all assignments and keeps the one with the lowest total
preference cost (first choice = 0, second = 1, ..., non-favorite = big
penalty).
"""

import argparse
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from formation import FORMATIONS, Formation
from game import Game
from lineup import (
    DEFAULT_CHANGE_PENALTY,
    DEFAULT_REPEAT_PENALTY,
    assign_positions,
    optimize_positions,
    snapshot_cost,
)
from planner import Planner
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

    ``goalkeeper_subs`` holds one name per goalkeeper block after the
    starter's; repeating a name keeps that player in goal for several
    consecutive blocks, and the starting goalkeeper may appear too.

    Raises:
        ValueError: If the goalkeeper is also listed as a field player, or
            a goalkeeper sub is neither in the players list nor the
            starting goalkeeper.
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
    missing_subs = [
        sub
        for sub in roster.goalkeeper_subs
        if sub not in roster.players and sub != roster.goalkeeper
    ]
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
    optimize_positions(team, favorites)
    return team


def print_game(
    team: Team, game: Game, player_names: list[str], favorites: dict[str, list[Position]]
) -> None:
    """
    Prints the game plan: one table per half with a row per player and a
    column per period, a preference-cost row, and a playing-time summary.
    """
    print(
        f"Team: {team.name}  ({team.num_active_players} active, "
        f"formation {team.formation.name}, {game.num_periods} periods)"
    )
    name_width = max(len("Player"), *(len(name) for name in player_names))
    played = {name: 0 for name in player_names}
    for half in game.halves:
        print()
        print(f"Half {half.number}")
        header = f"{'Player':<{name_width}}"
        for period in half.periods:
            header += f"  P{period.number:<3}"
        print(header)
        print("-" * len(header))
        for name in player_names:
            row = f"{name:<{name_width}}"
            for period in half.periods:
                position = period.lineup.get(name)
                if position is None:
                    row += f"  {'-':<4}"
                else:
                    row += f"  {position.value:<4}"
                    played[name] += 1
            print(row)
        print("-" * len(header))
        cost_row = f"{'Cost':<{name_width}}"
        for period in half.periods:
            cost_row += f"  {snapshot_cost(period.lineup, favorites):<4}"
        print(cost_row)
    print()
    print("Preference cost: 0 = every field player on their first choice.")
    print()
    print("Periods played:")
    for count in sorted(set(played.values())):
        names = [name for name in player_names if played[name] == count]
        print(f"  {count}: {', '.join(names)}")

    streaks = {name: longest_bench_streak(game, name) for name in player_names}
    longest = max(streaks.values(), default=0)
    print(f"Longest bench streak: {longest} period(s)")
    if longest > 1:
        names = [name for name in player_names if streaks[name] == longest]
        verb = "sits" if len(names) == 1 else "sit"
        print(
            f"WARNING: {', '.join(names)} {verb} out {longest} periods in a row. "
            f"The squad is too big for {team.num_active_players} active players "
            f"to keep every bench stint to one period."
        )


def longest_bench_streak(game: Game, name: str) -> int:
    """The most consecutive periods the named player spends on the bench."""
    longest = current = 0
    for period in game.periods:
        current = 0 if name in period.lineup else current + 1
        longest = max(longest, current)
    return longest


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a team from a roster and a player database and plan a game."
    )
    parser.add_argument(
        "--players_file",
        required=True,
        help="Game-day roster TOML (input_data/*.toml).",
    )
    parser.add_argument(
        "--players_db",
        required=True,
        help="Player database TOML (database/*.toml).",
    )
    parser.add_argument(
        "--num_active_players",
        type=int,
        required=True,
        choices=Team.ALLOWED_ACTIVE_PLAYERS,
        help="Number of active players on the field.",
    )
    parser.add_argument("--name", help="Team name (default: database file name).")
    parser.add_argument(
        "--periods_per_half",
        type=int,
        default=Game.DEFAULT_PERIODS_PER_HALF,
        help=f"Number of periods in each half (default: {Game.DEFAULT_PERIODS_PER_HALF}).",
    )
    parser.add_argument(
        "--repeat_penalty",
        type=int,
        default=DEFAULT_REPEAT_PENALTY,
        help=(
            "Extra cost per period a player has already spent at a position; "
            "higher values move players around more, 0 always gives the best "
            f"preference fit (default: {DEFAULT_REPEAT_PENALTY})."
        ),
    )
    parser.add_argument(
        "--change_penalty",
        type=int,
        default=DEFAULT_CHANGE_PENALTY,
        help=(
            "Extra cost for moving a player who stays on the field to a "
            "different position than last period; higher values keep positions "
            f"steadier, 0 ignores continuity (default: {DEFAULT_CHANGE_PENALTY})."
        ),
    )
    args = parser.parse_args()

    name = args.name or Path(args.players_db).stem
    try:
        roster = load_roster(args.players_file)
        favorites = load_favorites(args.players_db)
        team = build_team(name, roster, favorites, args.num_active_players)
        player_names = [player.name for player in team.active_players + team.bench]
        game = Game(args.periods_per_half)
        Planner(
            team, game, roster.goalkeeper_subs, favorites,
            repeat_penalty=args.repeat_penalty,
            change_penalty=args.change_penalty,
        ).plan()
    except (OSError, KeyError, ValueError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print_game(team, game, player_names, favorites)
    return 0


if __name__ == "__main__":
    sys.exit(main())

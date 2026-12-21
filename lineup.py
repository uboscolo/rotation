"""Position assignment and optimization for a team's active players."""

from collections import Counter

from player import Player
from position import Position
from team import Team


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


NOT_A_FAVORITE_COST = 10


def position_cost(
    player: Player, position: Position, favorites: dict[str, list[Position]]
) -> int:
    """
    Cost of playing a player at a position: 0 for their first choice,
    1 for the second, and so on. Non-favorites get a large flat penalty so
    that any favorite always beats any non-favorite.
    """
    return name_position_cost(player.name, position, favorites)


def name_position_cost(
    name: str, position: Position, favorites: dict[str, list[Position]]
) -> int:
    """Same as position_cost, keyed by player name."""
    player_favorites = favorites.get(name, [])
    if position in player_favorites:
        return player_favorites.index(position)
    return NOT_A_FAVORITE_COST


def lineup_cost(team: Team, favorites: dict[str, list[Position]]) -> int:
    """Total preference cost of the active field players' current positions."""
    return snapshot_cost(
        {player.name: player.position for player in team.active_players}, favorites
    )


def snapshot_cost(
    lineup: dict[str, Position], favorites: dict[str, list[Position]]
) -> int:
    """Total preference cost of a recorded lineup (name -> position)."""
    return sum(
        name_position_cost(name, position, favorites)
        for name, position in lineup.items()
        if position is not Position.GK
    )


DEFAULT_REPEAT_PENALTY = 1
DEFAULT_CHANGE_PENALTY = 2


def optimize_positions(
    team: Team,
    favorites: dict[str, list[Position]],
    history: dict[str, Counter] | None = None,
    repeat_penalty: int = DEFAULT_REPEAT_PENALTY,
    previous: dict[str, Position] | None = None,
    change_penalty: int = DEFAULT_CHANGE_PENALTY,
) -> int:
    """
    Reassigns active field players to formation slots to minimize the total
    cost, and returns how much the cost improved.

    The cost of a player at a slot is their preference cost for it, plus:

    - ``repeat_penalty`` for every earlier stint they have already spent at
      that slot this game (per ``history``, a Counter of positions by player
      name), so players move around between stints instead of always
      landing on the same spot;
    - ``change_penalty`` if the player was on the field last period at a
      different position (per ``previous``, last period's positions by
      player name), so players who stay on keep their spot unless moving
      buys a clearly better fit.

    Pass no history/previous (or zero penalties) for pure preference
    optimization.

    Searches every player/slot assignment with a memoized depth-first
    search over the set of slots already taken, so the result is optimal.
    Formation sizes are small (at most 10 field players), so this is cheap.
    The goalkeeper is left untouched. If the current lineup is already
    optimal, nothing changes.
    """
    history = history or {}
    previous = previous or {}
    players = [
        player for player in team.active_players if player.position is not Position.GK
    ]
    slots = team.formation.positions

    def cost(player: Player, slot: Position) -> int:
        total = position_cost(player, slot, favorites)
        total += repeat_penalty * history.get(player.name, Counter())[slot]
        last = previous.get(player.name)
        if last is not None and last is not slot:
            total += change_penalty
        return total

    costs = [[cost(player, slot) for slot in slots] for player in players]
    num_players = len(players)
    memo: dict[tuple[int, int], tuple[int, tuple[int, ...]]] = {}

    def best(index: int, used: int) -> tuple[int, tuple[int, ...]]:
        """Best (cost, slot indexes) for players[index:] given slots already used."""
        if index == num_players:
            return 0, ()
        key = (index, used)
        if key in memo:
            return memo[key]
        best_cost, best_choice = None, ()
        for slot_index in range(len(slots)):
            if used & (1 << slot_index):
                continue
            rest_cost, rest_choice = best(index + 1, used | (1 << slot_index))
            total = costs[index][slot_index] + rest_cost
            if best_cost is None or total < best_cost:
                best_cost, best_choice = total, (slot_index, *rest_choice)
        memo[key] = (best_cost, best_choice)
        return memo[key]

    before = sum(cost(player, player.position) for player in players)
    optimal_cost, choice = best(0, 0)
    if optimal_cost >= before:
        return 0
    for player, slot_index in zip(players, choice):
        player.position = slots[slot_index]
    return before - optimal_cost


def preference_rank(player: Player, favorites: dict[str, list[Position]]) -> str:
    """Describes how well a player's assigned position matches their favorites."""
    player_favorites = favorites.get(player.name, [])
    if player.position in player_favorites:
        return f"choice #{player_favorites.index(player.position) + 1}"
    return "not a favorite"



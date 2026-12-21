"""Plans substitutions over the periods of a game."""

from collections import Counter

from game import Game
from lineup import DEFAULT_CHANGE_PENALTY, DEFAULT_REPEAT_PENALTY, optimize_positions
from player import Player
from position import Position
from team import Team


class Planner:
    """
    Fills in each period's lineup for a team over a game.

    The goalkeeper schedule is fixed up front: the starting goalkeeper
    stays in goal for ``goalkeeper_swap_interval`` periods, then each name
    in ``goalkeeper_subs`` takes over in turn for the same number of
    periods. A name repeated in consecutive entries keeps that player in
    goal for several blocks. When the subs run out, the last goalkeeper
    stays in goal for the rest of the game.

    Field slots are filled each period in this order of priority:

    1. longest current bench streak, so nobody is benched two periods in
       a row (when the squad size allows it);
    2. fewest periods played, where up to one block of a player's scheduled
       future goalkeeper periods counts as already played, so keepers do
       not stack a full goal block on top of a full share of field time
       while still getting some field time before going in goal;
    3. roster order.

    After each change positions are re-optimized against the players'
    favorites. Players who stay on from the previous period keep their
    position unless moving clearly improves the fit, and a small penalty
    for repeating a position from an earlier stint means players see more
    than one spot over the game.
    """

    DEFAULT_GOALKEEPER_SWAP_INTERVAL = 2

    def __init__(
        self,
        team: Team,
        game: Game,
        goalkeeper_subs: list[str],
        favorites: dict[str, list[Position]],
        goalkeeper_swap_interval: int = DEFAULT_GOALKEEPER_SWAP_INTERVAL,
        repeat_penalty: int = DEFAULT_REPEAT_PENALTY,
        change_penalty: int = DEFAULT_CHANGE_PENALTY,
    ):
        """
        Initializes a new Planner object.

        Args:
            team (Team): The team, already filled and with positions assigned.
            game (Game): The game whose periods will be planned.
            goalkeeper_subs (list[str]): Names of the players who take over
                in goal, one per block, in order. Repeats are allowed.
            favorites (dict[str, list[Position]]): Each player's favorite
                positions, in order of preference.
            goalkeeper_swap_interval (int, optional): Number of periods a
                goalkeeper stays in goal before being swapped. Defaults to 2.
            repeat_penalty (int, optional): Extra cost per period a player
                has already spent at a position, so players rotate through
                their favorites instead of always taking the same one.
                0 disables it. Defaults to 1.
            change_penalty (int, optional): Extra cost for moving a player
                who stays on the field to a different position than last
                period, so positions are kept across consecutive periods
                unless a move clearly improves the fit. 0 disables it.
                Defaults to 2.

        Raises:
            ValueError: If a goalkeeper sub is not on the team, or the swap
                interval is less than 1.
        """
        if goalkeeper_swap_interval < 1:
            raise ValueError(
                f"Invalid goalkeeper swap interval: {goalkeeper_swap_interval}."
            )
        players_by_name = {
            player.name: player for player in team.active_players + team.bench
        }
        missing = [name for name in goalkeeper_subs if name not in players_by_name]
        if missing:
            raise ValueError(f"Goalkeeper subs not on the team: {missing}")

        self.__team: Team = team
        self.__game: Game = game
        self.__favorites: dict[str, list[Position]] = favorites
        self.__swap_interval: int = goalkeeper_swap_interval
        self.__repeat_penalty: int = repeat_penalty
        self.__change_penalty: int = change_penalty
        self.__history: dict[str, Counter] = {}
        self.__previous: dict[str, Position] = {}
        self.__players: list[Player] = team.active_players + team.bench
        keepers = [team.goalkeeper] + [players_by_name[name] for name in goalkeeper_subs]
        self.__goalkeepers: list[Player] = [
            keepers[min((period.number - 1) // goalkeeper_swap_interval, len(keepers) - 1)]
            for period in game.periods
        ]
        self.__played: dict[Player, int] = {player: 0 for player in self.__players}
        self.__last_played: dict[Player, int] = {player: 0 for player in self.__players}

    @property
    def team(self) -> Team:
        """The team being planned."""
        return self.__team

    @property
    def game(self) -> Game:
        """The game being planned."""
        return self.__game


    @property
    def goalkeepers(self) -> list[Player]:
        """The scheduled goalkeeper for each period of the game, in order."""
        return list(self.__goalkeepers)

    def plan(self) -> None:
        """Walks every period of the game, recording each period's lineup."""
        for index, period in enumerate(self.__game.periods):
            self.__set_goalkeeper(self.__goalkeepers[index])
            self.__select_field_players(index)
            optimize_positions(
                self.__team,
                self.__favorites,
                self.__history,
                self.__repeat_penalty,
                self.__previous,
                self.__change_penalty,
            )
            period.lineup = {
                player.name: player.position for player in self.__team.active_players
            }
            period.bench = [player.name for player in self.__team.bench]
            for player in self.__team.active_players:
                self.__played[player] += 1
                self.__last_played[player] = period.number
                # Count a position once per stint: staying put is not a repeat.
                if self.__previous.get(player.name) is not player.position:
                    self.__history.setdefault(player.name, Counter())[player.position] += 1
            self.__previous = {
                player.name: player.position
                for player in self.__team.active_players
                if player.position is not Position.GK
            }

    def __set_goalkeeper(self, keeper: Player) -> None:
        """Puts the given player in goal; the current goalkeeper takes their place."""
        current = self.__team.goalkeeper
        if keeper is current:
            return
        if keeper in self.__team.bench:
            self.__team.substitute(current, keeper)
        else:
            current.position = keeper.position
            keeper.position = Position.GK

    def __goalkeeper_credit(self, player: Player, index: int) -> int:
        """
        Scheduled future goalkeeper periods counted as already played,
        capped at one goalkeeper block (the swap interval).
        """
        future = sum(1 for keeper in self.__goalkeepers[index + 1:] if keeper is player)
        return min(future, self.__swap_interval)

    def __bench_streak(self, player: Player, period_number: int) -> int:
        """Consecutive periods the player has been on the bench before this one."""
        return period_number - 1 - self.__last_played[player]

    def __select_field_players(self, index: int) -> None:
        """Puts the players most owed playing time on the field for this period."""
        period_number = self.__game.periods[index].number
        keeper = self.__team.goalkeeper
        num_field = self.__team.num_active_players - 1
        candidates = [player for player in self.__players if player is not keeper]
        candidates.sort(
            key=lambda player: (
                -self.__bench_streak(player, period_number),
                self.__played[player] + self.__goalkeeper_credit(player, index),
                self.__players.index(player),
            )
        )
        chosen = set(candidates[:num_field])
        outgoing = [
            player
            for player in self.__team.active_players
            if player is not keeper and player not in chosen
        ]
        incoming = [player for player in self.__team.bench if player in chosen]
        for player_out, player_in in zip(outgoing, incoming):
            self.__team.substitute(player_out, player_in)

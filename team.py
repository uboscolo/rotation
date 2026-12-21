"""Team definition."""

from formation import Formation
from player import Player
from position import Position


class Team:
    """Represents a team with active players and a bench."""

    ALLOWED_ACTIVE_PLAYERS = (7, 9, 11)

    def __init__(self, name: str, num_active_players: int):
        """
        Initializes a new Team object.

        Args:
            name (str): The team's name.
            num_active_players (int): The number of active players (7, 9 or 11).

        Raises:
            ValueError: If num_active_players is not 7, 9 or 11.
        """
        if num_active_players not in self.ALLOWED_ACTIVE_PLAYERS:
            raise ValueError(
                f"Invalid number of active players: {num_active_players}. "
                f"Choose from: {list(self.ALLOWED_ACTIVE_PLAYERS)}."
            )
        self.__name: str = name
        self.__num_active_players: int = num_active_players
        self.__active_players: list[Player] = []
        self.__bench: list[Player] = []
        self.__formation: Formation = None

    @property
    def name(self) -> str:
        """The team's name."""
        return self.__name

    @property
    def num_active_players(self) -> int:
        """The number of active players allowed on the field."""
        return self.__num_active_players

    @property
    def active_players(self) -> list[Player]:
        """The players currently on the field."""
        return list(self.__active_players)

    @property
    def bench(self) -> list[Player]:
        """The players currently on the bench."""
        return list(self.__bench)

    @property
    def formation(self) -> Formation:
        """The team's formation, or None if not assigned."""
        return self.__formation

    @formation.setter
    def formation(self, value: Formation):
        """
        Assigns a formation to the team.

        The sum of the digits in the formation's name must equal the
        number of active players minus the goalkeeper.

        Raises:
            ValueError: If the formation does not fit the team size.
        """
        if not isinstance(value, Formation):
            raise ValueError(f"Invalid formation: {value}")
        num_field_players = self.__num_active_players - 1
        if value.num_players != num_field_players:
            raise ValueError(
                f"Formation {value.name} requires {value.num_players} field "
                f"players, but the team has {num_field_players} "
                f"(active players minus the goalkeeper)."
            )
        self.__formation = value

    @property
    def goalkeeper(self) -> Player:
        """The active player playing goalkeeper, or None if not assigned."""
        for player in self.__active_players:
            if player.position is Position.GK:
                return player
        return None

    def set_goalkeeper(self, player: Player) -> None:
        """
        Makes an active player the goalkeeper.

        Args:
            player (Player): The active player to assign as goalkeeper.

        Raises:
            ValueError: If the player is not active, or if another
                active player is already the goalkeeper.
        """
        if player not in self.__active_players:
            raise ValueError(f"{player.name} is not an active player.")
        current = self.goalkeeper
        if current is not None and current is not player:
            raise ValueError(f"Team already has a goalkeeper: {current.name}.")
        player.position = Position.GK

    def add_player(self, player: Player) -> None:
        """
        Adds a player to the team.

        The player becomes active if there is room on the field;
        otherwise the player goes to the bench.

        Args:
            player (Player): The player to add.
        """
        if len(self.__active_players) < self.__num_active_players:
            self.__active_players.append(player)
        else:
            self.__bench.append(player)

    def substitute(self, player_out: Player, player_in: Player) -> None:
        """
        Swaps an active player with a bench player.

        The incoming player takes over the outgoing player's position and
        slot in the active list; the outgoing player takes the incoming
        player's slot on the bench.

        Args:
            player_out (Player): The active player leaving the field.
            player_in (Player): The bench player entering the field.

        Raises:
            ValueError: If player_out is not active or player_in is not
                on the bench.
        """
        if player_out not in self.__active_players:
            raise ValueError(f"{player_out.name} is not an active player.")
        if player_in not in self.__bench:
            raise ValueError(f"{player_in.name} is not on the bench.")
        active_index = self.__active_players.index(player_out)
        bench_index = self.__bench.index(player_in)
        self.__active_players[active_index] = player_in
        self.__bench[bench_index] = player_out
        if player_out.position is not None:
            player_in.position = player_out.position

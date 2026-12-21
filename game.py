"""Game definition."""

from position import Position


class Period:
    """Represents a single period of play within a half."""

    def __init__(self, number: int, half_number: int):
        """
        Initializes a new Period object.

        Args:
            number (int): The period's number within the game (1-based).
            half_number (int): The number of the half this period belongs to.
        """
        self.__number: int = number
        self.__half_number: int = half_number
        self.__lineup: dict[str, Position] = {}
        self.__bench: list[str] = []

    @property
    def number(self) -> int:
        """The period's number within the game (1-based)."""
        return self.__number

    @property
    def half_number(self) -> int:
        """The number of the half this period belongs to."""
        return self.__half_number

    @property
    def lineup(self) -> dict[str, Position]:
        """The active players' positions during this period, by player name."""
        return dict(self.__lineup)

    @lineup.setter
    def lineup(self, value: dict[str, Position]):
        self.__lineup = dict(value)

    @property
    def bench(self) -> list[str]:
        """The names of the players on the bench during this period."""
        return list(self.__bench)

    @bench.setter
    def bench(self, value: list[str]):
        self.__bench = list(value)


class Half:
    """Represents one half of a game, made of consecutive periods."""

    def __init__(self, number: int, num_periods: int, first_period_number: int):
        """
        Initializes a new Half object.

        Args:
            number (int): The half's number (1 or 2).
            num_periods (int): The number of periods in this half.
            first_period_number (int): The game-wide number of the first period.
        """
        self.__number: int = number
        self.__periods: list[Period] = [
            Period(first_period_number + index, number)
            for index in range(num_periods)
        ]

    @property
    def number(self) -> int:
        """The half's number (1 or 2)."""
        return self.__number

    @property
    def periods(self) -> list[Period]:
        """The periods that make up this half."""
        return list(self.__periods)

    @property
    def num_periods(self) -> int:
        """The number of periods in this half."""
        return len(self.__periods)


class Game:
    """Represents a game made of two halves, each split into N periods."""

    NUM_HALVES = 2
    DEFAULT_PERIODS_PER_HALF = 4

    def __init__(self, periods_per_half: int = DEFAULT_PERIODS_PER_HALF):
        """
        Initializes a new Game object.

        Args:
            periods_per_half (int, optional): The number of periods in each
                half. Defaults to 4.

        Raises:
            ValueError: If periods_per_half is less than 1.
        """
        if periods_per_half < 1:
            raise ValueError(
                f"Invalid number of periods per half: {periods_per_half}. "
                f"Must be at least 1."
            )
        self.__periods_per_half: int = periods_per_half
        self.__halves: list[Half] = [
            Half(index + 1, periods_per_half, index * periods_per_half + 1)
            for index in range(self.NUM_HALVES)
        ]

    @property
    def periods_per_half(self) -> int:
        """The number of periods in each half."""
        return self.__periods_per_half

    @property
    def halves(self) -> list[Half]:
        """The two halves of the game."""
        return list(self.__halves)

    @property
    def periods(self) -> list[Period]:
        """All periods of the game, in order."""
        return [period for half in self.__halves for period in half.periods]

    @property
    def num_periods(self) -> int:
        """The total number of periods in the game."""
        return self.NUM_HALVES * self.__periods_per_half

"""Formation definition."""

from position import Position


class Formation:
    """Represents a formation as a named set of positions."""

    def __init__(self, name: str, positions: list[Position]):
        """
        Initializes a new Formation object.

        Args:
            name (str): The formation's name (e.g. "3-3").
            positions (list[Position]): The positions that make up the formation.
        """
        self.__name: str = name
        self.__positions: list[Position] = list(positions)

    @property
    def name(self) -> str:
        """The formation's name."""
        return self.__name

    @property
    def positions(self) -> list[Position]:
        """The positions that make up the formation."""
        return list(self.__positions)

    @property
    def num_players(self) -> int:
        """The number of field players, as the sum of the digits in the name."""
        return sum(int(char) for char in self.__name if char.isdigit())


FORMATIONS: dict[str, Formation] = {
    "3-3": Formation("3-3", [
        Position.LB, Position.CB, Position.RB,
        Position.RW, Position.ST, Position.LW,
    ]),
    "3-2-3": Formation("3-2-3", [
        Position.LB, Position.CB, Position.RB,
        Position.LM, Position.RM,
        Position.LW, Position.ST, Position.RW,
    ]),
}

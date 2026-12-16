"""Player definition."""

from position import Position


class Player:
    """Represents a player with a name and a position."""

    def __init__(self, name: str, position: Position = None):
        """
        Initializes a new Player object.

        Args:
            name (str): The player's name.
            position (Position, optional): The player's position.
        """
        self.__name: str = name
        self.__position: Position = position

    @property
    def name(self) -> str:
        """The player's name."""
        return self.__name

    @property
    def position(self) -> Position:
        """The player's position."""
        return self.__position

    @position.setter
    def position(self, value: Position):
        if not isinstance(value, Position):
            raise ValueError(f"Invalid position: {value}")
        self.__position = value

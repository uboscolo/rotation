"""Available player positions."""

from enum import Enum


class Position(Enum):
    """Represents a position on the field."""

    GK = "GK"
    LB = "LB"
    RB = "RB"
    CB = "CB"
    RM = "RM"
    CM = "CM"
    LM = "LM"
    LW = "LW"
    ST = "ST"
    RW = "RW"

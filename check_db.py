"""Validates a TOML player database and reports position balance.

Usage:
    python check_db.py database/B5_dynamo.toml [--expected-favorites 3]

Checks, per player:
    - every favorite is a valid Position code
    - no duplicate favorites
    - the number of favorites matches --expected-favorites (warning only)

Then prints, per field position, how many players list it as their first
choice, how many list it at all, a weighted score (1st=3, 2nd=2, 3rd=1, ...)
and whether the position is used by each known formation.

Exits with status 1 if any error is found.
"""

import argparse
import sys
import tomllib
from collections import Counter

from formation import FORMATIONS
from position import Position


def load_db(path: str) -> dict[str, list[str]]:
    """Loads the database and returns a mapping of player name to favorites."""
    with open(path, "rb") as handle:
        data = tomllib.load(handle)
    return {name: entry.get("favorites", []) for name, entry in data.items()}


def validate(db: dict[str, list[str]], expected: int) -> tuple[list[str], list[str]]:
    """Returns (errors, warnings) found in the database."""
    errors: list[str] = []
    warnings: list[str] = []
    valid_codes = {position.value for position in Position}
    for name, favorites in db.items():
        if not favorites:
            errors.append(f"{name}: no favorites listed")
            continue
        for code in favorites:
            if code not in valid_codes:
                errors.append(f"{name}: unknown position {code!r}")
        duplicates = [code for code, count in Counter(favorites).items() if count > 1]
        if duplicates:
            errors.append(f"{name}: duplicate favorites {duplicates} in {favorites}")
        if len(favorites) != expected:
            warnings.append(
                f"{name}: {len(favorites)} favorites (expected {expected}): {favorites}"
            )
    return errors, warnings


def balance_table(db: dict[str, list[str]]) -> str:
    """Builds the position balance report as a text table."""
    first = Counter(favorites[0] for favorites in db.values() if favorites)
    listed = Counter(code for favorites in db.values() for code in set(favorites))
    weighted: Counter = Counter()
    for favorites in db.values():
        depth = len(favorites)
        for rank, code in enumerate(favorites):
            weighted[code] += depth - rank

    formation_names = list(FORMATIONS)
    header = f"{'pos':<4} {'1st':>4} {'any':>4} {'wt':>4}"
    for formation_name in formation_names:
        header += f"  {formation_name:>6}"
    lines = [header, "-" * len(header)]
    for position in Position:
        if position is Position.GK:
            continue
        code = position.value
        row = f"{code:<4} {first[code]:>4} {listed[code]:>4} {weighted[code]:>4}"
        for formation_name in formation_names:
            used = position in FORMATIONS[formation_name].positions
            row += f"  {'x' if used else '-':>6}"
        lines.append(row)
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a TOML player database.")
    parser.add_argument("db", help="Path to the TOML player database.")
    parser.add_argument(
        "--expected-favorites",
        type=int,
        default=3,
        help="Expected number of favorites per player (default: 3).",
    )
    args = parser.parse_args()

    try:
        db = load_db(args.db)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: cannot load {args.db}: {exc}", file=sys.stderr)
        return 1

    errors, warnings = validate(db, args.expected_favorites)
    for message in errors:
        print(f"ERROR: {message}")
    for message in warnings:
        print(f"WARNING: {message}")
    if errors or warnings:
        print()

    print(f"{len(db)} players")
    print(balance_table(db))
    print()
    missing_first = [
        position.value
        for position in Position
        if position is not Position.GK
        and not any(favorites and favorites[0] == position.value for favorites in db.values())
    ]
    if missing_first:
        print(f"No first-choice player for: {', '.join(missing_first)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

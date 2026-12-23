# rotation

Generates a youth soccer game plan from a game-day roster and a player
position database.

`main.py` builds the team, assigns field positions to player favorites,
chooses substitutes for each period, and schedules goalkeeper substitutions.
It prints the result as two half tables, plus each player's playing-time
summary and bench-streak warning.

## How it works

1. Loads the game-day roster from a TOML file.
2. Loads ordered position preferences from a player database TOML file.
3. Adds the starting goalkeeper first and selects the field players in roster
   order.
4. Matches the active-player count to a known formation and assigns positions
   from player favorites.
5. Plans substitutions and goalkeeper blocks for every period.
6. Optimizes field positions while accounting for preference cost, repeated
   positions, and changes from the previous period.
7. Prints both halves and a summary.

## Requirements

Python 3.11 or newer is required because `main.py` uses `tomllib`.

No third-party package is required for normal text output.

## Usage

### Streamlit interface

Install the UI dependency and start the local web app:

```bash
python -m pip install -r requirements.txt
bin/run_server.sh
```

The wrapper uses `.venv` when available and accepts additional Streamlit
options, for example `bin/run_server.sh --server.port 8502`.

Choose a player database, goalkeeper, field players, substitute goalkeepers,
and planning options. The UI produces the same game-plan objects and tables
as the script. After generating a plan, use the browser's print command for a
compact layout with both halves side by side.

### Command-line script

Run the entrypoint from the repository root:

```bash
python3 main.py \
  --players_file input_data/default_B5.toml \
  --players_db database/B5_dynamo.toml \
  --num_active_players 9
```

For a G3 team:

```bash
python3 main.py \
  --players_file input_data/default_G3.toml \
  --players_db database/G3_uzbekistan.toml \
  --num_active_players 7
```

Options:

- `--players_file`: game-day roster TOML (required)
- `--players_db`: player preference TOML (required)
- `--num_active_players`: `7` or `9` (required)
- `--name`: team name (defaults to the player database file name)
- `--periods_per_half`: periods in each half (default: `4`)
- `--repeat_penalty`: penalty for returning a player to a position used in
  an earlier stint (default: `1`; use `0` to disable)
- `--change_penalty`: penalty for moving a player who stayed on the field
  from their previous position (default: `2`; use `0` to disable)

Example with shorter halves and custom rotation penalties:

```bash
python3 main.py \
  --players_file input_data/default_B5.toml \
  --players_db database/B5_dynamo.toml \
  --num_active_players 9 \
  --periods_per_half 3 \
  --repeat_penalty 0 \
  --change_penalty 3
```

## Active players and formations

The current formations are:

| Active players | Field players | Formation |
|---:|---:|---|
| 7 | 6 | `3-3` |
| 9 | 8 | `3-2-3` |

The starting goalkeeper is included in `--num_active_players`. The first
players that fit on the field after the goalkeeper are active; remaining roster
players are placed on the bench.

## Roster format

The `--players_file` TOML contains the field players, starting goalkeeper,
and optional goalkeeper substitutions:

```toml
players = [
  "Zidane",
  "Messi",
  "Cruyff",
  "Beckenbauer",
]

goalkeeper = "Zoff"

goalkeeper_subs = [
  "Zoff",
  "Casillas",
  "Curtois",
]
```

- `players`: field players available for the game. The starting goalkeeper
  must not appear in this list.
- `goalkeeper`: player who starts in goal.
- `goalkeeper_subs`: optional goalkeeper list, in substitution-block order.

Each goalkeeper block lasts two periods. Repeating a name keeps that player
in goal for additional blocks. The starting goalkeeper may appear in
`goalkeeper_subs`. If the list is exhausted, the last scheduled goalkeeper
stays in goal.

The complete examples are in:

- `input_data/default_B5.toml`
- `input_data/default_G3.toml`

## Player database format

The `--players_db` TOML contains one table per player. `favorites` is ordered
from first to last choice:

```toml
[Piero]
favorites = ["RM", "LM", "RW"]

[Anderson]
favorites = ["LW", "LB", "RW"]
```

Position codes include `GK`, `LB`, `CB`, `RB`, `LM`, `CM`, `RM`, `LW`, `ST`,
and `RW`.

Every starting goalkeeper and roster player must exist in the database.
Missing players or invalid TOML keys cause `main.py` to print an error and
exit with status `1`.

The included databases are:

- `database/B5_dynamo.toml`
- `database/G3_uzbekistan.toml`

## Output

The console output includes:

- team name, active-player count, formation, and period count
- one table for each half
- `P1`, `P2`, and subsequent period columns
- `-` for a player who is on the bench
- a preference-cost row for each period
- playing-time totals
- the longest consecutive bench streak
- a warning when the squad size cannot keep every bench stint to one period

A preference cost of `0` means every field player is on their first choice.
Later favorite choices add `1`, `2`, and so on; a non-favorite position has
a cost of `10`.

## Convenience scripts

The repository includes wrappers for the included teams:

```bash
bin/run_main_b5.sh
bin/run_main_b5.sh input_data/default_B5.toml 9

bin/run_main_g3.sh
bin/run_main_g3.sh input_data/default_G3.toml 7
```

The first wrapper argument is a roster TOML and the second is the active
player count. The wrappers use `B5 Dynamo` or `G3 Uzbekistan` as the team
name.

## Tests

Run the test suite from the repository root:

```bash
python3 -m unittest discover -s test -q
```

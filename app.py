"""Streamlit interface for the soccer rotation planner."""

from html import escape
from pathlib import Path
import tomllib

import pandas as pd
import streamlit as st

from lineup import snapshot_cost
from service import create_game_plan, load_database_player_names


DATABASE_DIR = Path("database")


def find_database_files() -> list[Path]:
    """Returns available TOML player databases in sorted order."""
    return sorted(DATABASE_DIR.glob("*.toml"))


def longest_bench_streak(game, name: str) -> int:
    """Returns the longest consecutive bench stint for a player."""
    longest = current = 0
    for period in game.periods:
        current = 0 if name in period.lineup else current + 1
        longest = max(longest, current)
    return longest


st.set_page_config(page_title="Soccer Rotation Planner", layout="wide")
st.title("Soccer Rotation Planner")
st.caption(
    "Repeat penalty discourages players from returning to positions they played "
    "earlier; change penalty discourages switching positions from the previous "
    "period. Higher values make each behavior less likely."
)

database_files = find_database_files()
if not database_files:
    st.error("No TOML player databases found in the database directory.")
    st.stop()

selected_database = st.sidebar.selectbox(
    "Player database",
    database_files,
    format_func=lambda path: path.name,
)

database_path = str(selected_database)
player_names = load_database_player_names(database_path)

if not player_names:
    st.error("The selected database has no players.")
    st.stop()

team_name = st.sidebar.text_input("Team name", selected_database.stem)
starting_goalkeeper = st.sidebar.selectbox("Starting goalkeeper", player_names)
field_players = st.sidebar.multiselect(
    "Field players",
    [name for name in player_names if name != starting_goalkeeper],
)

col1, col2 = st.sidebar.columns(2)
with col1:
    num_active_players = st.selectbox("Active", [7, 9, 11], index=1)
with col2:
    periods_per_half = st.number_input("Periods / half", 1, 12, 4)

penalty_col1, penalty_col2 = st.sidebar.columns(2)
with penalty_col1:
    repeat_penalty = st.number_input("Repeat penalty", 0, 20, 1)
with penalty_col2:
    change_penalty = st.number_input("Change penalty", 0, 20, 2)

max_goalkeeper_blocks = (2 * int(periods_per_half)) // 2 - 1
st.sidebar.subheader("Goalkeeper substitutes")
st.sidebar.caption(
    f"Select up to {max_goalkeeper_blocks} substitute blocks. "
    "Repeat a name to extend a block."
)
goalkeeper_sub_options = [starting_goalkeeper, *field_players]
num_goalkeeper_blocks = st.sidebar.number_input(
    "Substitute blocks",
    min_value=0,
    max_value=max_goalkeeper_blocks,
    value=0,
)
goalkeeper_subs = []
for block_index in range(int(num_goalkeeper_blocks)):
    goalkeeper_subs.append(
        st.sidebar.selectbox(
            f"Block {block_index + 1}",
            goalkeeper_sub_options,
            key=f"goalkeeper_sub_{block_index}",
        )
    )

if st.sidebar.button("Generate plan", type="primary", use_container_width=True):
    try:
        plan = create_game_plan(
            name=team_name,
            database_path=database_path,
            starting_goalkeeper=starting_goalkeeper,
            field_players=field_players,
            goalkeeper_subs=goalkeeper_subs,
            num_active_players=num_active_players,
            periods_per_half=int(periods_per_half),
            repeat_penalty=int(repeat_penalty),
            change_penalty=int(change_penalty),
        )
    except (OSError, KeyError, ValueError, tomllib.TOMLDecodeError) as exc:
        st.error(str(exc))
    else:
        st.success(
            f"{plan.team.name}: {plan.team.num_active_players} active, "
            f"formation {plan.team.formation.name}, {plan.game.num_periods} periods"
        )

        print_tables = []
        for half in plan.game.halves:
            st.subheader(f"Half {half.number}")

            period_columns = [f"P{period.number}" for period in half.periods]
            rows = []
            for name in plan.player_names:
                row = {"Player": name}
                for period in half.periods:
                    position = period.lineup.get(name)
                    row[f"P{period.number}"] = "-" if position is None else position.value
                rows.append(row)

            table = pd.DataFrame(rows)
            cost_row = pd.DataFrame([{
                "Player": "Cost",
                **{
                    f"P{period.number}": snapshot_cost(period.lineup, plan.favorites)
                    for period in half.periods
                },
            }])
            half_table = pd.concat([table, cost_row], ignore_index=True).set_index("Player")
            st.dataframe(half_table, use_container_width=True)
            print_tables.append(
                f"<section><h2>Half {half.number}</h2>"
                f"{half_table.to_html()}</section>"
            )

        st.markdown("**Preference cost:** 0 means every field player is on their first choice.")

        played = {
            name: sum(1 for period in plan.game.periods if name in period.lineup)
            for name in plan.player_names
        }

        st.subheader("Periods played")
        period_counts = sorted(set(played.values()))
        for count in period_counts:
            names = [name for name in plan.player_names if played[name] == count]
            st.write(f"**{count}:** {', '.join(names)}")

        streaks = {
            name: longest_bench_streak(plan.game, name)
            for name in plan.player_names
        }
        longest = max(streaks.values(), default=0)
        st.subheader("Bench streak")
        st.write(f"Longest bench streak: {longest} period(s)")

        warning = ""
        if longest > 1:
            names = [name for name in plan.player_names if streaks[name] == longest]
            verb = "sits" if len(names) == 1 else "sit"
            warning = (
                f"{', '.join(names)} {verb} out {longest} periods in a row. "
                f"The squad is too big for {plan.team.num_active_players} active "
                "players to keep every bench stint to one period."
            )
            st.warning(warning)

        print_played = "; ".join(
            f"{count}: {escape(', '.join(name for name in plan.player_names if played[name] == count))}"
            for count in period_counts
        )
        st.markdown(
            """
<style>
.print-layout { display: none; }
@media print {
    @page { size: landscape; margin: 0.35in; }
    body *:not(:has(.print-layout)):not(.print-layout):not(.print-layout *) {
        display: none !important;
    }
    html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        height: auto !important;
        overflow: visible !important;
    }
    [data-testid="stMainBlockContainer"] {
        max-width: none !important;
        padding: 0 !important;
    }
    .print-layout { display: block; color: black; font: 9pt Arial, sans-serif; }
    .print-layout h1 { font-size: 13pt; margin: 0 0 4pt; }
    .print-layout h2 { font-size: 11pt; margin: 0 0 3pt; }
    .print-layout p { margin: 4pt 0; }
    .print-halves { display: flex; gap: 12pt; align-items: flex-start; }
    .print-halves section { flex: 1; min-width: 0; }
    .print-halves table { width: 100%; border-collapse: collapse; table-layout: fixed; }
    .print-halves th, .print-halves td {
        border: 1px solid black; padding: 2pt; font-size: 8pt;
        line-height: 1.1; text-align: center; overflow-wrap: anywhere;
    }
    .print-halves th:first-child { text-align: left; width: 24%; }
}
</style>
"""
            f'<div class="print-layout"><h1>{escape(plan.team.name)}</h1>'
            f'<div class="print-halves">{"".join(print_tables)}</div>'
            f"<p>Preference cost: 0 means every field player is on their first choice.</p>"
            f"<p>Periods played: {print_played}</p>"
            f"<p>Longest bench streak: {longest} period(s). {escape(warning)}</p></div>",
            unsafe_allow_html=True,
        )

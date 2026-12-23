import unittest

from service import create_game_plan


class TestCreateGamePlan(unittest.TestCase):
    def test_creates_b5_plan_from_ui_inputs(self):
        plan = create_game_plan(
            name="B5 Test",
            database_path="database/B5_dynamo.toml",
            starting_goalkeeper="Anderson",
            field_players=["Piero", "Prasid", "Chris", "Asher", "Daniel", "Raphael", "Terrell", "Charles"],
            goalkeeper_subs=["Charles", "Charles"],
            num_active_players=9,
            periods_per_half=4,
        )

        self.assertEqual(plan.team.name, "B5 Test")
        self.assertEqual(plan.team.num_active_players, 9)
        self.assertEqual(plan.game.num_periods, 8)
        self.assertEqual(len(plan.player_names), 9)

    def test_balances_playing_time_for_g3_roster(self):
        plan = create_game_plan(
            name="G3 Uzbekistan",
            database_path="database/G3_uzbekistan.toml",
            starting_goalkeeper="Selma",
            field_players=[
                "Ada",
                "Sidney",
                "Maura",
                "Stella",
                "Julie",
                "Scarlett",
                "Amal",
            ],
            goalkeeper_subs=["Sidney", "Ada", "Stella"],
            num_active_players=7,
        )

        periods_played = {
            name: sum(name in period.lineup for period in plan.game.periods)
            for name in plan.player_names
        }
        self.assertEqual(periods_played, {name: 7 for name in plan.player_names})
        for previous, current in zip(plan.game.periods, plan.game.periods[1:]):
            self.assertFalse(set(previous.bench) & set(current.bench))

    def test_rejects_goalkeeper_as_field_player(self):
        with self.assertRaises(ValueError):
            create_game_plan(
                name="Invalid",
                database_path="database/B5_dynamo.toml",
                starting_goalkeeper="Anderson",
                field_players=["Anderson", "Piero"],
                goalkeeper_subs=[],
                num_active_players=7,
            )


if __name__ == "__main__":
    unittest.main()

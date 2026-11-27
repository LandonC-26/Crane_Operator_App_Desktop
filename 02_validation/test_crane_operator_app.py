from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from crane_operator_app import (
    CraneGame,
    build_summary_rows,
    open_summary_file,
    save_summary_csv,
    save_summary_xlsx,
)


class CraneGameTests(unittest.TestCase):
    def setUp(self) -> None:
        self.game = CraneGame()

    def move_to_staging(self) -> None:
        self.game.radius = 55
        self.game.angle = 180
        self.game.height = 80

    def move_to_building(self) -> None:
        self.game.radius = 70
        self.game.angle = 0
        self.game.height = 80

    def test_capacity_chart_and_empty_hook(self) -> None:
        self.assertEqual(self.game.capacity_percent, 0)
        self.assertEqual(self.game.rated_capacity, 400)
        self.game.radius = 75
        self.assertEqual(self.game.rated_capacity, 375)
        self.game.radius = 100
        self.assertEqual(self.game.rated_capacity, 350)

    def test_pickup_requires_staging_zone_and_load_is_unique(self) -> None:
        self.assertFalse(self.game.toggle_load())
        self.assertIsNone(self.game.attached_load_id)
        self.move_to_staging()
        self.assertTrue(self.game.toggle_load())
        self.assertEqual(self.game.attached_load_id, 1)
        self.assertFalse(self.game.toggle_load())
        self.assertEqual(self.game.attached_load_id, 1)

    def test_successful_delivery_adds_time_bonus_and_advances_load(self) -> None:
        self.move_to_staging()
        self.game.toggle_load()
        self.move_to_building()
        self.game.remaining_seconds = 42.8
        self.assertTrue(self.game.toggle_load())
        self.assertEqual(self.game.score, 520)
        self.assertEqual(self.game.deliveries, 1)
        self.assertTrue(self.game.loads[1].delivered)
        self.assertIsNone(self.game.attached_load_id)
        self.move_to_staging()
        self.assertTrue(self.game.toggle_load())
        self.assertEqual(self.game.attached_load_id, 2)

    def test_invalid_load_weight_does_not_change_load_or_end_round(self) -> None:
        self.move_to_staging()
        self.game.toggle_load()
        original = self.game.loads[1].weight
        for invalid in (299, 405, 351, True):
            self.assertFalse(self.game.set_load_weight(1, invalid))
        self.assertEqual(self.game.loads[1].weight, original)
        self.assertFalse(self.game.ended)
        self.assertEqual(self.game.score, 0)

    def test_attached_overload_tips_and_empty_hook_does_not(self) -> None:
        self.move_to_staging()
        self.game.radius = 50
        self.game.loads[1].weight = 400
        self.game.toggle_load()
        self.assertTrue(self.game.ended)
        self.assertEqual(self.game.end_reason, "tip")
        self.assertEqual(self.game.capacity_percent, 100)

    def test_changing_attached_load_weight_updates_capacity_immediately(self) -> None:
        self.move_to_staging()
        self.game.toggle_load()
        self.game.radius = 75
        self.assertTrue(self.game.set_load_weight(1, 380))
        self.assertAlmostEqual(self.game.capacity_percent, 380 / 375 * 100)
        self.assertTrue(self.game.ended)
        self.assertEqual(self.game.end_reason, "tip")

    def test_delivering_all_loads_ends_with_win(self) -> None:
        for _ in range(3):
            self.move_to_staging()
            self.assertTrue(self.game.toggle_load())
            self.move_to_building()
            self.assertTrue(self.game.toggle_load())
        self.assertTrue(self.game.ended)
        self.assertEqual(self.game.end_reason, "win")
        self.assertEqual(self.game.deliveries, 3)
        self.assertEqual(self.game.score, 5700)

    def test_timer_expiration_ends_round(self) -> None:
        self.game.remaining_seconds = 0.02
        self.game.step(set(), 0.05)
        self.assertTrue(self.game.ended)
        self.assertEqual(self.game.end_reason, "time")
        self.assertEqual(self.game.remaining_seconds, 0)

    def test_pause_stops_timer_movement_and_workers(self) -> None:
        self.game.toggle_pause()
        initial = (self.game.radius, self.game.remaining_seconds, self.game.workers[0].x)
        self.game.step({"right", "up"}, 0.05)
        self.assertEqual(
            (self.game.radius, self.game.remaining_seconds, self.game.workers[0].x),
            initial,
        )
        self.game.toggle_pause()
        self.game.step({"right", "up"}, 0.05)
        self.assertGreater(self.game.radius, initial[0])
        self.assertGreater(self.game.height, 0)
        self.assertLess(self.game.remaining_seconds, initial[1])

    def test_movement_respects_radius_and_height_limits(self) -> None:
        self.game.radius = 149.9
        self.game.height = 299.9
        self.game.step({"right", "up"}, 0.05)
        self.assertEqual(self.game.radius, 150)
        self.assertEqual(self.game.height, 300)
        self.game.radius = 50.1
        self.game.height = 0.1
        self.game.step({"left", "down"}, 0.05)
        self.assertEqual(self.game.radius, 50)
        self.assertEqual(self.game.height, 0)

    def test_worker_collision_ends_round(self) -> None:
        self.move_to_staging()
        self.game.toggle_load()
        self.game.radius = 55
        self.game.angle = 0
        self.game.height = 10
        self.game.workers[0].x = 55
        self.game.step(set(), 0.01)
        self.assertTrue(self.game.ended)
        self.assertEqual(self.game.end_reason, "worker")


class SummaryFileTests(unittest.TestCase):
    def make_delivered_game(self) -> CraneGame:
        game = CraneGame()
        game.radius = 55
        game.angle = 180
        game.height = 80
        self.assertTrue(game.toggle_load())
        game.remaining_seconds = 160.25
        game.radius = 70
        game.angle = 0
        self.assertTrue(game.toggle_load())
        return game

    def test_delivery_records_elapsed_time_score_and_time_remaining(self) -> None:
        game = self.make_delivered_game()
        result = game.delivery_results[0]
        self.assertEqual(result.load_id, 1)
        self.assertEqual(result.weight, 350)
        self.assertEqual(result.time_per_load_seconds, 19.75)
        self.assertEqual(result.score, 1700)
        self.assertEqual(result.time_remaining_seconds, 160.25)

    def test_active_load_is_saved_as_in_progress(self) -> None:
        game = CraneGame()
        game.radius = 55
        game.angle = 180
        game.height = 80
        self.assertTrue(game.toggle_load())
        game.remaining_seconds = 155
        rows = build_summary_rows(game)
        load_row = next(row for row in rows if row["record_type"] == "load_in_progress")
        summary_row = rows[-1]
        self.assertEqual(load_row["time_per_load_seconds"], 25)
        self.assertEqual(load_row["time_remaining_seconds"], 155)
        self.assertEqual(summary_row["round_status"], "in_progress")

    def test_paused_time_is_excluded_from_load_duration(self) -> None:
        game = CraneGame()
        game.radius = 55
        game.angle = 180
        game.height = 80
        game.toggle_load()
        game.remaining_seconds = 170
        game.toggle_pause()
        game.step(set(), 0.05)
        game.toggle_pause()
        self.assertEqual(game.remaining_seconds, 170)
        game.radius = 70
        game.angle = 0
        game.remaining_seconds = 150
        game.toggle_load()
        self.assertEqual(game.delivery_results[0].time_per_load_seconds, 30)

    def test_summary_round_trips_as_csv_and_xlsx(self) -> None:
        game = self.make_delivered_game()
        with TemporaryDirectory() as temporary_directory:
            csv_path = Path(temporary_directory) / "summary.csv"
            xlsx_path = Path(temporary_directory) / "summary.xlsx"
            save_summary_csv(csv_path, game)
            save_summary_xlsx(xlsx_path, game)
            csv_rows = open_summary_file(csv_path)
            xlsx_rows = open_summary_file(xlsx_path)

        self.assertEqual(csv_rows, xlsx_rows)
        self.assertEqual(len(csv_rows), 2)
        self.assertEqual(csv_rows[0]["record_type"], "load_delivery")
        self.assertEqual(csv_rows[0]["time_per_load_seconds"], "19.75")
        self.assertEqual(csv_rows[0]["score"], "1700")
        self.assertEqual(csv_rows[0]["time_remaining_seconds"], "160.25")
        self.assertEqual(csv_rows[1]["record_type"], "round_summary")
        self.assertEqual(csv_rows[1]["round_status"], "in_progress")

    def test_reset_clears_delivery_history_and_load_timer(self) -> None:
        game = self.make_delivered_game()
        self.assertTrue(game.delivery_results)
        game.reset()
        self.assertEqual(game.delivery_results, [])
        self.assertIsNone(game.load_started_remaining_seconds)

    def test_open_rejects_non_summary_csv(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "unrelated.csv"
            path.write_text("column\nvalue\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not a Crane Operator summary"):
                open_summary_file(path)


if __name__ == "__main__":
    unittest.main()

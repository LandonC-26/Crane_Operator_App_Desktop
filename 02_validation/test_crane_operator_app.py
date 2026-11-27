import unittest

from crane_operator_app import CraneGame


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


if __name__ == "__main__":
    unittest.main()

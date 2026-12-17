from types import SimpleNamespace
import unittest
from unittest.mock import patch

from comp.game import Service
from comp.mcu import GardenMCU


class SittingRewardTest(unittest.TestCase):
    def setUp(self):
        self.now = 0
        clock = patch("comp.game.time.monotonic", new=lambda: self.now)
        clock.start()
        self.addCleanup(clock.stop)
        mcu = GardenMCU(
            SimpleNamespace(call=lambda *_: 86400000 * 8 + 5),
            {"goal_seconds": 86400, "away_grace_seconds": 300, "decay_per_second": 2},
        )
        storage = SimpleNamespace(value=86400000, save=lambda *_args, **_kwargs: None)
        self.game = Service(mcu, storage)

    def sample(self, posture="sitting"):
        self.game.sample({"posture": posture, "moving": False})

    def sit_until(self, deadline):
        self.sample()
        while self.now < deadline:
            self.now = min(self.now + 2, deadline)
            self.sample()

    def test_hourly_reminders_and_24_hour_unlock(self):
        self.sit_until(3599)
        state = self.game.state()
        self.assertTrue(state["gift"])
        self.assertEqual(state["sitting_hours"], 0)
        self.assertFalse(state["sitting_reward"])

        for hour in range(1, 24):
            self.sit_until(hour * 3600)
            state = self.game.state()
            self.assertEqual(state["sitting_hours"], hour)
            self.assertFalse(state["sitting_reward"])

        self.sit_until(86399)
        self.assertFalse(self.game.state()["sitting_reward"])
        self.sit_until(86400)
        self.assertTrue(self.game.state()["sitting_reward"])

        self.sample("away")
        self.assertEqual(self.game.state()["sitting_hours"], 0)
        self.assertTrue(self.game.state()["sitting_reward"])

    def test_break_and_camera_gap_restart_timer(self):
        self.sit_until(3600)
        self.assertEqual(self.game.state()["sitting_hours"], 1)
        self.sample("standing")
        self.sample()
        self.assertEqual(self.game.state()["sitting_hours"], 0)

        self.sit_until(7200)
        self.assertEqual(self.game.state()["sitting_hours"], 1)
        self.now += 2.5
        self.assertEqual(self.game.state()["sitting_hours"], 0)
        self.sample()
        self.assertEqual(self.game.state()["sitting_hours"], 0)
        self.assertFalse(self.game.state()["sitting_reward"])

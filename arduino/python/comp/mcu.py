class GardenMCU:
    POSTURE = {"unknown": 0, "sitting": 1, "standing": 2, "away": 3}
    PHASE = ["paused", "growing", "standing", "resting", "withering", "complete"]

    def __init__(self, bridge, config):
        self.bridge = bridge
        self.goal = config["goal_seconds"] * 1000
        self.grace = config["away_grace_seconds"] * 1000
        self.decay = config["decay_per_second"]

    def decode(self, raw):
        if raw == -1:
            raise BoardReset("MCU has no active garden")
        if type(raw) is not int or raw < 0:
            raise RuntimeError("Invalid MCU response")
        ms, phase = divmod(raw, 8)
        if ms > self.goal or phase >= len(self.PHASE):
            raise RuntimeError("Invalid MCU state")
        return {"elapsed_ms": ms, "goal_ms": self.goal, "phase": self.PHASE[phase],
                "stage": ms * 8 // self.goal, "gift": ms >= self.goal}

    def initialize(self, saved):
        return self.decode(self.bridge.call("garden_init", saved, self.goal, self.grace, self.decay))

    def report(self, posture):
        return self.decode(self.bridge.call("garden_report", self.POSTURE[posture]))

    def snapshot(self):
        return self.decode(self.bridge.call("garden_snapshot"))


class BoardReset(RuntimeError):
    pass

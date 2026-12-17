import time

from .mcu import BoardReset


PRESENCE_TIMEOUT = 2.5
HOUR_SECONDS = 3600
REWARD_HOURS = 24


class Service:
    def __init__(self, mcu, storage):
        self.mcu, self.storage = mcu, storage
        self.latest = {"elapsed_ms":storage.value, "goal_ms":mcu.goal,
                       "phase":"paused", "stage":storage.value*8//mcu.goal,
                       "gift":storage.value>=mcu.goal}
        self.last = None
        self.sitting_since = None
        self.sitting_reward = False
        self.observation = {"posture":"unknown", "moving":None}
        self.initialized = False
        self.online = False

    def update(self, value):
        self.latest = value
        self.online = True
        self.storage.save(value["elapsed_ms"], force=value["gift"])

    def poll(self):
        try:
            if not self.initialized:
                self.update(self.mcu.initialize(self.storage.value))
                self.initialized = True
            else:
                self.update(self.mcu.snapshot())
        except Exception as exc:
            if self.online:
                print("MCU unavailable:", exc, flush=True)
            self.online = False
            self.sitting_since = None
            if isinstance(exc, BoardReset):
                self.initialized = False

    def sample(self, data):
        posture, moving = data.get("posture"), data.get("moving")
        if posture not in self.mcu.POSTURE or (moving is not None and type(moving) is not bool):
            raise ValueError("Expected posture and moving")
        if not self.initialized:
            self.poll()
        try:
            self.update(self.mcu.report(posture))
        except Exception as exc:
            self.online = False
            self.sitting_since = None
            if isinstance(exc, BoardReset):
                self.initialized = False
            raise
        now = time.monotonic()
        if posture != "sitting":
            self.sitting_since = None
        elif self.sitting_since is None or self.is_stale(now):
            self.sitting_since = now
        self.last = now
        self.observation = {"posture":posture, "moving":moving}
        if self.sitting_hours() >= REWARD_HOURS:
            self.sitting_reward = True

    def is_stale(self, now):
        return not self.online or self.last is None or now - self.last >= PRESENCE_TIMEOUT

    def sitting_hours(self):
        if self.sitting_since is None:
            return 0
        return int((self.last - self.sitting_since) // HOUR_SECONDS)

    def state(self):
        stale = self.is_stale(time.monotonic())
        data = dict(self.latest)
        data.update({"online":self.online, "stale":bool(stale)})
        data.update(sitting_hours=0 if stale else self.sitting_hours(),
                    sitting_reward=self.sitting_reward)
        data.update({"posture":"unknown", "moving":None} if stale else self.observation)
        if not self.online:
            data.update(phase="paused", gift=False)
        elif stale and not data["gift"]:
            data["phase"] = "paused"
        return data

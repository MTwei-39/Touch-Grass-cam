"""Decision rules independent of the camera. Distances are in shoulder widths."""
from math import acos, degrees, dist
from statistics import median


def angle(a, b, c):
    """3-D angle at b. A straight hip is near 180 degrees."""
    u = [x-y for x, y in zip(a, b)]
    v = [x-y for x, y in zip(c, b)]
    norm = dist(a, b) * dist(c, b)
    if norm < 1e-6:
        return None
    cosine = sum(x*y for x, y in zip(u, v)) / norm
    return degrees(acos(max(-1, min(1, cosine))))


def shoulders(points):
    if 11 not in points or 12 not in points:
        return None
    left, right = points[11], points[12]
    width = dist(left, right)
    if width < 0.08:
        return None
    return ((left[0]+right[0])/2, (left[1]+right[1])/2, width)


def classify(points, world, seat):
    # Use only joints that were actually visible, not inferred hidden knees.
    hips, knees = [], []
    for side in [(11, 23, 25), (12, 24, 26)]:
        if all(i in points and i in world for i in side):
            value = angle(*(world[i] for i in side))
            if value is not None:
                hips.append(value)
                _, hip, knee = side
                ankle = knee+2
                if ankle in world and ankle in points:
                    bend = angle(world[hip], world[knee], world[ankle])
                    if bend is not None:
                        knees.append(bend)
    if hips:
        if 50 <= min(hips) and max(hips) <= 125 and all(45 <= k <= 145 for k in knees):
            return "sitting", "hip_angle"
        if min(hips) >= 155 and all(k >= 145 for k in knees):
            return "standing", "hip_angle"
        return "unknown", "hip_angle"

    # Laptop fallback: compare a fixed desk view with the user's seated position.
    current = shoulders(points)
    if seat and current and 0 in points:
        x, y, width = current
        sx, sy, sw = seat
        if (abs(x-sx) < 0.70*sw and abs(y-sy) < 0.38*sw
                and 0.65 < width/sw < 1.45):
            return "sitting", "desk_estimate"
    return "unknown", "none"


class Tracker:
    def __init__(self, seat=None, away_after=3.0, settle=0.5, motion_threshold=0.10):
        self.seat, self.away_after = seat, away_after
        self.settle, self.motion_threshold = settle, motion_threshold
        self.last_time = self.missing_since = self.anchor = None
        self.candidate, self.since = "unknown", 0.0
        self.moving = None

    def _movement(self, now, points):
        current = shoulders(points)
        if not current:
            self.anchor = self.moving = None
            return None
        if self.anchor is None:
            self.anchor = now, points
            return None
        start, old = self.anchor
        if now-start >= 0.35:
            scale = (current[2]+shoulders(old)[2])/2
            body = [dist(points[i], old[i])/scale for i in (0, 11, 12, 23, 24)
                    if i in old and i in points]
            hands = [dist(points[i], old[i])/scale for i in (15, 16)
                     if i in old and i in points]
            self.moving = (median(body) > self.motion_threshold
                           or max(hands, default=0) > 2*self.motion_threshold)
            self.anchor = now, points
        return self.moving

    def update(self, now, points, world):
        """now is monotonic seconds. None means no pose, {} means occluded."""
        if self.last_time is not None and not 0 <= now-self.last_time <= 1.5:
            self.anchor = self.moving = self.missing_since = None
            self.candidate = "unknown"
        self.last_time = now
        if points is None:
            if self.missing_since is None:
                self.missing_since = now
            missing = now-self.missing_since
            self.anchor = self.moving = None
            self.candidate = "unknown"
            state = "away" if missing >= self.away_after else "unknown"
            return dict(posture=state, moving=None, source="none",
                        missing_s=round(missing, 2), grow=False)
        self.missing_since = None
        posture, source = classify(points, world, self.seat)
        if posture != self.candidate:
            self.candidate, self.since = posture, now
        if now-self.since < self.settle:
            posture = "unknown"
        return dict(posture=posture, moving=self._movement(now, points),
                    source=source, missing_s=0, grow=posture == "sitting")

"""Local PC webcam. Importing this module never activates a camera."""
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
import time
from urllib.request import urlopen

from .posture import Tracker, shoulders

ROOT = Path(__file__).resolve().parents[1]
URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
       "pose_landmarker_lite/float16/1/pose_landmarker_lite.task")
SHA = "59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a"


def model_bytes(path=ROOT / "pose_landmarker_lite.task"):
    download = not path.exists()
    if download:
        print("Downloading the pose model (~5.6 MiB)...", file=sys.stderr)
        with urlopen(URL, timeout=60) as response:
            data = response.read(8_000_000)
    else:
        data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA:
        raise RuntimeError(f"Model checksum failed. Remove {path} and retry.")
    if download:
        path.write_bytes(data)
    return data


class PoseModel:
    def __init__(self):
        import mediapipe as mp
        self.mp = mp
        vision = mp.tasks.vision
        options = vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_buffer=model_bytes()),
            running_mode=vision.RunningMode.VIDEO, num_poses=1)
        self.model = vision.PoseLandmarker.create_from_options(options)
        self.stamp = -1

    def extract(self, frame, now):
        import cv2
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)
        self.stamp = max(self.stamp+1, int(now*1000))
        result = self.model.detect_for_video(image, self.stamp)
        if not result.pose_landmarks:
            return None, {}
        height, width = frame.shape[:2]
        # Use the same scale on both axes to preserve distances on wide images.
        points = {i: (p.x*width/height, p.y)
                  for i, p in enumerate(result.pose_landmarks[0])
                  if p.visibility >= 0.6 and p.presence >= 0.6
                  and 0 <= p.x <= 1 and 0 <= p.y <= 1}
        world = {i: (p.x, p.y, p.z)
                 for i, p in enumerate(result.pose_world_landmarks[0]) if i in points}
        return points, world

    def close(self):
        self.model.close()


class Webcam:
    def __init__(self, index=0):
        self.index = index
        self.path = ROOT / f"seat-{index}.json"
        self.seat = json.loads(self.path.read_text()) if self.path.exists() else None
        self.tracker = Tracker(self.seat)
        self.cap = self.model = None
        self.state = None

    def _capture(self):
        import cv2
        if self.cap is None:
            self.model = PoseModel()
            self.cap = cv2.VideoCapture(self.index)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        ok, frame = self.cap.read()
        if not ok or frame is None:
            self.close()
            raise RuntimeError("Camera unavailable. Check device index and camera permissions.")
        now = time.monotonic()
        points, world = self.model.extract(frame, now)
        return now, points, world

    def calibrate(self):
        """Call once while seated. Store three coordinates, never a photo."""
        print("Sit normally with face and shoulders visible. Hold still...", file=sys.stderr)
        samples = []
        self._capture()  # Load the model and warm up the camera before timing.
        deadline = time.monotonic()+12
        while time.monotonic() < deadline and len(samples) < 20:
            _, points, _ = self._capture()
            current = shoulders(points or {})
            if current and 0 in points:
                samples.append(current)
            time.sleep(0.1)
        if len(samples) < 20:
            raise RuntimeError("Calibration failed. Move back until both shoulders and nose are visible.")
        self.seat = [median(axis) for axis in zip(*samples)]
        self.path.write_text(json.dumps(self.seat))
        self.tracker = Tracker(self.seat)

    def sample(self):
        self.state = self.tracker.update(*self._capture())
        return self.state

    def read(self):
        """Compatibility with the original Touch Grass Garden.step()."""
        return self.sample()["grow"]

    def close(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        if self.model is not None:
            self.model.close()
            self.model = None
        self.tracker = Tracker(self.seat)
        self.state = None


class DemoPresence:
    def read(self):
        return True

    def close(self):
        pass

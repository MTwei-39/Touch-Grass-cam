"""PC entry point: existing pose detection + on-demand preview. Run instead of sender.py."""
import argparse
from http.client import HTTPConnection
import time

from comp.webcam import Webcam, PoseModel
from sender import pair, send


class FrameModel(PoseModel):
    def __init__(self):
        super().__init__()
        self.frame = None

    def extract(self, frame, now):
        self.frame = frame
        return super().extract(frame, now)


class ImageCamera(Webcam):
    """Reuse the Core's capture, calibration, and pose inference."""
    def _capture(self):
        if self.cap is None:
            import cv2
            self.model = FrameModel()
            self.cap = cv2.VideoCapture(self.index)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return super()._capture()

    def jpeg(self):
        import cv2
        frame = getattr(self.model, "frame", None)
        if frame is None:
            return None
        h, w = frame.shape[:2]
        scale = min(320 / w, 240 / h, 1)
        frame = cv2.resize(frame, (max(1, int(w * scale)), max(1, int(h * scale))))
        ok, data = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 65])
        return data.tobytes() if ok else None


class ImageSender:
    def __init__(self, host, port, key):
        self.host, self.port, self.key = host, port, key

    def presence(self, state):
        return send(self.host, self.port, self.key,
                    {"posture": state["posture"], "moving": state["moving"]})

    def image(self, jpeg):
        if not jpeg or len(jpeg) > 131072:
            return
        con = HTTPConnection(self.host, self.port, timeout=0.75)
        try:
            con.request("POST", "/api/frame", jpeg,
                        {"Content-Type": "image/jpeg", "Authorization": "Bearer " + self.key})
            response = con.getresponse()
            response.read()
            # A preview may have been turned off between presence and upload.
            if response.status not in (204, 409):
                raise RuntimeError(f"Preview HTTP {response.status}")
        finally:
            con.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", required=True, help="Arduino hostname or IP")
    parser.add_argument("--port", type=int, default=8791)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--calibrate", action="store_true")
    args = parser.parse_args()
    key = pair(args.board, args.port)
    client = ImageSender(args.board, args.port, key)
    camera = ImageCamera(args.camera)
    previous = None
    try:
        if args.calibrate:
            camera.calibrate()
        while True:
            state = camera.sample()
            try:
                result = client.presence(state)
                preview = result.get("preview") is True
                if preview:
                    try:
                        client.image(camera.jpeg())
                    except (OSError, RuntimeError) as exc:
                        print("Preview:", exc, flush=True)
                status = (result.get("posture"), result.get("phase"), preview)
                if status != previous:
                    print(status, "EXP:", result["elapsed_ms"] / 1000, flush=True)
                    previous = status
            except PermissionError:
                raise
            except (OSError, RuntimeError) as exc:
                print("Board:", exc, flush=True)
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        camera.close()
        try:
            client.presence({"posture": "unknown", "moving": None})
        except (OSError, RuntimeError):
            pass


if __name__ == "__main__":
    main()

"""Send the PC Detection Core's observations to Arduino."""
import argparse
from getpass import getpass
import json
import time
from http.client import HTTPConnection
from urllib.request import urlopen


def detect():
    try:
        with urlopen("http://127.0.0.1:8767/state", timeout=1) as res:
            data = json.load(res)
        if data.get("stale"):
            raise ValueError("stale")
        return {"posture": data["posture"], "moving": data["moving"]}
    except (OSError, ValueError, KeyError):
        return {"posture": "unknown", "moving": None}


def pair(host, port):
    pin = getpass("6-digit pairing PIN: ").strip()
    if len(pin) != 6 or not pin.isascii() or not pin.isdigit():
        raise SystemExit("Enter six digits, including leading zeros.")
    conn = HTTPConnection(host, port, timeout=3)
    try:
        conn.request("POST", "/api/pair/sender", headers={"Authorization": "Bearer " + pin})
        response = conn.getresponse()
        data = json.loads(response.read(8192))
        if response.status != 200:
            raise SystemExit(data["error"])
        return data["token"]
    finally:
        conn.close()


def send(host, port, key, data):
    conn = HTTPConnection(host, port, timeout=2)
    try:
        conn.request("POST", "/api/presence", json.dumps(data).encode(),
                     {"Authorization": "Bearer "+key, "Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status == 403:
            raise PermissionError("Session ended. Pair again.")
        if response.status != 200:
            raise RuntimeError(f"Arduino returned HTTP {response.status}")
        return json.loads(response.read(8192))
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", required=True,
                        help="UNO Q hostname or IP, without http://")
    parser.add_argument("--port", type=int, default=8791)
    parser.add_argument("--camera", type=int,
                        help="Own a webcam directly; don't run track.py too")
    parser.add_argument("--calibrate", action="store_true",
                        help="Calibrate direct camera mode")
    parser.add_argument("--simulate", choices=["sitting", "standing", "away", "unknown"],
                        help="Send a fixed status for testing without a webcam")
    args = parser.parse_args()
    if args.simulate and args.camera is not None:
        parser.error("Choose camera or simulation")
    if args.calibrate and args.camera is None:
        parser.error("--calibrate needs --camera")
    key = pair(args.board, args.port)
    camera = None
    if args.camera is not None:
        from comp.webcam import Webcam
        camera = Webcam(args.camera)
    prev = None
    try:
        if camera and args.calibrate:
            camera.calibrate()
        while True:
            if args.simulate:
                data = {"posture": args.simulate, "moving": False}
            elif camera:
                state = camera.sample()
                data = {"posture": state["posture"], "moving": state["moving"]}
            else:
                data = detect()
            try:
                result = send(args.board, args.port, key, data)
                status = result["posture"], result["phase"]
                if status != prev:
                    print(status, "EXP:", result["elapsed_ms"]/1000, flush=True)
                    prev = status
            except PermissionError:
                raise
            except (OSError, RuntimeError) as exc:
                print("Board:", exc, flush=True)
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        if camera:
            camera.close()
        try:
            send(args.board, args.port, key, {
                 "posture": "unknown", "moving": None})
        except (OSError, RuntimeError):
            pass


if __name__ == "__main__":
    main()

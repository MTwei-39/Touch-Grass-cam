from pathlib import Path

from arduino.app_utils import App, Bridge
from comp.api import Server
from comp.game import Service
from comp.mcu import GardenMCU
from comp.storage import Storage, load_config

ROOT = Path(__file__).resolve().parent


def main():
    cfg = load_config(ROOT / "config.json")
    mcu = GardenMCU(Bridge, cfg)
    storage = Storage(ROOT.parent / "data" / "progress.json", mcu.goal)
    game = Service(mcu, storage)
    with Server(game, ROOT / "public") as server:
        print("Dashboard: http://<UNO Q IP>:8791", flush=True)
        try:
            App.run(user_loop=server.loop)
        finally:
            storage.save(game.latest["elapsed_ms"], force=True)


if __name__ == "__main__":
    main()

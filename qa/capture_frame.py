"""Bounded screenshot observation for the owned synthetic emulator only."""
import argparse
import json
from pathlib import Path
import subprocess
import time
from check_pixels import ORDERS, inspect_frame

ATTEMPTS = 6


def capture_frame(directory, name, capture, pause=time.sleep):
    path = directory / f"{name}.png"
    receipt = directory / f"{name}-capture-attempts.jsonl"
    with receipt.open("w") as log:
        for attempt in range(1, ATTEMPTS + 1):
            path.write_bytes(capture())
            result = inspect_frame(path, name)
            ok = tuple(result["observed"]) == ORDERS[name]
            log.write(json.dumps({"attempt": attempt, "matched": ok, **result}) + "\n")
            log.flush()
            if ok:
                print(f"FRAME_CAPTURE_PASS name={name} attempts={attempt}")
                return
            if attempt == 1:
                (directory / f"{name}-first-mismatch.png").write_bytes(path.read_bytes())
            if attempt < ATTEMPTS:
                pause(1)
    raise RuntimeError(f"Framebuffer did not match {name} after {ATTEMPTS} captures")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=ORDERS)
    args = parser.parse_args()
    def capture():
        return subprocess.run(["adb", "-s", "emulator-5554", "exec-out", "screencap", "-p"],
                              check=True, stdout=subprocess.PIPE, timeout=8).stdout
    capture_frame(Path("evidence"), args.name, capture)


if __name__ == "__main__":
    main()

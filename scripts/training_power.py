"""Keep Windows from idling to sleep during local, plugged-in training only."""

import ctypes
import sys
import time

import psutil


def training():
    for proc in psutil.process_iter(["cmdline", "name"]):
        if proc.info["name"] != "python.exe":
            continue
        args = proc.info["cmdline"] or []
        if any(
            arg in args
            for arg in ("ml.training.train_fabric", "ml.training.train_stitch")
        ):
            return True
    return False


if __name__ == "__main__" and sys.platform == "win32":
    continuous, required = 0x80000000, 0x00000001
    request = ctypes.windll.kernel32.SetThreadExecutionState
    last_training = time.monotonic()
    try:
        while time.monotonic() - last_training < 45:
            active = training()
            if active:
                last_training = time.monotonic()
            battery = psutil.sensors_battery()
            plugged = battery is None or battery.power_plugged
            if not request(continuous | (required if active and plugged else 0)):
                raise ctypes.WinError()
            time.sleep(10)
    finally:
        request(continuous)

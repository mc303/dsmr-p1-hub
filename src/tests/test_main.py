"""Runs the entry point as a process, the way the container runs it."""

import os
from pathlib import Path
import signal
import subprocess
import sys
import time

REPLAY = Path(__file__).parent / "dsmr5_example.txt"


def test_stops_on_sigterm_and_logs_an_unreachable_broker():
    env = dict(os.environ, REPLAY_FILE=str(REPLAY), MQTT_HOST="127.0.0.1", MQTT_PORT="1", TCP_PORT="0")
    process = subprocess.Popen(
        [sys.executable, "-m", "p1_usb_reader"], env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        time.sleep(2)  # the first attempts to reach the broker fail at once
        process.send_signal(signal.SIGTERM)
        assert process.wait(timeout=5) == 0  # a clean stop: no grace period, no traceback
    finally:
        process.kill()
    log = process.stdout.read()
    assert "MQTT broker 127.0.0.1:1 not reached, trying again" in log
    assert "Traceback" not in log

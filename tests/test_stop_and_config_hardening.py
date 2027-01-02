# =============================================================================
# HYDRA-UMC-BRIDGE-CNC - settings that must expire, stops that must be answered
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Regression tests: endless ages, a key store that fails, a reset behind a pause, the example file and the CNCjs subscription."""

from __future__ import annotations

import json
import sqlite3
import sys
import threading
import tomllib
import types
import unittest
from pathlib import Path
from unittest import mock

from hydra_umc_sdk.bridge_contract import BridgeJob, CellState, JobPhase, MachineState, job_to_dict
from hydra_umc_sdk.job_intake import IdempotencyStore

from hydra_umc_bridge_cnc import CncMqttBridge
from hydra_umc_bridge_cnc.cncjs_link import SimulatedCncjs, open_cncjs
from hydra_umc_bridge_cnc.mqtt_transport import TOPIC_PREFIX, MessageDispatcher
from hydra_umc_bridge_cnc.service import ConfigError, parse_config

from test_edge_cases import Wire

ROOT = Path(__file__).resolve().parents[1]


def example() -> dict:
    return tomllib.loads((ROOT / "deploy" / "bridge-cnc.example.toml").read_text(encoding="utf-8"))


class EndlessAgeTests(unittest.TestCase):
    def test_an_age_that_never_runs_out_is_refused(self):
        for bad in (float("inf"), float("nan")):
            data = example()
            data["cell_state"] = {"source": "file", "path": "/tmp/cell", "max_age_seconds": bad}
            with self.assertRaises(ConfigError, msg=str(bad)):
                parse_config(data)
            data = example()
            data["estop"] = {"source": "file", "path": "/tmp/estop", "unsafe_level": "high", "max_age_seconds": bad}
            with self.assertRaises(ConfigError, msg=str(bad)):
                parse_config(data)

    def test_the_example_holds_the_sender_as_the_code_does_by_default(self):
        self.assertEqual(example()["port_sharing"]["hold_sender_when"], "unsafe")


class BrokenStore(IdempotencyStore):
    def remember(self, *arguments, **keywords):
        raise sqlite3.OperationalError("database is locked")


class AbortAnswerTests(unittest.TestCase):
    def test_an_abort_is_answered_when_the_store_cannot_be_written(self):
        bridge = CncMqttBridge(Wire(), lambda: False, lambda: True, lambda: CellState.READY, idempotency=BrokenStore(":memory:"))
        job = BridgeJob(job_id="j1", idempotency_key="k1", source="cell", phase=JobPhase.ABORT, machine_state=MachineState.IDLE, parameters={})
        answer = bridge.handle_message(f"{TOPIC_PREFIX}cmd/job", json.dumps(job_to_dict(job)).encode())
        self.assertIn("nothing was stopped", json.loads(answer[0].payload)["reason"])


class SlowWire(Wire):
    """A board that never answers "?" until it is told to give up."""

    def __init__(self):
        super().__init__()
        self.give_up = threading.Event()
        self.reset_sent = threading.Event()

    def readline(self):
        self.give_up.wait(5)
        return b""

    def write(self, data):
        written = super().write(data)
        if data == b"\x18":
            self.reset_sent.set()
        return written


class ResetBehindPauseTests(unittest.TestCase):
    def test_a_soft_reset_does_not_wait_for_the_confirmation_of_a_pause(self):
        wire = SlowWire()
        dispatcher = MessageDispatcher(CncMqttBridge(wire, lambda: False, lambda: True, lambda: CellState.READY))
        client = mock.Mock()
        try:
            for verb in ("cmd/feed_hold", "cmd/soft_reset"):
                dispatcher.on_message(client, None, types.SimpleNamespace(topic=f"{TOPIC_PREFIX}{verb}", payload=b"", retain=False))
            self.assertTrue(wire.reset_sent.wait(2), "the reset waited for the silent board")
        finally:
            wire.give_up.set()
            dispatcher.close()


class CncjsSubscriptionTests(unittest.TestCase):
    def test_the_port_is_asked_for_again_after_a_reconnection(self):
        server = SimulatedCncjs()
        server.connect = lambda url: None
        with mock.patch.dict(sys.modules, {"socketio": types.SimpleNamespace(Client=lambda: server)}):
            open_cncjs("http://cncjs.invalid", "/dev/ttyUSB0")
        server.broadcast("connect")
        self.assertEqual([event for event, _ in server.emitted].count("open"), 2)


if __name__ == "__main__":
    unittest.main()

# =============================================================================
# HYDRA-UMC-BRIDGE-CNC - Regression: obeying the global stop is the factory setting
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""With nothing configured the bridge follows the announcement of the global stop; 0, false, no or off switches it off; starting while the stop is already announced is safe.

Run against stand-ins only: no machine, broker or vehicle is involved.
"""

import copy
import os
import unittest
from unittest import mock

from hydra_umc_sdk.global_stop import DEFAULT_TOPIC

from hydra_umc_bridge_cnc.mqtt_transport import global_stop_settings_from_environment
from hydra_umc_bridge_cnc.mqtt_transport import MessageDispatcher
from hydra_umc_bridge_cnc.service import parse_config
from test_global_stop import FakeMessage, SAFE_STOP, ask, bridge_with
from test_service import MINIMAL

ENVIRONMENT = "HYDRA_UMC_CNC_GLOBAL_STOP"


def from_environment(value):
    with mock.patch.dict(os.environ):
        for name in (ENVIRONMENT, ENVIRONMENT + "_STRICT", ENVIRONMENT + "_TOPIC"):
            os.environ.pop(name, None)
        if value is not None:
            os.environ[ENVIRONMENT] = value
        return global_stop_settings_from_environment()


class FactorySwitchTests(unittest.TestCase):
    def test_nothing_set_or_not_a_word_for_off_obeys_the_stop(self) -> None:
        for value in (None, "", "1", "true", "yes", "on", "offf"):
            with self.subTest(value=value):
                settings = from_environment(value)
                self.assertTrue(settings.enabled)
                self.assertFalse(settings.strict)
                self.assertEqual(settings.topic, DEFAULT_TOPIC)

    def test_the_words_for_off_switch_it_off(self) -> None:
        for value in ("0", "false", "no", "off", " OFF ", "False"):
            with self.subTest(value=value):
                self.assertFalse(from_environment(value).enabled)


def default_bridge():
    with mock.patch.dict(os.environ):
        os.environ.pop(ENVIRONMENT, None)
        return bridge_with(None)


class FactoryBridgeTests(unittest.TestCase):
    def test_a_stop_that_was_already_there_at_start_refuses_a_resume_and_writes_nothing_to_the_machine(self) -> None:
        bridge, serial = default_bridge()
        self.assertTrue(bridge.global_stop.enabled)
        dispatcher = MessageDispatcher(bridge)
        self.addCleanup(dispatcher.close)
        dispatcher.on_message(None, None, FakeMessage(DEFAULT_TOPIC, SAFE_STOP, True))  # the retained announcement at start
        self.assertEqual(serial.sent, [])
        answer = ask(bridge, "cycle_start_resume")
        self.assertFalse(answer["executed"], answer)
        self.assertNotIn(b"~", serial.sent)

    def test_where_nobody_announces_a_stop_nothing_is_refused_by_it(self) -> None:
        bridge, serial = default_bridge()
        self.assertTrue(ask(bridge, "cycle_start_resume").get("executed"))
        self.assertIn(b"~", serial.sent)


class ServiceFileTests(unittest.TestCase):
    def test_a_file_that_does_not_name_the_stop_obeys_it(self) -> None:
        self.assertTrue(parse_config(copy.deepcopy(MINIMAL)).global_stop.enabled)

    def test_a_file_can_switch_it_off(self) -> None:
        data = copy.deepcopy(MINIMAL)
        data["global_stop"] = {"enabled": False}
        self.assertFalse(parse_config(data).global_stop.enabled)


if __name__ == "__main__":
    unittest.main()

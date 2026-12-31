"""The names the server sends to every bridge: stop, pause and resume."""
import json
import os
import unittest
from unittest import mock

from hydra_umc_bridge_cnc.mqtt_transport import COMMON_VERBS, MOVING_VERBS, STOP_VERBS, TOPIC_PREFIX

from test_mqtt_transport import bridge


class CommonVerbTests(unittest.TestCase):
    def run_verb(self, verb):
        under_test, connection, _signals = bridge()
        out = under_test.handle_message(f"{TOPIC_PREFIX}{verb}", b"")
        self.assertEqual([publish.topic for publish in out], [f"{TOPIC_PREFIX}{verb}/result"])
        self.assertIn("executed", json.loads(out[0].payload))
        return b"".join(connection.written)

    def test_stop_and_pause_hold_the_machine_and_answer_on_their_own_topic(self):
        for verb in ("cmd/stop", "cmd/pause"):
            self.assertIn(b"!", self.run_verb(verb), verb)

    def test_stop_can_be_a_soft_reset(self):
        with mock.patch.dict(os.environ, {"HYDRA_UMC_CNC_STOP_ACTION": "soft_reset"}):
            self.assertIn(b"\x18", self.run_verb("cmd/stop"))

    def test_resume_is_a_moving_command_and_stop_never_waits(self):
        self.assertIn("cmd/resume", MOVING_VERBS)
        self.assertLessEqual({"cmd/stop", "cmd/pause"}, STOP_VERBS)
        self.assertEqual(set(COMMON_VERBS), {"cmd/stop", "cmd/pause", "cmd/resume"})


if __name__ == "__main__":
    unittest.main()
